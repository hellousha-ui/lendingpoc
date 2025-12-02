from . import db

class Borrower(db.Model):
    __tablename__ = "borrowers"

    borrower_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    date_of_birth = db.Column(db.Date)
    marital_status = db.Column(db.String(50))
    num_dependents = db.Column(db.Integer)
    ssn_last4 = db.Column(db.String(4))
    address = db.Column(db.String(255))
    city = db.Column(db.String(100))
    state = db.Column(db.String(50))
    zip = db.Column(db.String(20))

    credit_score = db.Column(db.Integer)
    annual_income = db.Column(db.Numeric(14,2))
    other_income = db.Column(db.Numeric(14,2))
    total_monthly_debt = db.Column(db.Numeric(14,2))
    dti_ratio = db.Column(db.Numeric(5,2))

    loans = db.relationship("Loan", backref="borrower", lazy=True)
