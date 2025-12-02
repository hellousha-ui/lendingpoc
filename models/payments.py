from . import db

class LoanPayment(db.Model):
    __tablename__ = "loan_payments"

    payment_id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.loan_id"), nullable=False)

    amount = db.Column(db.Numeric(14,2))
    due_date = db.Column(db.Date)
    paid_date = db.Column(db.Date)
    principal = db.Column(db.Numeric(14,2))
    interest = db.Column(db.Numeric(14,2))
    status = db.Column(db.String(20), default="Due")
