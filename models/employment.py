from . import db

class EmploymentInfo(db.Model):
    __tablename__ = "employment_info"

    employment_id = db.Column(db.Integer, primary_key=True)
    borrower_id = db.Column(db.Integer, db.ForeignKey("borrowers.borrower_id"), nullable=False)

    employer_name = db.Column(db.String(200))
    employer_address = db.Column(db.String(255))
    employment_type = db.Column(db.String(100))
    employment_status = db.Column(db.String(50))
    annual_salary = db.Column(db.Numeric(14,2))
