from datetime import datetime, timezone
from .db import db

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(160), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')
    premium_until = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False, default='New chat')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    amount = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(8), nullable=False, default='IRR')
    status = db.Column(db.String(30), nullable=False, default='pending')
    description = db.Column(db.String(250), nullable=False, default='')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class SupportConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True, default=1)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    contact_enabled = db.Column(db.Boolean, nullable=False, default=True)
    contact_phone = db.Column(db.String(40), nullable=False, default='')
    greeting = db.Column(db.String(500), nullable=False, default='سلام! من دستیار پشتیبانی AIMAX هستم. چطور می‌توانم کمک کنم؟')
    rules = db.Column(db.Text, nullable=False, default='پاسخ دقیق، مودبانه و کوتاه بده. اطلاعات خصوصی دیگران را افشا نکن. برای اقدامات مالی یا حساس کاربر را به مدیر ارجاع بده.')
    allowed_topics = db.Column(db.Text, nullable=False, default='ورود، حساب کاربری، اشتراک، پرداخت، ابزارهای AIMAX، خطاهای فنی')
    blocked_topics = db.Column(db.Text, nullable=False, default='درخواست رمز عبور، کلید API، اطلاعات خصوصی دیگران، تغییر مستقیم پرداخت')
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

class SupportTicket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    subject = db.Column(db.String(200), nullable=False, default='درخواست پشتیبانی')
    status = db.Column(db.String(20), nullable=False, default='open', index=True)
    priority = db.Column(db.String(20), nullable=False, default='normal')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

class SupportMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('support_ticket.id'), nullable=False, index=True)
    sender_role = db.Column(db.String(20), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class AdminAuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=False, default='')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class MarketplaceProduct(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, default='digital')
    price = db.Column(db.Integer, nullable=False, default=0)
    currency = db.Column(db.String(8), nullable=False, default='IRR')
    delivery_url = db.Column(db.String(1000), nullable=True)
    sale_internal = db.Column(db.Boolean, nullable=False, default=True)
    sale_stores = db.Column(db.Boolean, nullable=False, default=False)
    sale_direct = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(24), nullable=False, default='pending', index=True)
    review_note = db.Column(db.String(1000), nullable=False, default='')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

class MarketplaceOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('marketplace_product.id'), nullable=False, index=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    amount = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(8), nullable=False, default='IRR')
    status = db.Column(db.String(24), nullable=False, default='pending_payment', index=True)
    payment_provider = db.Column(db.String(40), nullable=False, default='not_configured')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class DirectOrderRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('marketplace_product.id'), nullable=True)
    title = db.Column(db.String(160), nullable=False)
    details = db.Column(db.Text, nullable=False)
    budget = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(24), nullable=False, default='new', index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

class StorePublicationRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('marketplace_product.id'), nullable=False, index=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    store = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(24), nullable=False, default='requested', index=True)
    note = db.Column(db.String(1000), nullable=False, default='')
    external_url = db.Column(db.String(1000), nullable=False, default='')
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


# Additional persistent platform tables. Existing tables are not altered.
class SubscriptionPlan(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    code=db.Column(db.String(30),unique=True,nullable=False)
    title=db.Column(db.String(100),nullable=False)
    duration_days=db.Column(db.Integer,nullable=False)
    price=db.Column(db.Integer,nullable=False,default=0)
    currency=db.Column(db.String(8),nullable=False,default='IRR')
    enabled=db.Column(db.Boolean,nullable=False,default=True)
    limits_json=db.Column(db.Text,nullable=False,default='{}')
    updated_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc),nullable=False)

class UserSubscription(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True)
    plan_code=db.Column(db.String(30),nullable=False)
    status=db.Column(db.String(24),nullable=False,default='pending_payment',index=True)
    starts_at=db.Column(db.DateTime(timezone=True))
    ends_at=db.Column(db.DateTime(timezone=True))
    auto_renew_consent=db.Column(db.Boolean,nullable=False,default=False)
    transaction_id=db.Column(db.Integer,db.ForeignKey('transaction.id'))
    created_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)

class WalletEntry(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True)
    amount=db.Column(db.Integer,nullable=False)
    currency=db.Column(db.String(8),nullable=False,default='IRR')
    entry_type=db.Column(db.String(24),nullable=False)
    status=db.Column(db.String(24),nullable=False,default='pending')
    reference=db.Column(db.String(100),nullable=False,default='')
    description=db.Column(db.String(250),nullable=False,default='')
    created_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)

class UserProject(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True)
    title=db.Column(db.String(160),nullable=False)
    tool=db.Column(db.String(40),nullable=False,default='general')
    status=db.Column(db.String(24),nullable=False,default='draft')
    content_json=db.Column(db.Text,nullable=False,default='{}')
    created_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)
    updated_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc),nullable=False)

class ChatMessage(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    conversation_id=db.Column(db.Integer,db.ForeignKey('conversation.id'),nullable=False,index=True)
    role=db.Column(db.String(20),nullable=False)
    content=db.Column(db.Text,nullable=False)
    created_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)

class UserNotification(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True)
    title=db.Column(db.String(160),nullable=False)
    body=db.Column(db.String(1000),nullable=False,default='')
    is_read=db.Column(db.Boolean,nullable=False,default=False)
    created_at=db.Column(db.DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),nullable=False)
