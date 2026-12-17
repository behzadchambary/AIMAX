import os, re, secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from sqlalchemy import or_
from flask import Blueprint, jsonify, request, session, current_app
from .db import db
from .models import User, Transaction, SupportConfig, SupportTicket, SupportMessage, AdminAuditLog, MarketplaceProduct, MarketplaceOrder, DirectOrderRequest, StorePublicationRequest
from .security import hash_password, verify_password
from .providers import provider_status, generate_text

api_bp = Blueprint('api', __name__)
TOOLS = [
 {'id':'chat','name':'AI Chat','category':'Core','description':'Chat with your AI assistant and orchestrate available tools.','status':'ready'},
 {'id':'games','name':'Game Studio','category':'Build','description':'Plan game concepts, mechanics and project specifications.','status':'provider-required'},
 {'id':'websites','name':'Website Builder','category':'Build','description':'Create website plans, page structures and code with AI.','status':'provider-required'},
 {'id':'apps','name':'App Builder','category':'Build','description':'Design app flows, screens and implementation plans.','status':'provider-required'},
 {'id':'image','name':'Image Studio','category':'Media','description':'Image generation and editing integration.','status':'provider-required'},
 {'id':'video','name':'Video Studio','category':'Media','description':'Video generation and editing integration.','status':'provider-required'},
 {'id':'audio','name':'Music & Voice Studio','category':'Media','description':'Speech, audio and music integrations.','status':'provider-required'},
 {'id':'content','name':'Content Studio','category':'Create','description':'Write articles, stories, captions and translations.','status':'provider-required'},
 {'id':'code','name':'Code Assistant','category':'Create','description':'Generate, explain and debug code.','status':'provider-required'},
 {'id':'files','name':'File Analyzer','category':'Work','description':'Analyze and convert documents and files.','status':'provider-required'},
 {'id':'search','name':'Web Search','category':'Work','description':'Online research integration.','status':'provider-required'},
 {'id':'workflow','name':'AI Workflow','category':'Work','description':'Connect multiple tools into a multi-step workflow.','status':'provider-required'},
 {'id':'data','name':'Data Analysis','category':'More','description':'Analyze structured data.','status':'provider-required'},
 {'id':'ocr','name':'OCR','category':'More','description':'Extract text from images and scans.','status':'provider-required'},
 {'id':'export','name':'Export Center','category':'More','description':'Prepare project and document exports.','status':'provider-required'},
 {'id':'projects','name':'Project Workspace','category':'More','description':'Organize your work and projects.','status':'ready'},
 {'id':'memory','name':'Smart Memory','category':'More','description':'Memory settings and saved context controls.','status':'ready'},
 {'id':'models','name':'Model Center','category':'More','description':'AI provider configuration status.','status':'ready'},
 {'id':'translate','name':'Translation','category':'More','description':'Translate text between languages.','status':'provider-required'},
 {'id':'documents','name':'Document Creation','category':'More','description':'Create structured documents.','status':'provider-required'}
]

def current_user():
    uid = session.get('user_id')
    return db.session.get(User, uid) if uid else None

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user(): return jsonify({'error':'Please log in to continue.','login_required':True}), 401
        return fn(*args, **kwargs)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user: return jsonify({'error':'Login required.'}), 401
        if user.role != 'admin': return jsonify({'error':'Admin access required.'}), 403
        return fn(*args, **kwargs)
    return wrapped

def safe_user(user):
    return {'id':user.id,'username':user.username,'email':user.email,'role':user.role,'premium_until':user.premium_until.isoformat() if user.premium_until else None}

@api_bp.get('/health')
def health(): return jsonify({'ok':True,'service':'AIMAX','status':'operational'})

@api_bp.get('/status')
def status(): return jsonify({'app':'AIMAX','ai':provider_status()})

@api_bp.get('/tools')
def tools(): return jsonify({'tools':TOOLS})

