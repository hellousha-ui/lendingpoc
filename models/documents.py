from . import db

class LoanDocument(db.Model):
    __tablename__ = "loan_documents"

    doc_id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.loan_id"), nullable=False)
    borrower_id = db.Column(db.Integer, db.ForeignKey("borrowers.borrower_id"), nullable=False)

    doc_type = db.Column(db.String(100))
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(500))
    uploaded_at = db.Column(db.DateTime)
