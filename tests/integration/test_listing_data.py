import pytest

from app.extensions import db
from app.models import Cart, Category, CustomerOrder, OrderItem, Product, User
from tests.integration.test_orders import post

pytestmark = pytest.mark.integration


def test_admin_content_and_safe_links(app):
    client = app.test_client()
    db.session.add_all([Category(name='کت'), User(email='editor@example.org',is_admin=True,password_hash='unused')])
    db.session.commit()
    path = '/admin/categories/1/listing'
    assert client.get(path).status_code == 302
    with client.session_transaction() as s:
        s['user_id'] = 1
    assert client.get(path).status_code == 200
    data = dict(guide='قد مناسب کت',title='کت روزمره',question2='چه سایزی؟',answer2='از جدول کمک بگیرید.',
                banner1='بهار',image1='/media/banner.webp',link1='/style')
    assert post(client,path,data).status_code == 302
    for bad in ['//example.org','javascript:alert(1)','/\\example.org']:
        assert post(client,path,dict(link1=bad)).status_code == 400
    assert post(client,path,dict(question1='بدون پاسخ')).status_code == 400
    assert Category.query.one().listing['banner1'] == 'بهار'
    html = client.get('/products',query_string=dict(category='کت')).get_data(as_text=True)
    assert all(data[k] in html for k in ('title','guide','answer2'))


def test_upgrade_listing_twice(app):
    db.session.add(Category(name='کت',size_chart={'S':['40']}))
    db.session.commit()
    db.session.remove()
    with db.engine.begin() as conn:
        conn.exec_driver_sql('ALTER TABLE category DROP COLUMN listing')
    for _ in range(2):
        result = app.test_cli_runner().invoke(args=['upgrade-db'])
        assert result.exit_code == 0, result.exception
        row = Category.query.filter_by(name='کت').one()
        assert row.size_chart == {'S':['40']}
        row.listing = dict(guide='کت زمستانی')
        db.session.commit()
    assert Category.query.filter_by(name='کت').one().listing['guide'] == 'کت زمستانی'


def test_best_uses_confirmed_sales(app):
    for i,status in enumerate(['pending','paid']):
        p = Product(name=f'کت {i}',price_toman=100,stock=2)
        order = CustomerOrder(cart=Cart(),recipient_name='مینا',phone='09123456789',address='تهران',
                              status=status,total_toman=100*(3-i))
        order.items.append(OrderItem(product=p,product_name=p.name,unit_price_toman=100,quantity=3-i))
        db.session.add(order)
    db.session.commit()
    html = app.test_client().get('/products?sort=best').get_data(as_text=True)
    assert html.index('data-product="2"') < html.index('data-product="1"')


def test_product_fields_flow_to_category_filters(app):
    parent = Category(name='پوشاک')
    db.session.add_all([parent, User(email='catalog@test.org',password_hash='unused',is_admin=True)])
    db.session.flush()
    db.session.add_all([Category(name=n,parent_id=parent.id) for n in ['بلوز','پیراهن']])
    db.session.commit()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = 1
    attrs = dict(material='پنبه', collar='گرد', sleeve='کوتاه', season='تابستان', fit='آزاد')
    data = dict(name='بلوز دریا', category='بلوز', size='S', stock=2, price_toman=300000,
                color='سفید', is_active='1', labels='جدید، ۱۰۰٪ نخ', discount_percent=20, **attrs)
    assert post(client, '/admin/products/new', data).status_code == 302
    query = dict(category='پوشاک',sale=1,available=1,**attrs)
    html = client.get('/products',query_string=query).get_data(as_text=True)
    assert all(s in html for s in ['زیردسته‌ها','بلوز دریا','۱۰۰٪ نخ','تخفیف ویژه','240,000','<del'])
    for key in attrs:
        response = client.get('/products',query_string={**query,key:'دیگر'})
        assert 'محصولی یافت نشد' in response.get_data(as_text=True)
    child = client.get('/products',query_string={'category':'بلوز'}).get_data(as_text=True)
    assert all(s in child for s in ['مسیر صفحه','پوشاک','دسته‌های مرتبط','پیراهن'])
