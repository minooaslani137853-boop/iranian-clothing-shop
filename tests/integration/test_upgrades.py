import pytest
pytestmark = pytest.mark.integration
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


def test_private_support(app):
    from app.models import User
    guest, admin = app.test_client(), app.test_client()
    assert post(guest, '/support', body='hello').json['messages'][0]['body'] == 'hello'
    assert admin.get('/support').json['messages'] == []
    assert guest.get('/admin/threads').status_code == 302
    post(admin, '/register', email='desk@example.org', password='abcdefgh')
    User.query.one().is_admin = True
    db.session.commit()
    assert admin.get('/admin/threads').json[0]['unread']
    post(admin, '/admin/threads/1', body='answer')
    assert guest.get('/support').json['messages'][-1]['staff']
    post(admin, '/admin/threads/1', action='close')
    assert post(guest, '/support', body='more').status_code == 409
    assert not post(admin, '/admin/threads/1', action='open').json['closed']


def test_provider(app):
    from unittest.mock import Mock
    provider = Mock()
    app.config['AI_PROVIDER'] = provider
    db.session.add_all([Product(name='blue', stock=1, price_toman=20, size='M'),
                        Product(name='gone', stock=0, price_toman=30)])
    db.session.commit()
    c = app.test_client()
    assert not post(c, '/style', question='حسابان').json['items']
    provider.choose.assert_not_called()
    provider.choose.return_value = [1]
    response = post(c, '/style', question='لباس زمستان', height='170', weight='65').json
    assert response['mode'] == 'هوش مصنوعی'
    assert response['items'][0]['url'] == '/products/1'
    provider.choose.return_value = [2]
    assert 'قانون' in post(c, '/style', question='لباس').json['mode']
    provider.choose.side_effect = TimeoutError()
    assert 'قانون' in post(c, '/style', question='سایز').json['mode']


def test_style_rate(app):
    app.config['AI_API_KEY'] = None
    c = app.test_client()
    assert post(c, '/style', question='سایز', height='12').status_code == 400
    for _ in range(9):
        assert 'آبی' in post(c, '/style', question='لباس آبی').json['answer']
    assert post(c, '/style', question='لباس').status_code == 429


def test_headers_and_throttle(app):
    c = app.test_client()
    assert c.get('/login').headers['X-Frame-Options'] == 'DENY'
    for _ in range(12):
        assert post(c, '/login', email='bad', password='x').status_code == 400
    assert post(c, '/login').status_code == 429


def test_variant_and_category_links(app):
    db.session.add_all([Product(name='coat', category='outer', color=c, size=s, stock=1, price_toman=10)
                        for c, s in [('black', 'S'), ('blue', 'M')]])
    db.session.commit()
    client = app.test_client()
    assert b'category=outer#catalog' in client.get('/products').data
    assert b'/products/2' in client.get('/products/1').data
    assert b'blue' in client.get('/products/2').data


def test_local_gallery(app, tmp_path, monkeypatch):
    db.session.add(Product(name='coat', stock=1, price_toman=30, image_path='images/coat.jpg'))
    db.session.commit()
    monkeypatch.setattr(app, "static_folder", str(tmp_path))
    folder = tmp_path / "images" / "1"
    folder.mkdir(parents=True)
    (folder / "back.webp").touch()
    html = app.test_client().get('/products/1').data
    assert b'/static/images/coat.jpg' in html
    assert b'/static/images/1/back.webp' in html
