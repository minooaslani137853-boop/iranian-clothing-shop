import pytest

from app import create_app
from app.extensions import db
from app.models import Category, Product, OrderItem, User
from app.services.editorial import write_details
from tests.integration.test_orders import post, checkout

pytestmark = pytest.mark.integration


def test_upgrade_20_preserves_legacy_data(tmp_path):
    app = create_app(dict(TESTING=True, MEDIA_ROOT=tmp_path,
                          SQLALCHEMY_DATABASE_URI=f'sqlite:///{tmp_path / "legacy.sqlite"}'))
    with app.app_context():
        db.create_all()
        db.session.add_all([Category(name='کت'), Product(name='کت', category='کت', price_toman=700000,
                              size='M', stock=5, photo_order=['local'], image_path='images/coat.jpg')])
        db.session.commit()
        write_details(1, dict(model='OLD-7', material='پشم'))
        # Reconstruct the prior schema only in this test's temporary database.
        with db.engine.begin() as conn:
            for table, field in [('product','discount_percent'), ('product','specifications'), ('category','size_chart')]:
                conn.exec_driver_sql(f'ALTER TABLE {table} DROP COLUMN {field}')
        for _ in range(2):
            upgrade = app.test_cli_runner().invoke(args=['upgrade-db'])
            assert upgrade.exit_code == 0, upgrade.exception
            db.session.remove()
            p = Product.query.one()
            assert (p.size, p.stock, p.final_price, p.photo_order) == ('M', 5, 700000, ['local'])
            assert Category.query.filter_by(name='کت').one().size_chart == {}
            html = app.test_client().get('/products/1').get_data(as_text=True)
            assert 'OLD-7' in html and 'پشم' in html


def test_discount_from_admin_to_order(app):
    client = app.test_client()
    user = User(email='staff@test.org', password_hash='unused', is_admin=True)
    db.session.add(user)
    db.session.commit()
    with client.session_transaction() as s:
        s['user_id'] = user.id
    row = dict(name='دامن', category='دامن', size='S', stock=4, price_toman=1000000,
               is_active='1', color='کرم', model_size='M', features='زیپ مخفی\nدو جیب',
               wash='شست‌وشوی ملایم', material='کتان', fit='استاندارد', extra_size='M', extra_stock=1)
    for invalid in [-1, 101, '2.5']:
        assert post(client,'/admin/products/new',dict(row,discount_percent=invalid)).status_code == 400
    assert Product.query.count() == 0
    assert post(client,'/admin/products/new',dict(row,discount_percent=40)).status_code == 302
    assert [p.final_price for p in Product.query.all()] == [600000, 600000]
    category = Category.query.one()
    path = f'/admin/categories/{category.id}/chart'
    data = dict(chart_size='S', measure_0='165', measure_1='90', measure_2='68', measure_3='95', measure_4='')
    assert post(client,path,data).status_code == 302
    guest = app.test_client()
    assert guest.get(path).status_code == 302
    page = guest.get('/products/1').get_data(as_text=True)
    for field in ['کتان','استاندارد','شست‌وشوی ملایم','زیپ مخفی','دو جیب','165','ذخیره ۴۰٪']:
        assert field in page
    assert 'دامن' in guest.get('/products?max_price=600000').get_data(as_text=True)
    assert 'data-product="1"' not in guest.get('/products?min_price=600001').get_data(as_text=True)
    assert post(guest,'/cart/items',dict(product_id=1, quantity=2, size='S', price=1)).status_code == 302
    assert '1,200,000' in guest.get('/cart').get_data(as_text=True)
    assert '1,200,000' in guest.get('/checkout').get_data(as_text=True)
    with guest.session_transaction() as s:
        key = s['checkout']['key']
    p = db.session.get(Product,1)
    p.discount_percent = 10
    db.session.commit()
    assert checkout(guest,key).status_code == 409
    assert not OrderItem.query.count()
    assert '1,800,000' in guest.get('/checkout').get_data(as_text=True)
    with guest.session_transaction() as s:
        key = s['checkout']['key']
    assert checkout(guest,key).status_code == 302
    assert OrderItem.query.one().unit_price_toman == 900000


def test_similar_links_only_return_available_category_and_size(app):
    for name, category, size, stock, active in [('الف','مانتو','S',3,True), ('ب','مانتو','S',0,True),
            ('ج','کت','S',2,True), ('د','مانتو','M',1,True), ('ه','مانتو','S',1,False)]:
        db.session.add(Product(name=name, category=category, size=size, stock=stock,
                               is_active=active, price_toman=500))
    db.session.commit()
    html = app.test_client().get('/products', query_string=dict(category='مانتو', size='S',
                                  exact=1, available=1)).get_data(as_text=True)
    assert html.count('class="product-card"') == 1
    assert 'data-product="1"' in html
