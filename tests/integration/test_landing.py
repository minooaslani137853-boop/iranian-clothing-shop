from time import time
from app.models import Subscriber


def test_newsletter(app):
    client = app.test_client()
    html = client.get('/products').get_data(as_text=True)
    assert 'پرفروش‌ها' in html and 'تازه‌های پوشه' in html and 'data-end' not in html
    with client.session_transaction() as s:
        token = s['csrf_token']
    for _ in range(2):
        assert client.post('/newsletter', data=dict(email='A@example.org', csrf_token=token)).status_code == 302
    assert Subscriber.query.one().email == 'a@example.org'


def test_public_offer_expiry(app):
    app.config.update(DISCOUNT_CODE='TEST10', PUBLIC_OFFER_UNTIL=int(time())+120)
    client = app.test_client()
    assert b'data-end' in client.get('/products').data
    with client.session_transaction() as s:
        data = dict(csrf_token=s['csrf_token'], code='TEST10')
    assert client.post('/discount', data=data).status_code == 302
    app.config['PUBLIC_OFFER_UNTIL'] = 1
    assert client.post('/discount', data=data).status_code == 400
    assert b'TEST10' not in client.get('/products').data
