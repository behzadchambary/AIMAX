from datetime import datetime, timezone
from ..extensions import db
class Transaction(db.Model):
    __tablename__ = "transactions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    amount_irr = db.Column(db.BigInteger, nullable=False)
    kind = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(30), default="pending", nullable=False)
    gateway = db.Column(db.String(40))
    gateway_reference = db.Column(db.String(180), unique=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
