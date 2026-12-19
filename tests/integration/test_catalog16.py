from pathlib import Path
from app.extensions import db
from app.models import Product, Category, User
from app.services.catalog import FAMILIES, FREE
from app.services.seed import seed


def test_upgrade_seed_repeat_and_assets(app):
    old = Product(name='کت مشتری', category='کت', stock=7, price_toman=820000)
    db.session.add(old)
    db.session.commit()
    runner = app.test_cli_runner()
    for command in ('upgrade-db', 'seed-catalog', 'upgrade-db', 'seed-catalog'):
        result = runner.invoke(args=[command])
        assert result.exit_code == 0, result.exception
    assert (old.name, old.stock, old.price_toman) == ('کت مشتری', 7, 820000)
    assert Product.query.filter_by(category='کت').count() == 21
    assets = set()
    for family, *_ in FAMILIES:
        products = Product.query.filter_by(category=family).all()
        assert len(products) == len({p.name for p in products}) == 20
        assert len({p.price_toman for p in products}) > 10
        for p in products:
            assert p.description and p.color and p.size and 0 < p.stock < 50
            if family in ('جوراب', 'کلاه'):
                assert p.size == FREE
            path = Path(app.static_folder) / p.image_path
            assert path.read_bytes()[8:12] == b'WEBP'
            assets.add(path)
    assert len(assets) == 240


def test_category_lifecycle(app):
    client = app.test_client()
    url = '/admin/categories'
    assert client.get(url).status_code == 302
    user = User(email='manager@example.org', password_hash='unused', is_admin=True)
    db.session.add(user)
    db.session.commit()
    with client.session_transaction() as session:
        session['user_id'] = user.id
        token = session['csrf_token']

    def post(action, **values):
        return client.post(url, data=dict(csrf_token=token, action=action, **values))

    assert post('create', name='پوشاک').status_code == 302
    parent = Category.query.one()
    post('create', name='زیرمجموعه', parent=parent.id)
    child = Category.query.filter_by(parent_id=parent.id).one()
    post('up', id=child.id)
    assert child.position < parent.position
    p = Product(name='مدل باران', category=child.name, stock=2, price_toman=300000)
    db.session.add(p)
    db.session.commit()
    post('edit', id=child.id, name='کیف', parent=parent.id, color='#ffeedd', icon='کیف')
    db.session.refresh(p)
    assert p.category == child.icon == 'کیف'
    assert p.name in client.get('/products', query_string=dict(category=parent.name)).get_data(as_text=True)
    assert '1 محصول' in client.get(url).get_data(as_text=True)
    post('toggle', id=parent.id)
    assert client.get(f'/products/{p.id}').status_code == 404
    post('delete', id=child.id)
    assert Category.query.count() == 2
    post('create', name='خالی')
    post('delete', id=Category.query.filter_by(name='خالی').one().id)
    assert Category.query.count() == 2


def test_accessory_pairing(app):
    seed()
    client = app.test_client()
    client.get('/style')
    with client.session_transaction() as session:
        token = session['csrf_token']
    data = dict(csrf_token=token, question='ست با کلاه و کمربند', height=170, weight=65)
    items = client.post('/style', data=data).json['items']
    assert 'کلاه' in items[0]['name'] and 'کمربند' in items[1]['name']


def test_admin_autofill(live_shop, chromium_page):
    app, url = live_shop
    with app.app_context():
        user = User(email='editor@example.org', is_admin=True)
        user.set_password('testing-only')
        db.session.add(user)
        seed()
    page = chromium_page
    page.goto(url+'/login')
    page.fill('#email', 'editor@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url+'/admin/products/new')
    page.fill('#name', 'کلاه بافت')
    assert page.input_value('#category') == 'کلاه'
    assert page.input_value('#size') == FREE
    page.fill('#name', 'کمربند چرمی')
    assert page.input_value('#size') == '95'


def test_mobile_seed_catalog(live_shop, chromium_page):
    from time import time
    app, url = live_shop
    with app.app_context():
        seed()
        app.config.update(DISCOUNT_CODE='ROSE', PUBLIC_OFFER_UNTIL=int(time()) + 3600)
    page = chromium_page
    page.set_viewport_size(dict(width=360, height=780))
    page.goto(url + '/products')
    assert page.locator('.product-card').count() >= 240
    assert page.locator('.deal strong').inner_text().count(':') == 2
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('nav.departments a').count() == 4
    assert page.locator('nav.departments .chip').count() == 0
    page.click('#hamburger')
    page.locator('#menu summary').filter(has_text='اکسسوری').click()
    page.locator('#menu a').filter(has_text='جوراب').click()
    assert page.locator('.product-card').count() == 20
    assert page.locator('.product-visual img').first.evaluate('async img => { await img.decode(); return img.naturalWidth }') > 150
