from ..extensions import db
class Subscription(db.Model):
    __tablename__ = "subscriptions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    plan_code = db.Column(db.String(40), nullable=False, default="free")
    status = db.Column(db.String(30), nullable=False, default="active")
    starts_at = db.Column(db.DateTime(timezone=True))
    ends_at = db.Column(db.DateTime(timezone=True))
    auto_renew = db.Column(db.Boolean, nullable=False, default=False)
