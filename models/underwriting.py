from . import db

class UnderwritingNote(db.Model):
    __tablename__ = "underwriting_notes"

    note_id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.loan_id"), nullable=False)
    underwriter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime)
