from agents.kyc_agent import run_kyc_agent
from agents.db_agent import save_full_loan_application

def orchestrator_agent(app_data):
    print("➡ Entered orchestrator_agent")
    print("Payload:", app_data)

    # Build KYC payload
    kyc_payload = {
        "full_name": app_data.get("full_name"),
        "ssn_last4": app_data.get("ssn_last4")
    }

    print("KYC Payload:", kyc_payload)

    # Run KYC
    kyc_result = run_kyc_agent(kyc_payload)
    print("KYC Result:", kyc_result)

    # Normalize KYC status
    kyc_status = kyc_result.get("kyc_status", "").strip().lower()

    # Accept both "verified" and "valid"
    if kyc_status not in ["verified", "valid"]:
        return {
            "status": "FAILED",
            "reason": "KYC FAILED",
            "details": kyc_result
        }

    print("Saving loan application...")

    # Save loan in database
    loan_id = save_full_loan_application(app_data)
    print("Saved Loan ID:", loan_id)

    return {
        "status": "SUCCESS",
        "loan_id": loan_id,
        "kyc_status": "VERIFIED"
    }
