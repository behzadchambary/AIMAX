from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from ..extensions import db
from ..models import MarketProduct
bp=Blueprint("market",__name__)
@bp.get("/products")
def products():
    rows=MarketProduct.query.filter_by(status="approved").all()
    return jsonify({"ok":True,"products":[{"id":p.id,"title":p.title,"description":p.description,
        "category":p.category,"price_irr":p.price_irr,"sales_routes":p.sales_routes} for p in rows]})
@bp.post("/products")
@login_required
def submit():
    d=request.get_json(silent=True) or {}
    try: price=int(d.get("price_irr",0))
    except (TypeError,ValueError): return jsonify({"ok":False,"error":"invalid_price"}),400
    routes=d.get("sales_routes",[])
    if not d.get("title") or not d.get("category") or price<0 or not isinstance(routes,list) or any(x not in {"internal","stores","direct"} for x in routes):
        return jsonify({"ok":False,"error":"invalid_product_data"}),400
    p=MarketProduct(seller_id=current_user.id,title=str(d["title"])[:180],
       description=str(d.get("description","")),category=str(d["category"])[:60],
       price_irr=price,sales_routes=routes,delivery_url=d.get("delivery_url"),status="pending")
    db.session.add(p);db.session.commit()
    return jsonify({"ok":True,"id":p.id,"status":"pending_review"}),201