@api_bp.post('/auth/register')
def register():
    data=request.get_json(silent=True) or {}; username=str(data.get('username','')).strip(); password=str(data.get('password','')); email=str(data.get('email','')).strip().lower() or None
    if not re.fullmatch(r'[A-Za-z0-9_.-]{3,30}', username): return jsonify({'error':'Username must be 3-30 characters (letters, numbers, _, ., -).'}),400
    if len(password)<10: return jsonify({'error':'Password must contain at least 10 characters.'}),400
    conditions = [User.username == username]
    if email: conditions.append(User.email == email)
    if User.query.filter(or_(*conditions)).first(): return jsonify({'error':'Username or email is already registered.'}),409
    try: user=User(username=username,email=email,password_hash=hash_password(password))
    except ValueError as exc: return jsonify({'error':str(exc)}),400
    db.session.add(user); db.session.commit(); session.clear(); session['user_id']=user.id
    return jsonify({'user':safe_user(user)}),201

@api_bp.post('/auth/login')
def login():
    data=request.get_json(silent=True) or {}; identity=str(data.get('identity','')).strip(); password=str(data.get('password',''))
    user=User.query.filter((User.username==identity)|(User.email==identity.lower())).first()
    if not user or not verify_password(password,user.password_hash): return jsonify({'error':'Invalid username/email or password.'}),401
    session.clear(); session['user_id']=user.id
    return jsonify({'user':safe_user(user)})

@api_bp.post('/auth/logout')
def logout(): session.clear(); return jsonify({'ok':True})

@api_bp.get('/auth/me')
def me():
    user=current_user(); return jsonify({'user':safe_user(user) if user else None})

@api_bp.post('/chat')
@login_required
def chat():
    data=request.get_json(silent=True) or {}; prompt=str(data.get('message','')).strip()
    if not prompt: return jsonify({'error':'Message cannot be empty.'}),400
    if len(prompt)>12000: return jsonify({'error':'Message is too long.'}),413
    try: answer=generate_text(prompt, data.get('history') if isinstance(data.get('history'),list) else [])
    except RuntimeError as exc: return jsonify({'error':str(exc),'accepted':False}),503
    return jsonify({'reply':answer,'accepted':True})

@api_bp.get('/transactions')
@login_required
def transactions():
    rows=Transaction.query.filter_by(user_id=current_user().id).order_by(Transaction.created_at.desc()).limit(100).all()
    return jsonify({'transactions':[{'id':x.id,'amount':x.amount,'currency':x.currency,'status':x.status,'description':x.description,'created_at':x.created_at.isoformat()} for x in rows]})

@api_bp.get('/admin/overview')
@admin_required
def admin_overview():
    return jsonify({'users':User.query.count(),'transactions':Transaction.query.count(),'ai':provider_status()})

@api_bp.post('/admin/users/<int:user_id>/premium')
@admin_required
def grant_premium(user_id):
    data=request.get_json(silent=True) or {}; days=data.get('days',30)
    if not isinstance(days,int) or days<1 or days>3650: return jsonify({'error':'days must be between 1 and 3650'}),400
    user=db.session.get(User,user_id)
    if not user: return jsonify({'error':'User not found.'}),404
    user.premium_until=datetime.now(timezone.utc)+timedelta(days=days); db.session.commit()
    return jsonify({'user':safe_user(user)})

@api_bp.delete('/admin/users/<int:user_id>/premium')
@admin_required
def revoke_premium(user_id):
    user=db.session.get(User,user_id)
    if not user: return jsonify({'error':'User not found.'}),404
    user.premium_until=None; db.session.commit(); return jsonify({'user':safe_user(user)})

@api_bp.get('/admin/users')
@admin_required
def admin_users():
    return jsonify({'users':[safe_user(u) for u in User.query.order_by(User.id.desc()).limit(200).all()]})


def support_config():
    cfg = db.session.get(SupportConfig, 1)
    if not cfg:
        cfg = SupportConfig(id=1); db.session.add(cfg); db.session.commit()
    return cfg

def ticket_dict(t):
    return {'id':t.id,'subject':t.subject,'status':t.status,'priority':t.priority,'created_at':t.created_at.isoformat(),'updated_at':t.updated_at.isoformat()}

