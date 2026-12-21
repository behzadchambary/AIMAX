def test_market_products(client):
    r=client.get("/api/market/products")
    assert r.status_code==200 and r.get_json()["products"]==[]
