from . import db

class PropertyInfo(db.Model):
    __tablename__ = "property_info"

    property_id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey("loans.loan_id"), nullable=False)

    address = db.Column(db.String(255))
    city = db.Column(db.String(100))
    state = db.Column(db.String(50))
    zip = db.Column(db.String(20))
    country = db.Column(db.String(50))
    occupancy_type = db.Column(db.String(50))
    property_value = db.Column(db.Numeric(14,2))
    appraisal_value = db.Column(db.Numeric(14,2))
