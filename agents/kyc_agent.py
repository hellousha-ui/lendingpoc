# agents/kyc_agent.py
from ollama import Client
import json
import re
import math
from difflib import SequenceMatcher

ollama = Client()

# -----------------------
# Configuration / Tunables
# -----------------------
PLACEHOLDER_NAMES = {
    "test", "user", "demo", "sample", "xxx", "abc", "unknown", "na", "n/a"
}
INVALID_SSN_LAST4 = {"0000", "1111", "1234", "9999"}
IMPOS_TRAVEL_MILES_THRESHOLD = 1500
IMPOS_TRAVEL_MINUTES_WINDOW = 60
GRAPH_SIMILARITY_THRESHOLD = 0.7  # 0-1 scale
VECTOR_SIMILARITY_THRESHOLD = 60  # percent (simulated)
IP_REPUTATION_HIGH_RISK = 70      # percent (simulated)

# thresholds for deterministic decisions
ADDRESS_RISK_INVALID_THRESHOLD = 50
SYNTHETIC_SCORE_SUSPICIOUS_THRESHOLD = 60

# A small simulated "fraud clusters" name list (for vector/graph simulation)
KNOWN_FRAUD_NAMES = [
    "john doe", "jane doe", "test user", "fraudster inc", "sample person"
]

# Simulated IP -> (lat, lon) mapping (extend with real geo service in prod)
SIMULATED_IP_GEO = {
    "0.0.0.0": (0.0, 0.0),
    "127.0.0.1": (37.7749, -122.4194),   # SF (local dev)
    "1.2.3.4": (40.7128, -74.0060),     # NY
    "5.6.7.8": (34.0522, -118.2437),    # LA
}

# -----------------------
# Helpers
# -----------------------
def safe_lower(s: str):
    if not s:
        return ""
    return s.strip().lower()

def is_placeholder_name(name: str):
    ln = safe_lower(name)
    if ln in PLACEHOLDER_NAMES:
        return True
    for token in PLACEHOLDER_NAMES:
        if token in ln:
            return True
    return False

def repeated_chars_pattern(s: str):
    return bool(re.search(r'(.)\1{3,}', s))  # 4+ repeated

def name_word_counts_valid(name: str, min_words: int = 2):
    parts = [p for p in re.split(r'\s+', name.strip()) if p]
    # require at least min_words
    if len(parts) < min_words:
        return False
    for p in parts:
        if len(p) < 2:
            return False
        if re.search(r'[^A-Za-z\-\.\']', p):  # invalid characters
            return False
    return True

def validate_name(name: str, min_words: int = 2):
    issues = []
    if not name or not name.strip():
        issues.append("Missing full name")
        return issues
    if is_placeholder_name(name):
        issues.append("Name contains placeholder indicators")
    if repeated_chars_pattern(name):
        issues.append("Name contains repeated character pattern")
    if not name_word_counts_valid(name, min_words=min_words):
        issues.append(f"Name must be at least {min_words} words and each >= 2 letters with only alphabetic characters")
    # length extremes
    if len(name) < 2 or len(name) > 100:
        issues.append("Name length unusual")
    return issues

def validate_ssn_last4(last4: str):
    issues = []
    if not last4 or not re.fullmatch(r'\d{4}', str(last4)):
        issues.append("SSN last4 must be exactly 4 digits")
        return issues
    if str(last4) in INVALID_SSN_LAST4:
        issues.append(f"SSN last4 value '{last4}' is disallowed/known-bad")
    if re.search(r'(\d)\1{3,}', str(last4)):  # 4 identical digits
        issues.append("SSN last4 contains repeating digits")
    if str(last4) in {"0123", "2345", "3456", "4567", "5678", "6789", "1234"}:
        issues.append("SSN last4 is sequential")
    return issues

def haversine_miles(lat1, lon1, lat2, lon2):
    # returns miles between two lat/lon points
    R = 3958.8  # Earth radius in miles
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def geolocate_ip(ip):
    return SIMULATED_IP_GEO.get(ip, (0.0, 0.0))

def impossible_travel_check(current_ip, previous_ip, minutes_since_prev):
    lat1, lon1 = geolocate_ip(previous_ip)
    lat2, lon2 = geolocate_ip(current_ip)
    distance = haversine_miles(lat1, lon1, lat2, lon2)
    detected = False
    risk = 0
    if minutes_since_prev is None:
        minutes_since_prev = 999999
    if distance > IMPOS_TRAVEL_MILES_THRESHOLD and minutes_since_prev < IMPOS_TRAVEL_MINUTES_WINDOW:
        detected = True
        risk = min(100, int((distance / (IMPOS_TRAVEL_MILES_THRESHOLD)) * 60) + 30)
    return detected, risk, distance

