# loan_eligibility_agent.py
from llama_client import llama
import json

def loan_eligibility_agent(borrower):
    prompt = f"""
You are a Loan Eligibility Agent for a financial lending platform.

Borrower Data:
{borrower}

Rules:
- Minimum income: 30,000
- Minimum credit score: 650
- Maximum DTI: 45%
- Employment: 2 years minimum

Task:
Evaluate if the borrower is eligible. 
Respond ONLY in JSON format:

{{
   "eligible": true/false,
   "eligibility_score": 0-4,
   "reasons": ["..."],
   "recommendation": "Clear explanation"
}}
"""

    result = llama(prompt)
    try:
        return json.loads(result)
    except:
        # If model returns extra text, attempt to extract JSON
        try:
            json_start = result.index("{")
            json_end = result.rindex("}") + 1
            return json.loads(result[json_start:json_end])
        except:
            return {"error": "Invalid model response", "raw": result}
