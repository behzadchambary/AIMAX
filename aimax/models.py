from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db

def now_utc():
    return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(24), nullable=False, default="user")
    language = db.Column(db.String(12), nullable=False, default="en")
    plan = db.Column(db.String(24), nullable=False, default="free")
    credits = db.Column(db.Integer, nullable=False, default=100)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def set_password(self, value): self.password_hash = generate_password_hash(value)
    def check_password(self, value): return check_password_hash(self.password_hash, value)
    def public(self):
        phone = None
        email = self.email
        if self.email.endswith("@phone.aimax.invalid"):
            email = ""
            try:
                row = db.session.get(SystemSetting, f"user_phone:{self.id}")
                phone = row.value if row else None
            except Exception:
                phone = None
        return {"id": self.id, "email": email, "phone": phone, "name": self.display_name, "role": self.role, "language": self.language, "plan": self.plan, "credits": self.credits}

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    tool_id = db.Column(db.String(48), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    settings = db.Column(db.JSON, default=dict, nullable=False)
    status = db.Column(db.String(24), default="draft", nullable=False)
    version = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id": self.id, "tool_id": self.tool_id, "title": self.title, "description": self.description, "settings": self.settings, "status": self.status, "version": self.version, "updated_at": self.updated_at.isoformat()}

class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    action = db.Column(db.String(80), nullable=False)
    detail = db.Column(db.JSON, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price_irr = db.Column(db.BigInteger, nullable=False)
    route = db.Column(db.String(20), nullable=False, default="internal")
    delivery_url = db.Column(db.String(1000))
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"id": self.id, "title": self.title, "description": self.description, "category": self.category, "price_irr": self.price_irr, "route": self.route, "status": self.status}

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    amount_irr = db.Column(db.BigInteger, nullable=False)
    status = db.Column(db.String(24), nullable=False, default="awaiting_payment")
    payment_reference = db.Column(db.String(120), unique=True)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)

class LedgerEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    kind = db.Column(db.String(30), nullable=False)
    amount = db.Column(db.BigInteger, nullable=False)
    currency = db.Column(db.String(8), default="IRR", nullable=False)
    reference = db.Column(db.String(120), unique=True)
    status = db.Column(db.String(24), default="recorded", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, default="")
    read_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)

class SupportTicket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(16), nullable=False, default="normal")
    status = db.Column(db.String(24), nullable=False, default="open")
    admin_reply = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)

class SystemSetting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)


class AdminChangeRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    requested_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    decided_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    prompt = db.Column(db.Text, nullable=False)
    summary = db.Column(db.String(500), nullable=False, default="")
    actions = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    decided_at = db.Column(db.DateTime(timezone=True))
    def public(self):
        return {"id":self.id,"prompt":self.prompt,"summary":self.summary,"actions":self.actions or [],"status":self.status,"created_at":self.created_at.isoformat(),"decided_at":self.decided_at.isoformat() if self.decided_at else None}


class ChatConversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False, default="گفت‌وگوی جدید")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"title":self.title,"created_at":self.created_at.isoformat(),"updated_at":self.updated_at.isoformat()}

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("chat_conversation.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    role = db.Column(db.String(16), nullable=False)
    content = db.Column(db.Text, nullable=False)
    model = db.Column(db.String(120))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"role":self.role,"content":self.content,"model":self.model,"created_at":self.created_at.isoformat()}

class KnowledgeEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    question = db.Column(db.Text, nullable=False, default="")
    answer = db.Column(db.Text, nullable=False)
    tags = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(16), nullable=False, default="draft", index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"title":self.title,"question":self.question,"answer":self.answer,"tags":self.tags or [],"status":self.status,"created_at":self.created_at.isoformat(),"updated_at":self.updated_at.isoformat()}

class AppRelease(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(40), unique=True, nullable=False)
    notes = db.Column(db.Text, nullable=False, default="")
    settings_snapshot = db.Column(db.JSON, nullable=False, default=dict)
    status = db.Column(db.String(20), nullable=False, default="saved")
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"version":self.version,"notes":self.notes,"status":self.status,"created_at":self.created_at.isoformat()}

class AppChangeLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    change_type = db.Column(db.String(40), nullable=False)
    target = db.Column(db.String(120), nullable=False)
    before_value = db.Column(db.Text)
    after_value = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)


class ProjectVersion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False)
    snapshot = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    __table_args__ = (db.UniqueConstraint("project_id", "version", name="uq_project_version"),)

class StoredFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id", ondelete="SET NULL"), index=True)
    original_name = db.Column(db.String(255), nullable=False)
    object_key = db.Column(db.String(500), unique=True, nullable=False)
    content_type = db.Column(db.String(120), nullable=False, default="application/octet-stream")
    size_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    checksum_sha256 = db.Column(db.String(64))
    status = db.Column(db.String(20), nullable=False, default="metadata_only")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    deleted_at = db.Column(db.DateTime(timezone=True))
    def public(self):
        return {"id":self.id,"project_id":self.project_id,"name":self.original_name,"content_type":self.content_type,"size_bytes":self.size_bytes,"status":self.status,"created_at":self.created_at.isoformat()}


