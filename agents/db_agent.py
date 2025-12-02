from models import db
from models.user import User
from models.borrower import Borrower
from models.loan import Loan
from models.employment import EmploymentInfo
from models.property import PropertyInfo
from datetime import datetime

# Helper: converts "", None → None, else number
def num(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except:
        return None


def save_full_loan_application(app_data):

    print("➡ Saving loan in DB...")

    # 1️⃣ Find existing user
    user = User.query.filter_by(email=app_data.get("email")).first()
    if not user:
        raise Exception("User not found — cannot save loan.")

    # 2️⃣ Fetch borrower
    borrower = Borrower.query.filter_by(user_id=user.id).first()
    if not borrower:
        raise Exception("Borrower profile missing.")

    # Update borrower
    borrower.date_of_birth = app_data.get("dob")
    borrower.marital_status = app_data.get("marital_status")
    borrower.num_dependents = num(app_data.get("dependents"))
    borrower.ssn_last4 = app_data.get("ssn_last4")
    borrower.address = app_data.get("address")
    borrower.city = app_data.get("city")
    borrower.state = app_data.get("state")
    borrower.zip = app_data.get("zip")

    borrower.credit_score = num(app_data.get("credit_score"))
    borrower.annual_income = num(app_data.get("annual_income"))
    borrower.other_income = num(app_data.get("other_income"))     # FIXED
    borrower.total_monthly_debt = num(app_data.get("monthly_debt"))
    borrower.dti_ratio = num(app_data.get("dti_ratio"))

    db.session.add(borrower)
    db.session.flush()

    # 3️⃣ Employment
    employment = EmploymentInfo(
        borrower_id=borrower.borrower_id,
        employer_name=app_data.get("employer_name"),
        employer_address=app_data.get("employer_address"),
        employment_type=app_data.get("employment_type"),
        employment_status=app_data.get("employment_status"),
        annual_salary=num(app_data.get("annual_salary")),
    )
    db.session.add(employment)

    # 4️⃣ Loan
    loan = Loan(
        borrower_id=borrower.borrower_id,
        loan_type=app_data.get("loan_type"),
        loan_purpose=app_data.get("loan_purpose"),
        loan_amount=num(app_data.get("loan_amount")),
        interest_rate=num(app_data.get("interest_rate")),
        rate_type=app_data.get("rate_type"),
        requested_term_months=num(app_data.get("term_months")),
        down_payment_amount=num(app_data.get("down_payment_amount")),
        down_payment_percent=num(app_data.get("down_payment_percent")),
        ltv_ratio=num(app_data.get("ltv_ratio")),
        cltv_ratio=num(app_data.get("cltv_ratio")),
        application_date=datetime.now(),
        status="Pending",
        updated_at=datetime.now()
    )
    db.session.add(loan)
    db.session.flush()

    # 5️⃣ Property
    if app_data.get("property_value"):
        property_info = PropertyInfo(
            loan_id=loan.loan_id,
            address=app_data.get("property_address"),
            city=app_data.get("property_city"),
            state=app_data.get("property_state"),
            zip=app_data.get("property_zip"),
            country="USA",
            occupancy_type=app_data.get("occupancy_type"),
            property_value=num(app_data.get("property_value")),
            appraisal_value=num(app_data.get("appraisal_value"))
        )
        db.session.add(property_info)

    db.session.commit()

    print("Loan Saved:", loan.loan_id)
    return loan.loan_id