@api_bp.get('/support/settings')
def support_public_settings():
    c=support_config()
    return jsonify({'chat_enabled':c.enabled,'contact_enabled':c.contact_enabled,'contact_phone':c.contact_phone if c.contact_enabled else '', 'greeting':c.greeting})

@api_bp.post('/support/chat')
@login_required
def support_chat():
    data=request.get_json(silent=True) or {}; message=str(data.get('message','')).strip()
    if not message or len(message)>5000: return jsonify({'error':'پیام خالی یا بیش از حد طولانی است.'}),400
    c=support_config()
    if not c.enabled: return jsonify({'error':'چت هوشمند پشتیبانی موقتاً غیرفعال است.'}),503
    user=current_user()
    own_tx=Transaction.query.filter_by(user_id=user.id).order_by(Transaction.created_at.desc()).limit(5).all()
    context='\n'.join([f"تراکنش {x.id}: {x.amount} {x.currency}، وضعیت {x.status}، {x.description}" for x in own_tx]) or 'تراکنشی ثبت نشده است.'
    system=("تو دستیار پشتیبانی AIMAX هستی. فقط برای حل مشکلات کاربران راهنمایی کن. "
      "هیچ‌وقت ادعا نکن عملی را انجام داده‌ای مگر سرور آن را واقعاً انجام داده باشد. "
      "رمز، کلید API یا اطلاعات دیگران را درخواست یا افشا نکن. تغییر اشتراک، پرداخت، برداشت، حذف حساب و تغییرات حساس را خودسرانه انجام نده؛ برای این موارد تیکت ارجاع بساز. "
      "اگر پاسخ را نمی‌دانی یا مشکل حل نشد، صریح بگو و پیشنهاد ثبت تیکت بده. "
      f"قوانین مدیر: {c.rules}. موضوعات مجاز: {c.allowed_topics}. موضوعات ممنوع: {c.blocked_topics}. "
      f"اطلاعات محدود حساب همین کاربر: نام کاربری {user.username}، نقش {user.role}، تراکنش‌های اخیر: {context}")
    try:
        answer=generate_text(message, [], system_prompt=system)
    except RuntimeError as exc:
        return jsonify({'error':str(exc),'ticket_recommended':True}),503
    return jsonify({'reply':answer,'ticket_recommended':True})

@api_bp.post('/support/tickets')
@login_required
def create_support_ticket():
    data=request.get_json(silent=True) or {}; body=str(data.get('message','')).strip(); subject=str(data.get('subject','درخواست پشتیبانی')).strip()[:200]
    if not body: return jsonify({'error':'متن درخواست الزامی است.'}),400
    t=SupportTicket(user_id=current_user().id,subject=subject or 'درخواست پشتیبانی')
    db.session.add(t); db.session.flush(); db.session.add(SupportMessage(ticket_id=t.id,sender_role='user',body=body)); db.session.commit()
    return jsonify({'ticket':ticket_dict(t)}),201

@api_bp.get('/support/tickets')
@login_required
def my_support_tickets():
    rows=SupportTicket.query.filter_by(user_id=current_user().id).order_by(SupportTicket.updated_at.desc()).limit(100).all()
    return jsonify({'tickets':[ticket_dict(t) for t in rows]})

@api_bp.get('/support/tickets/<int:ticket_id>')
@login_required
def get_support_ticket(ticket_id):
    t=db.session.get(SupportTicket,ticket_id)
    if not t or (t.user_id!=current_user().id and current_user().role!='admin'): return jsonify({'error':'درخواست پیدا نشد.'}),404
    msgs=SupportMessage.query.filter_by(ticket_id=t.id).order_by(SupportMessage.created_at.asc()).all()
    return jsonify({'ticket':ticket_dict(t),'messages':[{'sender':m.sender_role,'body':m.body,'created_at':m.created_at.isoformat()} for m in msgs]})