class MemoryItem(db.Model):
    """Private user-owned memory entries; never shared across accounts."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id", ondelete="CASCADE"), index=True)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, default="personal")
    pinned = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"project_id":self.project_id,"title":self.title,"content":self.content,
            "category":self.category,"pinned":self.pinned,"created_at":self.created_at.isoformat(),
            "updated_at":self.updated_at.isoformat()}

class AssistantAccessGrant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assistant_id = db.Column(db.String(100), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    scopes = db.Column(db.JSON, nullable=False, default=list)
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True))
    revoked_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"assistant_id":self.assistant_id,"user_id":self.user_id,"scopes":self.scopes or [],"expires_at":self.expires_at.isoformat() if self.expires_at else None,"revoked":bool(self.revoked_at),"created_at":self.created_at.isoformat()}


class IntegrationGrant(db.Model):
    """User-scoped, least-privilege consent record for an external service."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = db.Column(db.String(40), nullable=False, index=True)
    scopes = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(24), nullable=False, default="requested", index=True)
    consented_at = db.Column(db.DateTime(timezone=True))
    revoked_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"provider":self.provider,"scopes":self.scopes or [],
            "status":self.status,"consented_at":self.consented_at.isoformat() if self.consented_at else None,
            "revoked_at":self.revoked_at.isoformat() if self.revoked_at else None,
            "created_at":self.created_at.isoformat()}


class DataAccessAudit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_type = db.Column(db.String(20), nullable=False)
    actor_id = db.Column(db.String(120), nullable=False)
    subject_user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    resource = db.Column(db.String(40), nullable=False)
    action = db.Column(db.String(40), nullable=False)
    detail = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)


class BackupRun(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    backup_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    object_key = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="completed", index=True)
    size_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    checksum_sha256 = db.Column(db.String(64), nullable=False)
    trigger = db.Column(db.String(20), nullable=False, default="scheduled")
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    details = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)


class KnowledgeSource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    url = db.Column(db.String(1200), nullable=False, unique=True)
    source_type = db.Column(db.String(20), nullable=False, default="rss")
    language = db.Column(db.String(12), nullable=False, default="fa")
    license_name = db.Column(db.String(120), nullable=False)
    permission_confirmed = db.Column(db.Boolean, nullable=False, default=False)
    enabled = db.Column(db.Boolean, nullable=False, default=False)
    etag = db.Column(db.String(500))
    last_modified = db.Column(db.String(200))
    last_checked_at = db.Column(db.DateTime(timezone=True))
    last_success_at = db.Column(db.DateTime(timezone=True))
    last_error = db.Column(db.String(1000))
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)

class KnowledgeChunk(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source_id = db.Column(db.Integer, db.ForeignKey("knowledge_source.id", ondelete="CASCADE"), index=True)
    source_url = db.Column(db.String(1600), nullable=False, index=True)
    title = db.Column(db.String(300), nullable=False, default="")
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(12), nullable=False, default="und")
    content_hash = db.Column(db.String(64), nullable=False, unique=True)
    status = db.Column(db.String(16), nullable=False, default="draft", index=True)
    embedding = db.Column(db.JSON().with_variant(__import__("pgvector.sqlalchemy", fromlist=["Vector"]).Vector(1024), "postgresql"))
    embedding_model = db.Column(db.String(120))
    published_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)


class StorageNode(db.Model):
    """Registered AIMAX-owned storage node; heartbeat metadata only."""
    id = db.Column(db.Integer, primary_key=True)
    node_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False, default="")
    region = db.Column(db.String(80), nullable=False, default="unknown")
    role = db.Column(db.String(24), nullable=False, default="storage")
    status = db.Column(db.String(20), nullable=False, default="offline", index=True)
    capacity_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    used_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    agent_version = db.Column(db.String(40), nullable=False, default="")
    last_seen_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"node_id":self.node_id,"label":self.label,"region":self.region,"role":self.role,
            "status":self.status,"capacity_bytes":self.capacity_bytes,"used_bytes":self.used_bytes,
            "free_bytes":max(0,self.capacity_bytes-self.used_bytes),"agent_version":self.agent_version,
            "last_seen_at":self.last_seen_at.isoformat() if self.last_seen_at else None}


class IntegrationCredential(db.Model):
    """Encrypted provider credential; plaintext is never serialized or logged."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = db.Column(db.String(40), nullable=False, index=True)
    ciphertext = db.Column(db.Text, nullable=False)
    token_type = db.Column(db.String(40), nullable=False, default="Bearer")
    granted_scopes = db.Column(db.JSON, nullable=False, default=list)
    provider_subject = db.Column(db.String(180))
    expires_at = db.Column(db.DateTime(timezone=True))
    revoked_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "provider", name="uq_integration_credential_owner_provider"),)
    def public(self):
        return {"id": self.id, "provider": self.provider, "token_type": self.token_type,
            "granted_scopes": self.granted_scopes or [], "provider_subject": self.provider_subject,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "connected": self.revoked_at is None, "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()}


class ToolConversation(db.Model):
    """Per-tool conversation history, isolated by owner and tool."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    tool_id = db.Column(db.String(48), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False, default="گفت‌وگوی جدید")
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now_utc, onupdate=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"tool_id":self.tool_id,"title":self.title,
                "created_at":self.created_at.isoformat(),"updated_at":self.updated_at.isoformat()}

class ToolMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("tool_conversation.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    role = db.Column(db.String(16), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=now_utc, nullable=False)
    def public(self):
        return {"id":self.id,"role":self.role,"content":self.content,"created_at":self.created_at.isoformat()}
