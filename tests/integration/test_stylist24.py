import pytest

from app.extensions import db
from app.models import Category, Product, StyleHistory, CartItem, CustomerOrder, User
from app.services.outfits import outfits, inventory
from tests.integration.test_orders import post, prepare, checkout

pytestmark = pytest.mark.integration


@pytest.fixture
def wardrobe(app):
    db.session.add_all([Category(name='هودی',size_chart={'M':['۱۶۵-۱۷۵'],'L':['۱۸۰']}),
                        Category(name='مخفی', active=False)])
    for name, cat, color, size, stock in [
        ('هودی آسمان','هودی','آبی','M',5),('هودی آسمان','هودی','آبی','L',2),
        ('مدل دوم','پیراهن','سبز','M',3), ('مدل سوم','پیراهن','قرمز','M',3),
        ('جین','شلوار','سرمه‌ای','40',3), ('راسته','شلوار','نارنجی','42',4),
        ('کیف دستی','کیف','سفید','متوسط',4), ('کلاه بافت','کلاه','کرم','فری‌سایز',5),
        ('پایان','هودی','آبی','S',0),('پنهان','مخفی','آبی','M',4)]:
        db.session.add(Product(name=name,category=cat,color=color,size=size,stock=stock,price_toman=300000))
    db.session.add(Product(name='غیرفعال',category='شلوار',price_toman=1,stock=3,is_active=False))
    db.session.commit()
    return app.test_client()


def consent(c,action='accept'):
    assert post(c,'/style/privacy',dict(action=action)).status_code == 302


def first_top(client, path='/style'):
    html = client.get(path).get_data(as_text=True)
    assert 'با توجه به علاقه' not in html
    return html.split('class="look-items">', 1)[1].split('</a>', 1)[0]


def test_same_trousers_different_favorites(app, wardrobe):
    first, second = wardrobe, app.test_client()
    for number, (client, favorite) in enumerate([(first, 1), (second, 3)]):
        user = User(email=f'look-{number}@example.org')
        user.set_password('testing-only')
        db.session.add(user)
        db.session.commit()
        assert post(client, '/login', dict(email=user.email, password='testing-only')).status_code == 302
        consent(client)
        post(client, f'/products/{favorite}/save')

    assert 'هودی آسمان' in first_top(first, '/products/5?choose=1')
    assert 'مدل دوم' in first_top(second, '/products/5?choose=1')
    consent(first, 'clear')
    assert 'مدل سوم' in first_top(first, '/products/5?choose=1')
    assert 'مدل دوم' in first_top(second, '/products/5?choose=1')


def test_opt_in_and_erasure(app,wardrobe):
    c = wardrobe
    c.get('/products/1')
    consent(c,'decline')
    post(c,'/products/1/save')
    assert not StyleHistory.query.count()
    with c.session_transaction() as s:
        assert 'style_guest' not in s
    consent(c)
    c.get('/products',query_string={'category':'هودی'})
    c.get('/products/1')
    post(c,'/products/2/save')
    post(c,'/cart/items',dict(product_id=1,size='M',quantity=1))
    row = StyleHistory.query.one()
    assert row.owner.startswith('guest:')
    assert row.events == [['category','هودی'],['view',1],['favorite',2],['cart',1]]
    assert 'هودی آسمان' in first_top(c)
    other = app.test_client()
    assert 'مدل سوم' in first_top(other)
    assert c.post('/style/privacy',data={'action':'clear'}).status_code==400
    consent(c,'clear')
    c.get('/products/1')
    assert StyleHistory.query.count()==0 and CartItem.query.count()==1
    with c.session_transaction() as s:
        assert 'style_guest' not in s and s['saved']==[1,2]


def test_prior_and_new_orders(app,wardrobe):
    c = wardrobe
    p = db.session.get(Product,8)
    assert checkout(c,prepare(c,p)).status_code==302
    from app.services.interests import preferences
    with c:
        c.get('/style')
        assert preferences() == [['purchase', 8]]
    assert checkout(c,prepare(c,p)).status_code==302
    with c:
        c.get('/style')
        assert preferences() == [['purchase', 8], ['purchase', 8]]
    consent(c,'clear')
    with c:
        c.get('/style')
        assert not preferences()
    assert CustomerOrder.query.count()==2


