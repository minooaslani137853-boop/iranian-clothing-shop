import pytest

from app.extensions import db
from app.models import Cart, CartItem, OrderItem, Product
from app.services.sizes import split_sizes
from tests.integration.test_orders import checkout, post

pytestmark = pytest.mark.integration


@pytest.mark.parametrize('raw,expected', [
    ('S.M.L', ['S', 'M', 'L']), ('S,M، L', ['S', 'M', 'L']),
    ('s m l', ['S', 'M', 'L']), ('M-L', ['M', 'L']),
    ('۳۸ ۴۰ ۴۲', ['38', '40', '42']), ('SوM / L و XL', ['S', 'M', 'L', 'XL']),
    ('فری سایز،کوچک و متوسط', ['فری‌سایز', 'کوچک', 'متوسط']),
])
def test_split(raw, expected):
    assert split_sizes(raw) == expected


def item(size, stock, color='آبی'):
    return Product(name='مانتو', category='مانتو', size=size, color=color, stock=stock,
                   price_toman=470000)


def test_upgrade_preserves_stock_and_cart(app):
    legacy = item('S.M.L.M', 8)
    db.session.add_all([legacy, item('S/M/L', 1, 'کرم'), item('M', 2)])
    cart = Cart()
    db.session.add(CartItem(cart=cart, product=legacy, quantity=1))
    db.session.commit()
    client = app.test_client()
    with client.session_transaction() as session:
        session['cart_id'] = cart.id
    for changes in (2, 0):
        result = app.test_cli_runner().invoke(args=['upgrade-db'])
        assert result.exit_code == 0, result.exception
        assert f'Split {changes} product rows.' in result.output
        db.session.expire_all()
        assert sorted((p.color, p.size, p.stock) for p in Product.query.all()) == [
            ('آبی', 'L', 2), ('آبی', 'M', 5), ('آبی', 'S', 3),
            ('کرم', 'L', 0), ('کرم', 'M', 0), ('کرم', 'S', 1)]
        assert CartItem.query.one().needs_size
        assert client.get('/checkout').status_code == 400


def test_purchase_checks_combination_and_records_size(app):
    client = app.test_client()
    blue, sold, green = item('M', 2), item('L', 0), item('M', 12, 'سبز')
    db.session.add_all([blue, sold, green])
    db.session.commit()
    data = dict(product_id=blue.id, quantity=1, color='آبی')
    for overrides in ({}, dict(size=''), dict(size='L'), dict(color='سبز', size='M'),
                      dict(product_id=sold.id, size='L'), dict(size='M', quantity=3)):
        assert post(client, '/cart/items', data | overrides).status_code == 400
    assert not CartItem.query.count()
    data.update(size='M', quantity=2)
    assert post(client, '/cart/items', data).status_code == 302
    assert post(client, '/cart/items', data).status_code == 400
    assert 'آبی · M' in client.get('/checkout').get_data(as_text=True)
    with client.session_transaction() as s:
        key = s['checkout']['key']
    assert checkout(client, key).status_code == 302
    assert (blue.stock, sold.stock, green.stock) == (0, 0, 12)
    assert OrderItem.query.one().variant_label == 'آبی · M'
    response = post(client, '/style', dict(question='مانتو سایز M'))
    assert [i['name'] for i in response.json['items']] == ['مانتو · سبز M']


def test_invalid_inventory_table_is_atomic(app):
    from app.models import User
    user = User(email='inventory@example.org', password_hash='unused', is_admin=True)
    db.session.add(user)
    db.session.commit()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user.id
    row = dict(name='مانتو', category='مانتو', color='آبی', size='M', stock=2,
               price_toman=470000, extra_size='XL', extra_stock=0)
    for invalid in [dict(size='M.L'), dict(extra_size='L,S'), dict(extra_size='m'),
                    dict(extra_stock=-1), dict(extra_size=['S','L'])]:
        assert post(client, '/admin/products/new', row | invalid).status_code == 400
        assert Product.query.count() == 0
    assert post(client, '/admin/products/new', row).status_code == 302
    assert post(client, '/admin/products/new', row).status_code == 400
    assert Product.query.count() == 2
