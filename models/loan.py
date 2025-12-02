from . import db

class Loan(db.Model):
    __tablename__ = "loans"

    loan_id = db.Column(db.Integer, primary_key=True)
    borrower_id = db.Column(db.Integer, db.ForeignKey("borrowers.borrower_id"), nullable=False)

    loan_type = db.Column(db.String(100))
    loan_purpose = db.Column(db.String(50))
    loan_amount = db.Column(db.Numeric(14,2), nullable=False)
    interest_rate = db.Column(db.Numeric(5,4))
    rate_type = db.Column(db.String(50))
    requested_term_months = db.Column(db.Integer)
    down_payment_amount = db.Column(db.Numeric(14,2))
    down_payment_percent = db.Column(db.Numeric(5,2))
    ltv_ratio = db.Column(db.Numeric(5,2))
    cltv_ratio = db.Column(db.Numeric(5,2))

    application_date = db.Column(db.DateTime)
    status = db.Column(db.String(50), default="Pending")
    approval_date = db.Column(db.Date)
    closing_date = db.Column(db.Date)
    remarks = db.Column(db.Text)

    updated_at = db.Column(db.DateTime)

    documents = db.relationship("LoanDocument", backref="loan", lazy=True)
    payments = db.relationship("LoanPayment", backref="loan", lazy=True)
