"""Persistent account features for AIMAX. Payment activation is callback-only."""
import json, os
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import Blueprint, request, jsonify, session
from sqlalchemy import desc
from .db import db
from .models import User, SubscriptionPlan, UserSubscription, WalletEntry, UserProject, Conversation, ChatMessage, UserNotification, AdminAuditLog
from .providers import generate_text

platform_bp=Blueprint('platform',__name__)
def me():
    uid=session.get('user_id'); return db.session.get(User,uid) if uid else None
def auth(fn):
    @wraps(fn)
    def w(*a,**k):
        if not me(): return jsonify({'error':'لطفاً وارد شوید یا ثبت‌نام کنید.','login_required':True}),401
        return fn(*a,**k)
    return w
def admin(fn):
    @wraps(fn)
    def w(*a,**k):
        u=me()
        if not u:return jsonify({'error':'ورود لازم است.'}),401
        if u.role!='admin':return jsonify({'error':'دسترسی مدیر ندارید.'}),403
        return fn(*a,**k)
    return w
def audit(action,detail=''):
    db.session.add(AdminAuditLog(admin_id=me().id,action=action,details=str(detail)[:4000]))
def seed():
    rows=[('free','Free',0),('pro_7','Pro - 1 week',7),('pro_14','Pro - 2 weeks',14),('pro_21','Pro - 3 weeks',21),('pro_30','Pro - 1 month',30),('premium_7','Premium - 1 week',7),('premium_14','Premium - 2 weeks',14),('premium_21','Premium - 3 weeks',21),('premium_30','Premium - 1 month',30)]
    changed=False
    for code,title,days in rows:
        if not SubscriptionPlan.query.filter_by(code=code).first():db.session.add(SubscriptionPlan(code=code,title=title,duration_days=days,price=0));changed=True
    if changed:db.session.commit()

@platform_bp.get('/plans')
def plans():
    seed();return jsonify({'plans':[{'code':p.code,'title':p.title,'duration_days':p.duration_days,'price':p.price,'currency':p.currency,'enabled':p.enabled,'limits':json.loads(p.limits_json or '{}')} for p in SubscriptionPlan.query.filter_by(enabled=True).all()]})
@platform_bp.get('/subscriptions/me')
@auth
def subscriptions_me():
    rows=UserSubscription.query.filter_by(user_id=me().id).order_by(desc(UserSubscription.created_at)).limit(100).all()
    return jsonify({'subscriptions':[{'id':x.id,'plan':x.plan_code,'status':x.status,'starts_at':x.starts_at.isoformat() if x.starts_at else None,'ends_at':x.ends_at.isoformat() if x.ends_at else None,'auto_renew_consent':x.auto_renew_consent} for x in rows]})
@platform_bp.post('/subscriptions/request')
@auth
def subscription_request():
    d=request.get_json(silent=True) or {};p=SubscriptionPlan.query.filter_by(code=str(d.get('plan_code','')),enabled=True).first()
    if not p or p.code=='free':return jsonify({'error':'پلن معتبر نیست.'}),400
    # Consent is stored, but no recurring charge occurs until a provider explicitly supports it.
    s=UserSubscription(user_id=me().id,plan_code=p.code,status='pending_payment',auto_renew_consent=d.get('auto_renew_consent') is True)
    db.session.add(s);db.session.commit()
    return jsonify({'subscription_id':s.id,'status':s.status,'payment_configured':bool(os.getenv('ZARINPAL_MERCHANT_ID'))}),202
@platform_bp.get('/projects')
@auth
def projects():
    rows=UserProject.query.filter_by(user_id=me().id).order_by(desc(UserProject.updated_at)).limit(200).all()
    return jsonify({'projects':[{'id':p.id,'title':p.title,'tool':p.tool,'status':p.status,'updated_at':p.updated_at.isoformat()} for p in rows]})