@api_bp.post('/support/tickets/<int:ticket_id>/messages')
@login_required
def reply_support_ticket(ticket_id):
    t=db.session.get(SupportTicket,ticket_id); user=current_user()
    if not t or (t.user_id!=user.id and user.role!='admin'): return jsonify({'error':'درخواست پیدا نشد.'}),404
    data=request.get_json(silent=True) or {}; body=str(data.get('message','')).strip()
    if not body or len(body)>5000: return jsonify({'error':'متن پیام نامعتبر است.'}),400
    db.session.add(SupportMessage(ticket_id=t.id,sender_role='admin' if user.role=='admin' else 'user',body=body)); t.updated_at=datetime.now(timezone.utc)
    if user.role=='admin' and t.status=='open': t.status='answered'
    db.session.commit(); return jsonify({'ok':True,'ticket':ticket_dict(t)})

@api_bp.get('/admin/support/settings')
@admin_required
def admin_support_settings():
    c=support_config(); return jsonify({'enabled':c.enabled,'contact_enabled':c.contact_enabled,'contact_phone':c.contact_phone,'greeting':c.greeting,'rules':c.rules,'allowed_topics':c.allowed_topics,'blocked_topics':c.blocked_topics})

@api_bp.put('/admin/support/settings')
@admin_required
def update_admin_support_settings():
    data=request.get_json(silent=True) or {}; c=support_config()
    for key in ('enabled','contact_enabled'):
        if key in data: setattr(c,key,bool(data[key]))
    for key,limit in [('contact_phone',40),('greeting',500),('rules',6000),('allowed_topics',2000),('blocked_topics',2000)]:
        if key in data: setattr(c,key,str(data[key]).strip()[:limit])
    db.session.add(AdminAuditLog(admin_id=current_user().id,action='support_settings_updated',details='Support configuration changed'))
    db.session.commit(); return jsonify({'ok':True})

@api_bp.get('/admin/support/tickets')
@admin_required
def admin_support_tickets():
    rows=SupportTicket.query.order_by(SupportTicket.updated_at.desc()).limit(300).all()
    return jsonify({'tickets':[dict(ticket_dict(t),username=db.session.get(User,t.user_id).username) for t in rows]})

@api_bp.patch('/admin/support/tickets/<int:ticket_id>')
@admin_required
def admin_update_ticket(ticket_id):
    t=db.session.get(SupportTicket,ticket_id)
    if not t: return jsonify({'error':'Ticket not found.'}),404
    status=str((request.get_json(silent=True) or {}).get('status',''))
    if status not in ('open','in_progress','answered','closed'): return jsonify({'error':'Invalid status.'}),400
    t.status=status; db.session.add(AdminAuditLog(admin_id=current_user().id,action='support_ticket_status',details=f'ticket={t.id};status={status}')); db.session.commit()
    return jsonify({'ticket':ticket_dict(t)})


# ---------------- Marketplace: internal, external stores, and direct services ----------------
def product_dict(p, include_private=False):
    seller = db.session.get(User, p.seller_id)
    out = {'id':p.id,'title':p.title,'description':p.description,'category':p.category,'price':p.price,'currency':p.currency,
      'seller':seller.username if seller else 'Unknown','seller_id':p.seller_id,'sale_internal':p.sale_internal,'sale_stores':p.sale_stores,
      'sale_direct':p.sale_direct,'status':p.status,'created_at':p.created_at.isoformat()}
    if include_private: out.update({'delivery_url':p.delivery_url,'review_note':p.review_note})
    return out

def order_dict(o):
    p=db.session.get(MarketplaceProduct,o.product_id)
    return {'id':o.id,'product_id':o.product_id,'product_title':p.title if p else 'Removed product','amount':o.amount,'currency':o.currency,'status':o.status,'created_at':o.created_at.isoformat()}

@api_bp.get('/marketplace/products')
def marketplace_products():
    q=MarketplaceProduct.query.filter_by(status='approved', sale_internal=True).order_by(MarketplaceProduct.created_at.desc()).limit(100).all()
    return jsonify({'products':[product_dict(p) for p in q], 'payment_ready':False, 'payment_message':'Checkout is not enabled until a verified payment gateway is configured.'})

