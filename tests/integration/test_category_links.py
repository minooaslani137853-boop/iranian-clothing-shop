import pytest
from app.extensions import db
from app.models import Category, Product, User, Cart, CartItem, category_department, product_category
from app.services.departments import DEFAULTS, ROOTS
from tests.integration.test_orders import post

pytestmark = pytest.mark.integration


def upgrade(app):
    result = app.test_cli_runner().invoke(args=['upgrade-db'])
    assert result.exit_code == 0, result.exception
    db.session.remove()


def test_upgrade_old_schema_preserves_custom_data(app):
    old = Category(name='کالای محلی',sizes='S,M',color='#123456',listing={'guide':'قدیمی'})
    db.session.add(old)
    db.session.flush()
    db.session.add(Category(name='مانتو', parent_id=old.id, sizes='S,L', color='#456789',
                            size_chart={'S':['165']},listing={'title':'قدیم'}))
    p = Product(name='مدل مشتری',category='تیشرت',price_toman=520000,stock=4,size='M')
    db.session.add(CartItem(cart=Cart(), product=p, quantity=2))
    db.session.commit()
    db.session.remove()
    product_category.drop(db.engine)
    category_department.drop(db.engine)
    with db.engine.begin() as conn:
        conn.exec_driver_sql('ALTER TABLE category DROP COLUMN catalog_key')
    for _ in range(2):
        upgrade(app)
        rows = {c.name:c for c in Category.query.all()}
        assert len(rows)==24 and set(DEFAULTS) <= rows.keys()
        assert rows['مانتو'].parent_id==rows['کالای محلی'].id
        assert rows['مانتو'].sizes=='S,L' and rows['مانتو'].color=='#456789'
        assert rows['مانتو'].size_chart=={'S':['165']} and rows['مانتو'].listing=={'title':'قدیم'}
        assert rows['کالای محلی'].listing['guide']=='قدیمی'
        for name, (_,_,parents) in DEFAULTS.items():
            assert {d.name for d in rows[name].departments}==set(parents)
        item = Product.query.one()
        assert (item.id,item.category,item.stock,item.price_toman,item.size)==(1,'تیشرت',4,520000,'M')
        assert CartItem.query.one().quantity==2
        for name in ['تیشرت','تی‌شرت',*ROOTS]:
            assert 'data-product="1"' in app.test_client().get('/products',query_string={'category':name}).get_data(as_text=True)


@pytest.fixture
def manager(app):
    upgrade(app)
    user = User(email='owner@example.net', password_hash='unused',is_admin=True)
    db.session.add(user)
    db.session.commit()
    c = app.test_client()
    with c.session_transaction() as s:
        s['user_id']=user.id
    return c


def test_multi_category_variants_and_repeated_upgrade(app,manager):
    sport = Category.query.filter_by(name='لباس ورزشی').one()
    casual = Category.query.filter_by(name='لباس راحتی').one()
    data = dict(name='هودی تست',category='هودی و سوییشرت',color='آبی',gender='یونیسکس',size='M',
                stock=4,price_toman=420000,is_active='1',edit_categories=1,
                extra_category=[sport.id,casual.id,sport.id])
    assert post(manager,'/admin/products/new',dict(data,extra_size='L',extra_stock=1)).status_code==302
    assert Product.query.count()==2
    for p in Product.query.all():
        assert {c.name for c in p.extra_categories}=={'لباس ورزشی','لباس راحتی'}
    assert post(manager,'/admin/categories',dict(action='delete',id=sport.id)).status_code==302
    assert db.session.get(Category,sport.id)
    assert 'هودی تست' in manager.get('/admin/products',query_string={'category':'لباس ورزشی'}).get_data(as_text=True)
    for name in ['هودی و سوییشرت','لباس ورزشی','لباس راحتی',*ROOTS]:
        html = manager.get('/products',query_string={'category':name}).get_data(as_text=True)
        assert html.count('class="product-card"')==1
    assert post(manager,'/admin/products/1/edit',dict(data,extra_category=99999)).status_code==400
    assert post(manager,'/admin/products/1/edit',dict(data,extra_category=casual.id,sync_model='1')).status_code==302
    upgrade(app)
    for p in Product.query.all():
        assert p.category=='هودی و سوییشرت'
        assert [c.name for c in p.extra_categories]==['لباس راحتی']


def test_shared_visibility_and_gender(app,manager):
    for g in ['زنانه','مردانه','یونیسکس','']:
        db.session.add(Product(name='کفش '+g,gender=g,category='کفش',price_toman=1000,stock=2))
    db.session.commit()
    def products(**query):
        html = manager.get('/products',query_string=query).get_data(as_text=True)
        return [i for i in range(1,5) if f'data-product="{i}"' in html]
    assert products(category='مردانه')==[2,3,4]
    assert products(category='کفش',department='زنانه')==[1,3,4]
    assert products(category='کفش')==[1,2,3,4]
    for root in ROOTS:
        c = Category.query.filter_by(name=root).one()
        post(manager,'/admin/categories',dict(action='toggle',id=c.id))
        assert not products(category=root)
        if root=='زنانه':
            assert products(category='مردانه')==[2,3,4]
    assert not products(category='کفش')


def test_admin_rename_and_department_survive(app,manager):
    coat = Category.query.filter_by(name='پالتو').one()
    male = Category.query.filter_by(name='مردانه').one()
    payload=dict(action='edit',id=coat.id,name='پالتو بلند',icon='پالتو',sizes='M,XL',
                 color='#123abc',edit_departments='1',department=male.id)
    assert post(manager,'/admin/categories',payload).status_code==302
    upgrade(app)
    assert not Category.query.filter_by(name='پالتو').first()
    row=Category.query.filter_by(name='پالتو بلند').one()
    assert row.sizes=='M,XL' and [r.name for r in row.departments]==['مردانه']