@platform_bp.post('/projects')
@auth
def project_create():
    d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();content=d.get('content',{})
    if not title or len(title)>160 or not isinstance(content,dict):return jsonify({'error':'عنوان یا محتوای پروژه نامعتبر است.'}),400
    p=UserProject(user_id=me().id,title=title,tool=str(d.get('tool','general'))[:40],content_json=json.dumps(content,ensure_ascii=False)[:200000]);db.session.add(p);db.session.commit();return jsonify({'id':p.id}),201
@platform_bp.get('/projects/<int:pid>')
@auth
def project_get(pid):
    p=UserProject.query.filter_by(id=pid,user_id=me().id).first_or_404();return jsonify({'id':p.id,'title':p.title,'tool':p.tool,'status':p.status,'content':json.loads(p.content_json or '{}')})
@platform_bp.put('/projects/<int:pid>')
@auth
def project_put(pid):
    p=UserProject.query.filter_by(id=pid,user_id=me().id).first_or_404();d=request.get_json(silent=True) or {}
    if 'title' in d:
        title=str(d['title']).strip()
        if not title or len(title)>160:return jsonify({'error':'عنوان نامعتبر است.'}),400
        p.title=title
    if 'content' in d:
        if not isinstance(d['content'],dict):return jsonify({'error':'محتوا باید شیء باشد.'}),400
        p.content_json=json.dumps(d['content'],ensure_ascii=False)[:200000]
    if d.get('status') in ('draft','active','completed','archived'):p.status=d['status']
    db.session.commit();return jsonify({'ok':True})
@platform_bp.delete('/projects/<int:pid>')
@auth
def project_delete(pid):
    p=UserProject.query.filter_by(id=pid,user_id=me().id).first_or_404();db.session.delete(p);db.session.commit();return jsonify({'ok':True})
@platform_bp.get('/conversations')
@auth
def conversations():
    rows=Conversation.query.filter_by(user_id=me().id).order_by(desc(Conversation.created_at)).limit(100).all();return jsonify({'conversations':[{'id':c.id,'title':c.title,'created_at':c.created_at.isoformat()} for c in rows]})
@platform_bp.post('/conversations')
@auth
def conversation_create():
    d=request.get_json(silent=True) or {};c=Conversation(user_id=me().id,title=str(d.get('title','گفتگوی جدید'))[:200]);db.session.add(c);db.session.commit();return jsonify({'id':c.id,'title':c.title}),201
@platform_bp.get('/conversations/<int:cid>/messages')
@auth
def messages(cid):
    c=Conversation.query.filter_by(id=cid,user_id=me().id).first_or_404();rows=ChatMessage.query.filter_by(conversation_id=c.id).order_by(ChatMessage.id).limit(500).all();return jsonify({'messages':[{'id':m.id,'role':m.role,'content':m.content,'created_at':m.created_at.isoformat()} for m in rows]})
@platform_bp.post('/conversations/<int:cid>/messages')
@auth
def send_message(cid):
    c=Conversation.query.filter_by(id=cid,user_id=me().id).first_or_404();d=request.get_json(silent=True) or {};prompt=str(d.get('message','')).strip()
    if not prompt or len(prompt)>12000:return jsonify({'error':'پیام نامعتبر است.'}),400
    history=[{'role':m.role,'content':m.content} for m in ChatMessage.query.filter_by(conversation_id=cid).order_by(desc(ChatMessage.id)).limit(20).all()][::-1]
    try:answer=generate_text(prompt,history)
    except RuntimeError as e:return jsonify({'error':str(e),'accepted':False}),503
    db.session.add(ChatMessage(conversation_id=cid,role='user',content=prompt));db.session.add(ChatMessage(conversation_id=cid,role='assistant',content=answer))
    if c.title=='گفتگوی جدید':c.title=prompt[:60]
    db.session.commit();return jsonify({'reply':answer,'conversation_id':cid})
@platform_bp.get('/notifications')
@auth
def notifications():
    rows=UserNotification.query.filter_by(user_id=me().id).order_by(desc(UserNotification.created_at)).limit(100).all();return jsonify({'notifications':[{'id':n.id,'title':n.title,'body':n.body,'is_read':n.is_read,'created_at':n.created_at.isoformat()} for n in rows]})