def test_account_and_guest_are_separate(app,wardrobe):
    c = wardrobe
    user = User(email='look@example.com')
    user.set_password('testing-only')
    db.session.add(user)
    db.session.commit()
    consent(c)
    c.get('/products/1')
    login = dict(email=user.email,password='testing-only')
    assert post(c,'/login',login).status_code==302
    assert StyleHistory.query.count()==0
    consent(c)
    c.get('/products/2')
    assert StyleHistory.query.one().owner == f'user:{user.id}'
    post(c,'/logout')
    assert 'مدل سوم' in first_top(c)
    post(c,'/login',login)
    assert 'هودی آسمان' in first_top(c)


def test_personalized_rank_and_real_sets(app,wardrobe):
    c = wardrobe
    with app.test_request_context():
        app.preprocess_request()
        looks = outfits(inventory())
        assert len(looks)==4 and looks[0]['pieces'][0].id==4
    consent(c)
    c.get('/products/1')
    html = c.get('/products').get_data(as_text=True)
    assert "class=\"look\"" not in html and "افزودن همه به سبد" not in html
    html = c.get("/style").get_data(as_text=True)
    assert 'حالت نمایشی' in html and 'افزودن همه به سبد' in html
    assert html.split('class="look-items">')[1].split('</a>')[0].find('هودی آسمان')>=0
    response = post(c,'/style',{'question':'یک ست پیشنهاد بده'}).json
    assert response['looks'].count('class="look"')==4
    for name in ['پنهان','غیرفعال','پایان']:
        assert name not in response['looks']
    assert response['mode']=='قانون‌محور'
    assert 'هودی آسمان' in response['looks']


@pytest.mark.parametrize('ids', [[1,9],[1,10],[1,11],[1,99],[1,1],[1]])
def test_bundle_rejects_all_if_any_invalid(wardrobe,ids):
    assert post(wardrobe,'/cart/outfit',{'item':ids}).status_code in (400,409)
    assert not CartItem.query.count()


def test_atomic_stock_and_existing_quantities(wardrobe):
    c = wardrobe
    consent(c)
    data = {'item':[1,5,7,8]}
    assert post(c,'/cart/outfit',data).status_code==302
    assert CartItem.query.count()==4
    assert StyleHistory.query.one().events==[['cart',p] for p in data['item']]
    db.session.get(Product,7).stock=1
    db.session.commit()
    assert post(c,'/cart/outfit',data).status_code==409
    assert [i.quantity for i in CartItem.query.all()]==[1]*4


def test_chart_and_unavailable_size(wardrobe):
    c = wardrobe
    p = db.session.get(Product,1)
    p.stock = 0
    p.specifications = {'fit':'ریلکس'}
    db.session.commit()
    answer = post(c,'/style',dict(height=170,weight=65,fit=0,focus=1)).json
    assert 'سایز تقریبی M' in answer['answer'] and 'جدول' in answer['answer']
    assert 'ریلکس' in answer['answer'] and 'موجود نیست' in answer['answer']
    assert answer['items'][0]['url']=='/products/2'


def test_color_price_and_safe_order_help(wardrobe):
    c = wardrobe
    response = post(c,'/style',dict(question='ست رنگ',focus=1)).json
    assert {i['match'] for i in response['items']} == {'همرنگ','مکمل','خنثی'}
    assert all(i['photo'].startswith('/') for i in response['items'])
    assert '300,000' in post(c,'/style',dict(question='قیمت هودی')).json['answer']
    assert post(c,'/style',dict(question='پیگیری سفارش')).json['tracking']
    assert not post(c,'/style',dict(question='فاصله ماه تا زمین')).json['items']


def test_checkout_hearts_and_paid_items_survive_relogin(app, wardrobe):
    from app.services.interests import preferences
    c = wardrobe
    post(c, '/products/1/save')
    assert not StyleHistory.query.count()
    assert checkout(c, prepare(c, db.session.get(Product, 8))).status_code == 302
    post(c, '/logout')
    returning = app.test_client()
    login = dict(email='checkout@example.org', password='checkout-test')
    assert post(returning, '/login', login).status_code == 302
    with returning.session_transaction() as state:
        assert state['saved'] == [1]
    with returning:
        assert 'هودی آسمان' in first_top(returning, '/products/5?choose=1')
        assert preferences() == [['favorite', 1], ['purchase', 8]]
    assert 'مدل سوم' in first_top(c, '/products/5?choose=1')
    consent(returning, 'clear')
    assert checkout(returning, prepare(returning, db.session.get(Product, 8))).status_code == 302
    with returning:
        returning.get('/style')
        assert not preferences()
    consent(returning, 'accept')
    with returning:
        returning.get('/style')
        assert preferences() == [['favorite', 1], ['purchase', 8], ['purchase', 8]]
