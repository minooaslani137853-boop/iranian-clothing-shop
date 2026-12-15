from app.extensions import db
from app.models import Product


def post(client, path, **data):
    client.get('/products')
    with client.session_transaction() as s:
        data['csrf_token'] = s['csrf_token']
    return client.post(path, data=data)


def test_saved_and_review(app):
    db.session.add(Product(name='shirt', stock=2, price_toman=200))
    db.session.commit()
    c = app.test_client()
    assert post(c, '/products/1/save').status_code == 302
    assert b'shirt' in c.get('/products?saved=1').data
    assert post(c, '/products/1/review', stars=5, body='fine').status_code == 403
    post(c, '/register', email='a@example.org', password='abc123456')
    assert post(c, '/products/1/review', stars=5, body='fine').status_code == 302
    assert b'fine' in c.get('/products/1').data


def test_coupon(app):
    app.config['DISCOUNT_CODE'] = 'valid'
    db.session.add(Product(name='shirt', stock=2, price_toman=200))
    db.session.commit()
    c = app.test_client()
    post(c, '/cart/items', product_id=1, quantity=1)
    assert post(c, '/discount', code='invalid').status_code == 400
    assert post(c, '/discount', code='valid').status_code == 302
    assert b'180' in c.get('/checkout').data