@platform_bp.patch('/notifications/<int:nid>/read')
@auth
def notification_read(nid):
    n=UserNotification.query.filter_by(id=nid,user_id=me().id).first_or_404();n.is_read=True;db.session.commit();return jsonify({'ok':True})
@platform_bp.get('/wallet')
@auth
def wallet():
    rows=WalletEntry.query.filter_by(user_id=me().id).order_by(desc(WalletEntry.created_at)).limit(200).all();return jsonify({'balance':sum(x.amount for x in rows if x.status=='completed'),'currency':'IRR','entries':[{'id':x.id,'amount':x.amount,'type':x.entry_type,'status':x.status,'description':x.description,'created_at':x.created_at.isoformat()} for x in rows]})
@platform_bp.get('/admin/plans')
@admin
def admin_plans():
    seed();return jsonify({'plans':[{'code':p.code,'title':p.title,'duration_days':p.duration_days,'price':p.price,'enabled':p.enabled} for p in SubscriptionPlan.query.order_by(SubscriptionPlan.id).all()]})
@platform_bp.patch('/admin/plans/<code>')
@admin
def admin_plan_update(code):
    p=SubscriptionPlan.query.filter_by(code=code).first_or_404();d=request.get_json(silent=True) or {}
    if 'price' in d:
        if type(d['price']) is not int or d['price']<0:return jsonify({'error':'قیمت نامعتبر است.'}),400
        p.price=d['price']
    if 'enabled' in d:
        if type(d['enabled']) is not bool:return jsonify({'error':'وضعیت نامعتبر است.'}),400
        p.enabled=d['enabled']
    if 'title' in d:p.title=str(d['title'])[:100]
    audit('plan_update',code);db.session.commit();return jsonify({'ok':True})
@platform_bp.post('/admin/users/<int:uid>/grant-plan')
@admin
def grant_plan(uid):
    u=db.session.get(User,uid);d=request.get_json(silent=True) or {};p=SubscriptionPlan.query.filter_by(code=str(d.get('plan_code','')),enabled=True).first();days=d.get('days',p.duration_days if p else 30)
    if not u:return jsonify({'error':'کاربر پیدا نشد.'}),404
    if not p or type(days) is not int or not 1<=days<=3650:return jsonify({'error':'پلن یا مدت نامعتبر است.'}),400
    now=datetime.now(timezone.utc);end=now+timedelta(days=days);u.premium_until=end;db.session.add(UserSubscription(user_id=uid,plan_code=p.code,status='active',starts_at=now,ends_at=end,auto_renew_consent=False));audit('grant_plan',f'{uid}:{p.code}:{days}');db.session.commit();return jsonify({'ok':True,'ends_at':end.isoformat()})
@platform_bp.post('/admin/users/<int:uid>/wallet-adjustment')
@admin
def wallet_adjust(uid):
    if not db.session.get(User,uid):return jsonify({'error':'کاربر پیدا نشد.'}),404
    d=request.get_json(silent=True) or {};amount=d.get('amount')
    if type(amount) is not int or amount==0:return jsonify({'error':'مبلغ نامعتبر است.'}),400
    db.session.add(WalletEntry(user_id=uid,amount=amount,entry_type='admin_adjustment',status='completed',description=str(d.get('description','اصلاح موجودی'))[:250]));audit('wallet_adjustment',f'{uid}:{amount}');db.session.commit();return jsonify({'ok':True})
@platform_bp.post('/admin/notifications')
@admin
def admin_notify():
    d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();body=str(d.get('body',''))[:1000]
    if not title:return jsonify({'error':'عنوان الزامی است.'}),400
    targets=[db.session.get(User,d['user_id'])] if d.get('user_id') else User.query.all();targets=[u for u in targets if u]
    for u in targets:db.session.add(UserNotification(user_id=u.id,title=title[:160],body=body))
    audit('notification_send',len(targets));db.session.commit();return jsonify({'sent':len(targets)})