@api_bp.get('/marketplace/mine')
@login_required
def marketplace_mine():
    u=current_user()
    products=MarketplaceProduct.query.filter_by(seller_id=u.id).order_by(MarketplaceProduct.created_at.desc()).all()
    orders=MarketplaceOrder.query.filter_by(buyer_id=u.id).order_by(MarketplaceOrder.created_at.desc()).limit(100).all()
    direct=DirectOrderRequest.query.filter_by(buyer_id=u.id).order_by(DirectOrderRequest.created_at.desc()).limit(100).all()
    pubs=StorePublicationRequest.query.filter_by(seller_id=u.id).order_by(StorePublicationRequest.created_at.desc()).limit(100).all()
    return jsonify({'products':[product_dict(p,True) for p in products], 'orders':[order_dict(o) for o in orders],
      'direct_requests':[{'id':x.id,'title':x.title,'status':x.status,'created_at':x.created_at.isoformat()} for x in direct],
      'publication_requests':[{'id':x.id,'product_id':x.product_id,'store':x.store,'status':x.status,'note':x.note,'external_url':x.external_url} for x in pubs]})

@api_bp.post('/marketplace/products')
@login_required
def marketplace_create_product():
    d=request.get_json(silent=True) or {}; title=str(d.get('title','')).strip(); desc=str(d.get('description','')).strip()
    if not title or len(title)>160 or not desc or len(desc)>10000: return jsonify({'error':'Title and description are required; description must be under 10,000 characters.'}),400
    try: price=int(d.get('price',0))
    except (TypeError,ValueError): return jsonify({'error':'Invalid price.'}),400
    if price<0 or price>10**12: return jsonify({'error':'Price is outside the allowed range.'}),400
    channels=d.get('channels') if isinstance(d.get('channels'),list) else ['internal']
    allowed={'internal','stores','direct'}
    if not channels or not set(channels).issubset(allowed): return jsonify({'error':'Select at least one valid sales channel.'}),400
    p=MarketplaceProduct(seller_id=current_user().id,title=title,description=desc,category=str(d.get('category','digital'))[:40],price=price,
      currency='IRR',delivery_url=str(d.get('delivery_url','')).strip()[:1000] or None,
      sale_internal='internal' in channels,sale_stores='stores' in channels,sale_direct='direct' in channels,status='pending')
    db.session.add(p); db.session.commit()
    return jsonify({'product':product_dict(p,True),'message':'Product submitted for administrator review. It is not visible for sale until approved.'}),201

@api_bp.post('/marketplace/products/<int:product_id>/order')
@login_required
def marketplace_order(product_id):
    p=db.session.get(MarketplaceProduct,product_id)
    if not p or p.status!='approved' or not p.sale_internal: return jsonify({'error':'Product is not available for internal sale.'}),404
    if p.seller_id==current_user().id: return jsonify({'error':'You cannot buy your own product.'}),400
    # Create an order record, but never mark it paid without a verified gateway callback.
    o=MarketplaceOrder(product_id=p.id,buyer_id=current_user().id,seller_id=p.seller_id,amount=p.price,currency=p.currency,status='pending_payment')
    db.session.add(o); db.session.commit()
    return jsonify({'order':order_dict(o),'checkout_ready':False,'message':'Order recorded as pending. Payment is unavailable until an approved gateway is connected; no money has been charged.'}),201

@api_bp.post('/marketplace/direct-orders')
@login_required
def marketplace_direct_order():
    d=request.get_json(silent=True) or {}; title=str(d.get('title','')).strip(); details=str(d.get('details','')).strip()
    if not title or not details or len(title)>160 or len(details)>10000: return jsonify({'error':'Title and details are required.'}),400
    product_id=d.get('product_id'); seller_id=None
    if product_id:
        try: product_id=int(product_id)
        except (TypeError,ValueError): return jsonify({'error':'Invalid product id.'}),400
        p=db.session.get(MarketplaceProduct,product_id)
        if not p or p.status!='approved' or not p.sale_direct: return jsonify({'error':'This product does not accept direct orders.'}),404
        seller_id=p.seller_id
    budget=d.get('budget')
    try: budget=int(budget) if budget not in (None,'') else None
    except (TypeError,ValueError): return jsonify({'error':'Invalid budget.'}),400
    r=DirectOrderRequest(buyer_id=current_user().id,seller_id=seller_id,product_id=product_id,title=title,details=details,budget=budget)
    db.session.add(r); db.session.commit()
    return jsonify({'request_id':r.id,'status':r.status,'message':'Request submitted. No payment has been taken; price and delivery must be agreed with the seller.'}),201

