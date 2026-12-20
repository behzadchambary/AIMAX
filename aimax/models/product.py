from datetime import datetime, timezone
from ..extensions import db
class MarketProduct(db.Model):
    __tablename__ = "market_products"
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(60), nullable=False)
    price_irr = db.Column(db.BigInteger, nullable=False, default=0)
    status = db.Column(db.String(30), nullable=False, default="pending")
    sales_routes = db.Column(db.JSON, nullable=False, default=list)
    delivery_url = db.Column(db.String(1000))
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
