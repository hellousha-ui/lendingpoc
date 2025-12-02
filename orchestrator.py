import subprocess
import json
import re

# ============================================================
#   LLAMA 3 (8B) CALL USING OLLAMA
# ============================================================

def call_llama(prompt):
    """
    Runs the LLAMA model through Ollama CLI.
    Ensures safe fallback if model fails or returns junk.
    """
    try:
        result = subprocess.run(
            ["ollama", "run", "llama3:8b"],
            input=prompt.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15
        )

        output = result.stdout.decode("utf-8").strip()

        # If model returned nothing → fallback
        if not output:
            return "50"

        return output

    except Exception as e:
        print("🔥 LLAMA error:", e)
        return "50"   # safe fallback



# -------------------------------------------------------------------
#   MAIN ORCHESTRATOR
# -------------------------------------------------------------------

def calculate_ai_eligibility_score(data):
    rule_score = rule_based_score(data)
    ai_score = llama_ai_score(data)

    final = int((rule_score * 0.55) + (ai_score * 0.45))
    return max(1, min(final, 100))


# -------------------------------------------------------------------
#   RULE BASED ENGINE
# -------------------------------------------------------------------
def rule_based_score(d):
    score = 50  # base

    # Income vs EMI ratio
    try:
        income = float(d.get("income") or 0)
        emi = float(d.get("current_emi") or 0)

        if income > 0:
            ratio = emi / income
            if ratio < 0.2:
                score += 20
            elif ratio < 0.4:
                score += 10
            else:
                score -= 20
    except:
        score -= 5

    # Credit score
    credit = int(d.get("credit_score") or 0)
    if credit >= 750:
        score += 20
    elif credit >= 650:
        score += 10
    else:
        score -= 10

    # Defaults
    if d.get("defaults") == "Yes":
        score -= 25

    # Experience
    exp = int(d.get("experience") or 0)
    if exp > 5:
        score += 10
    elif exp < 1:
        score -= 5

    # LTV
    try:
        loan = float(d.get("loan_amount") or 0)
        pv = float(d.get("property_value") or 0)
        if pv > 0:
            ltv = loan / pv
            if ltv < 0.6:
                score += 10
            elif ltv > 0.8:
                score -= 15
    except:
        pass

    return max(1, min(score, 100))



# -------------------------------------------------------------------
#   AI SCORING USING LLAMA 3 (8B)
# -------------------------------------------------------------------
def parse_score_from_llama_output(output):
    """
    Extracts the FIRST number from LLaMA output.
    Returns a safe 1–100 score always.
    """

    if not output:
        return 50

    # Extract all integers using regex
    numbers = re.findall(r"\d+", output)

    if not numbers:
        return 50

    score = int(numbers[0])  # only first number matters

    return max(1, min(score, 100))

def llama_ai_score(data):
    prompt = f"""
You are an expert loan eligibility evaluator.

Output ONLY a number between 0 and 100.
No text. No explanation. No percentage sign.

Applicant Data:
{json.dumps(data, indent=2)}

Respond ONLY with an integer like:
85
"""

    raw = call_llama(prompt)
    score = parse_score_from_llama_output(raw)

    print("🔍 Raw LLaMA Output:", raw)
    print("✅ Parsed AI Score:", score)

    return score