@api_bp.post('/marketplace/products/<int:product_id>/publish')
@login_required
def marketplace_publish_request(product_id):
    p=db.session.get(MarketplaceProduct,product_id); d=request.get_json(silent=True) or {}; store=str(d.get('store','')).lower()
    if not p or p.seller_id!=current_user().id: return jsonify({'error':'Product not found.'}),404
    if not p.sale_stores: return jsonify({'error':'External store publishing was not selected for this product.'}),400
    if store not in ('cafebazaar','myket'): return jsonify({'error':'Supported destinations: cafebazaar or myket.'}),400
    r=StorePublicationRequest(product_id=p.id,seller_id=p.seller_id,store=store)
    db.session.add(r); db.session.commit()
    return jsonify({'request_id':r.id,'status':r.status,'message':'Publishing request saved. AIMAX does not yet have official store publishing credentials; this is not a submission to the store.'}),201

@api_bp.get('/admin/marketplace')
@admin_required
def admin_marketplace():
    products=MarketplaceProduct.query.order_by(MarketplaceProduct.created_at.desc()).limit(300).all()
    orders=MarketplaceOrder.query.order_by(MarketplaceOrder.created_at.desc()).limit(300).all()
    direct=DirectOrderRequest.query.order_by(DirectOrderRequest.created_at.desc()).limit(300).all()
    pubs=StorePublicationRequest.query.order_by(StorePublicationRequest.created_at.desc()).limit(300).all()
    return jsonify({'products':[product_dict(p,True) for p in products], 'orders':[order_dict(o) for o in orders],
      'direct_requests':[{'id':x.id,'buyer':(db.session.get(User,x.buyer_id).username if db.session.get(User,x.buyer_id) else ''),'title':x.title,'status':x.status,'details':x.details,'budget':x.budget} for x in direct],
      'publication_requests':[{'id':x.id,'product_id':x.product_id,'store':x.store,'status':x.status,'note':x.note,'external_url':x.external_url} for x in pubs]})

@api_bp.patch('/admin/marketplace/products/<int:product_id>')
@admin_required
def admin_review_product(product_id):
    p=db.session.get(MarketplaceProduct,product_id)
    if not p: return jsonify({'error':'Product not found.'}),404
    d=request.get_json(silent=True) or {}; status=str(d.get('status',''))
    if status not in ('approved','rejected','needs_changes','disabled'): return jsonify({'error':'Invalid review status.'}),400
    p.status=status; p.review_note=str(d.get('review_note',''))[:1000]
    db.session.add(AdminAuditLog(admin_id=current_user().id,action='marketplace_product_review',details=f'product={p.id};status={status}'))
    db.session.commit(); return jsonify({'product':product_dict(p,True)})

@api_bp.patch('/admin/marketplace/publications/<int:request_id>')
@admin_required
def admin_review_publication(request_id):
    r=db.session.get(StorePublicationRequest,request_id)
    if not r: return jsonify({'error':'Publication request not found.'}),404
    d=request.get_json(silent=True) or {}; status=str(d.get('status',''))
    if status not in ('requested','prepared','submitted','published','rejected'): return jsonify({'error':'Invalid status.'}),400
    r.status=status; r.note=str(d.get('note',''))[:1000]; r.external_url=str(d.get('external_url',''))[:1000]
    db.session.add(AdminAuditLog(admin_id=current_user().id,action='marketplace_publication_update',details=f'request={r.id};status={status}'))
    db.session.commit(); return jsonify({'ok':True})
