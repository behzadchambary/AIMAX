def test_subscription_plans_are_listed(client):
    response = client.get('/api/billing/plans')
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] is True
    assert {plan['code'] for plan in data['plans']} == {'free', 'pro', 'premium'}
    pro = next(plan for plan in data['plans'] if plan['code'] == 'pro')
    assert pro['price_toman'] == 309