def similarity_ratio(a, b):
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

def graph_link_analysis(name):
    name_l = safe_lower(name)
    max_sim = 0.0
    for k in KNOWN_FRAUD_NAMES:
        sim = similarity_ratio(name_l, k)
        if sim > max_sim:
            max_sim = sim
    detected = max_sim >= GRAPH_SIMILARITY_THRESHOLD
    risk = int(max_sim * 100)
    return detected, risk, max_sim

def vector_similarity_check(name):
    name_l = safe_lower(name)
    max_sim = 0.0
    for k in KNOWN_FRAUD_NAMES:
        sim = similarity_ratio(name_l, k)
        if sim > max_sim:
            max_sim = sim
    return int(max_sim * 100)

def ip_reputation_check(ip):
    h = abs(hash(ip)) % 100
    if ip.startswith("127.") or ip == "0.0.0.0":
        score = 5
    else:
        score = (h % 70) + 15
    return int(score)

def address_sanity_check(address, city, state, zip_code):
    issues = []
    risk = 0
    if not address or len(address.strip()) < 5:
        issues.append("Address seems incomplete")
        risk += 30
    if not city or len(city.strip()) < 2:
        issues.append("City seems incomplete")
        risk += 20
    if not state or len(state.strip()) < 2:
        issues.append("State seems incomplete")
        risk += 20
    if not zip_code or not re.fullmatch(r'\d{3,10}', str(zip_code)):
        issues.append("Zip/postal code seems invalid")
        risk += 30
    risk = min(100, risk)
    return issues, risk

def simulate_sanctions_aml(name, ssn_last4):
    name_l = safe_lower(name)
    sanctions_pct = 0
    aml_pct = 0
    if "fraud" in name_l or "terror" in name_l:
        sanctions_pct = 80
        aml_pct = 85
    elif is_placeholder_name(name_l):
        aml_pct = 25
    else:
        sanctions_pct = min(10, abs(hash(name_l)) % 10)
        aml_pct = min(30, (abs(hash(ssn_last4)) % 30) if ssn_last4 else (abs(hash(name_l)) % 20))
    return int(sanctions_pct), int(aml_pct)

def compute_synthetic_risk_score(parts):
    score = 0
    score += min(40, parts.get("vector_similarity_risk", 0) * 0.4)
    score += min(30, parts.get("graph_link_risk_percent", 0) * 0.3)
    score += min(15, parts.get("ip_reputation_risk_percent", 0) * 0.15)
    score += min(15, parts.get("address_risk_percent", 0) * 0.15)
    return int(max(0, min(100, score)))

# -----------------------
# Safe JSON extractor from LLM answer
# -----------------------
def extract_json(raw: str):
    if not raw or not isinstance(raw, str):
        return None
    cleaned = raw.replace("<think>", "").replace("</think>", "").strip()
    m = re.search(r'\{.*\}', cleaned, flags=re.DOTALL)
    if not m:
        return None
    txt = m.group(0)
    try:
        return json.loads(txt)
    except Exception:
        txt2 = re.sub(r',\s*([\]}])', r'\1', txt)
        try:
            return json.loads(txt2)
        except Exception:
            return None

