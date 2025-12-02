# agent_controller.py
from orchestrator_agent import orchestrator_agent
from loan_eligibility_agent import loan_eligibility_agent

def handle_ai_request(user_message, borrower_data):
    decision = orchestrator_agent(user_message)

    if decision.get("agent") == "loan_eligibility_agent":
        return loan_eligibility_agent(borrower_data)

    return {"reply": "I am not sure how to help with that."}