# -----------------------
# Build the deterministic baseline result
# -----------------------
def deterministic_kyc(borrower, min_name_words=2):
    issues = []
    name = borrower.get("full_name", "") or ""
    last4 = str(borrower.get("ssn_last4", "")).strip()
    address = borrower.get("address", "") or ""
    city = borrower.get("city", "") or ""
    state = borrower.get("state", "") or ""
    zip_code = borrower.get("zip", "") or ""
    ip = borrower.get("ip_address", "0.0.0.0")
    prev_ip = borrower.get("previous_ip", "0.0.0.0")
    try:
        last_login_minutes_ago = int(borrower.get("last_login_minutes_ago", 1440))
    except:
        last_login_minutes_ago = 1440

    # Name & SSN checks (collect once)
    name_issues = validate_name(name, min_words=min_name_words)
    ssn_issues = validate_ssn_last4(last4)
    issues.extend(name_issues)
    issues.extend(ssn_issues)

    # Address sanity
    addr_issues, addr_risk = address_sanity_check(address, city, state, zip_code)
    issues.extend(addr_issues)

    # Graph / vector analysis
    graph_detected, graph_risk, graph_sim = graph_link_analysis(name)
    vector_sim_percent = vector_similarity_check(name)

    # IP reputation
    ip_rep_percent = ip_reputation_check(ip)

    # Geo mismatch: simple heuristic (unknown IP -> small risk)
    lat, lon = geolocate_ip(ip)
    geo_mismatch = False
    geo_risk = 10 if (lat, lon) == (0.0, 0.0) else 0

    # Impossible travel
    imp_detected, imp_risk, imp_distance = impossible_travel_check(ip, prev_ip, last_login_minutes_ago)

    # Sanctions / AML
    sanctions_pct, aml_pct = simulate_sanctions_aml(name, last4)

    parts = {
        "sanctions_match_percent": int(sanctions_pct),
        "aml_risk_percent": int(aml_pct),
        "address_risk_percent": int(addr_risk),
        "graph_links_detected": bool(graph_detected),
        "graph_link_risk_percent": int(graph_risk),
        "vector_similarity_risk": int(vector_sim_percent),
        "ip_reputation_risk_percent": int(ip_rep_percent),
        "geo_mismatch": bool(geo_mismatch),
        "geo_risk_percent": int(geo_risk),
        "impossible_travel_detected": bool(imp_detected),
        "impossible_travel_risk_percent": int(imp_risk),
    }

    synthetic_score = compute_synthetic_risk_score(parts)

    # dedupe issues
    issues = list(dict.fromkeys([i for i in issues if i]))

    # Decide preliminary kyc_status with enforced thresholds
    kyc_status = "VERIFIED"
    # Critical SSN/name issues -> INVALID
    if ssn_issues or ("Missing full name" in issues) or is_placeholder_name(name):
        kyc_status = "INVALID"

    # Address high risk forces INVALID
    if parts["address_risk_percent"] >= ADDRESS_RISK_INVALID_THRESHOLD:
        if "Address seems incomplete" not in issues:
            issues.append("Address seems incomplete")
        kyc_status = "INVALID"

    # High synthetic score / graph / impossible travel escalate to SUSPICIOUS
    if kyc_status != "INVALID":
        if synthetic_score >= SYNTHETIC_SCORE_SUSPICIOUS_THRESHOLD or imp_detected or graph_detected or parts["aml_risk_percent"] > 50 or parts["sanctions_match_percent"] > 40:
            kyc_status = "SUSPICIOUS"

    result = {
        "kyc_status": kyc_status,
        "issues": issues,
        "sanctions_match_percent": parts["sanctions_match_percent"],
        "aml_risk_percent": parts["aml_risk_percent"],
        "address_risk_percent": parts["address_risk_percent"],
        "graph_links_detected": parts["graph_links_detected"],
        "graph_link_risk_percent": parts["graph_link_risk_percent"],
        "vector_similarity_risk": parts["vector_similarity_risk"],
        "ip_reputation_risk_percent": parts["ip_reputation_risk_percent"],
        "geo_mismatch": parts["geo_mismatch"],
        "geo_risk_percent": parts["geo_risk_percent"],
        "impossible_travel_detected": parts["impossible_travel_detected"],
        "impossible_travel_risk_percent": parts["impossible_travel_risk_percent"],
        "synthetic_risk_score": synthetic_score,
        "explanation": "Deterministic checks completed"
    }

    # add debug details for diagnostics (optional)
    result["_debug"] = {
        "imp_distance_miles": round(imp_distance, 1),
        "last_login_minutes_ago": last_login_minutes_ago,
        "graph_sim": graph_sim
    }

    return result

# -----------------------
# LLM enrichment (optional)
# -----------------------
def call_llm_enrichment(borrower, baseline):
    prompt = f"""
You are a KYC/AML assistant that suggests risk adjustments and returns plain JSON only.
Do NOT output explanations outside JSON. Do NOT output default schemas that force values.
Input borrower data (raw):
{json.dumps({k: borrower.get(k) for k in ['full_name','ssn_last4','address','city','state','zip','ip_address','previous_ip','last_login_minutes_ago']}, indent=2)}

Baseline signals (from deterministic server-side checks):
{json.dumps(baseline, indent=2)}

Return JSON with ONLY suggested overrides (include keys you want to change). Example:
{{
  "kyc_status": "VERIFIED|INVALID|SUSPICIOUS",
  "issues": ["string", "..."],
  "sanctions_match_percent": 0,
  "aml_risk_percent": 0,
  "address_risk_percent": 0,
  "graph_links_detected": false,
  "graph_link_risk_percent": 0,
  "vector_similarity_risk": 0,
  "ip_reputation_risk_percent": 0,
  "geo_mismatch": false,
  "geo_risk_percent": 0,
  "impossible_travel_detected": false,
  "impossible_travel_risk_percent": 0,
  "synthetic_risk_score": 0,
  "explanation": "short note"
}}
Only return a single JSON object. No markdown, no extra text.
"""
    try:
        res = ollama.generate(model="llama3:8b", prompt=prompt, timeout=10_000)
        raw = res.get("response", "")
        parsed = extract_json(raw)
        return parsed
    except Exception:
        return None

# -----------------------
# Entry point
# -----------------------
def run_kyc_agent(borrower):
    """
    Returns dict matching KYC schema. Deterministic checks run first and enforce safety thresholds.
    LLM enrichment may optionally suggest overrides, but final status is recomputed and validated.
    """
    try:
        baseline = deterministic_kyc(borrower)

        # If baseline already invalid/suspicious & has critical issues -> return immediately
        if baseline["kyc_status"] == "INVALID":
            baseline.pop("_debug", None)
            return baseline
        if baseline["kyc_status"] == "SUSPICIOUS" and (len(baseline.get("issues", [])) > 0 or baseline["synthetic_risk_score"] >= SYNTHETIC_SCORE_SUSPICIOUS_THRESHOLD):
            baseline.pop("_debug", None)
            return baseline

        # Attempt LLM enrichment
        llm_result = None
        try:
            llm_result = call_llm_enrichment(borrower, baseline)
        except Exception:
            llm_result = None

        # Merge carefully if LLM suggested overrides
        if llm_result and isinstance(llm_result, dict):
            merged = baseline.copy()

            # numeric risk keys: take max(baseline, llm)
            numeric_keys = {
                "sanctions_match_percent","aml_risk_percent","address_risk_percent",
                "graph_link_risk_percent","vector_similarity_risk","ip_reputation_risk_percent",
                "geo_risk_percent","impossible_travel_risk_percent","synthetic_risk_score"
            }
            for k, v in llm_result.items():
                if k in numeric_keys:
                    try:
                        merged[k] = max(int(merged.get(k, 0)), int(v))
                    except:
                        pass
                elif k in ("graph_links_detected","geo_mismatch","impossible_travel_detected"):
                    merged[k] = bool(v)
                elif k == "issues":
                    # combine unique issues
                    merged["issues"] = list(dict.fromkeys(merged.get("issues", []) + list(v)))
                elif k == "kyc_status":
                    if v in ("VERIFIED","INVALID","SUSPICIOUS"):
                        merged["kyc_status"] = v
                elif k == "explanation":
                    merged["explanation"] = str(v)
                else:
                    merged[k] = v

            # Re-enforce deterministic safety rules after merge:
            # If address risk high -> INVALID
            if merged.get("address_risk_percent", 0) >= ADDRESS_RISK_INVALID_THRESHOLD:
                merged["kyc_status"] = "INVALID"
                if "Address seems incomplete" not in merged.get("issues", []):
                    merged.setdefault("issues", []).append("Address seems incomplete")

            # If SSN or placeholder name present -> INVALID
            if any("SSN" in s or "Missing full name" in s or "placeholder" in s.lower() for s in merged.get("issues", [])):
                merged["kyc_status"] = "INVALID"

            # If synthetic score very high or impossible travel or graph -> SUSPICIOUS (unless already INVALID)
            if merged["kyc_status"] != "INVALID":
                if merged.get("synthetic_risk_score", 0) >= SYNTHETIC_SCORE_SUSPICIOUS_THRESHOLD or merged.get("impossible_travel_detected", False) or merged.get("graph_links_detected", False):
                    merged["kyc_status"] = "SUSPICIOUS"

            merged.pop("_debug", None)
            # dedupe issues
            merged["issues"] = list(dict.fromkeys(merged.get("issues", [])))
            return merged

        # No LLM or LLM failed -> return baseline
        baseline.pop("_debug", None)
        return baseline

    except Exception as e:
        return {
            "kyc_status": "ERROR",
            "issues": [f"KYC agent internal error: {str(e)}"],
            "sanctions_match_percent": 0,
            "aml_risk_percent": 0,
            "address_risk_percent": 0,
            "graph_links_detected": False,
            "graph_link_risk_percent": 0,
            "vector_similarity_risk": 100,
            "ip_reputation_risk_percent": 50,
            "geo_mismatch": True,
            "geo_risk_percent": 75,
            "impossible_travel_detected": True,
            "impossible_travel_risk_percent": 85,
            "synthetic_risk_score": 100,
            "explanation": "KYC agent crashed and returned fallback."
        }
