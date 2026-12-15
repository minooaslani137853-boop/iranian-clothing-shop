import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Product, User

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_stock_switch(live_shop, chromium_page, width):
    app, url = live_shop
    with app.app_context():
        for color, size, count in [('آبی','L',0), ('آبی','S',2), ('سبز','M',12), ('سبز','S',0)]:
            db.session.add(Product(name='مانتو ایرانی', category='مانتو', color=color,
                                   size=size, price_toman=350000, stock=count))
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/products')
    card = page.locator('#results .product-card').first
    expect(card.locator('[data-size=L]')).to_contain_text('ناموجود')
    expect(card.locator('[data-size=M]')).to_contain_text('تنها ۳ عدد')
    card.hover()
    card.locator('.quick').click()
    expect(page.locator('#preview .buy button')).to_be_disabled()
    page.click('#preview [data-size=S]')
    expect(page.locator('#preview .stock-state')).to_have_text('موجود: ۲ عدد')
    page.keyboard.press('Escape')
    card.locator('h3 a').click()
    page.wait_for_url('**/products/1?choose=1')
    page.evaluate('window.sameDocument = true')
    buy = page.locator('.buy button')
    state = page.locator('.stock-state')
    expect(buy).to_be_disabled()
    expect(state).to_have_text('لطفاً سایز را انتخاب کنید')
    expect(page.locator('.variants [data-size=L]')).to_be_disabled()
    page.click('.variants [data-size=S]')
    expect(state).to_have_text('موجود: ۲ عدد')
    expect(page.locator('.variants [aria-current]')).to_have_attribute('data-size', 'S')
    page.click('[data-step="1"]')
    page.click('[data-step="1"]')
    expect(page.locator('#quantity')).to_have_value('2')
    page.fill('#quantity', '3')
    assert page.locator('#quantity').evaluate('input => input.validity.rangeOverflow')
    page.click('.product-detail [data-tone="سبز"]')
    expect(state).to_have_text('لطفاً سایز را انتخاب کنید')
    expect(buy).to_be_disabled()
    expect(page.locator('.variants [data-size=S]')).to_be_disabled()
    page.click('.variants [data-size=M]')
    expect(state).to_have_text('موجود: ۱۲ عدد')
    expect(page.locator('#quantity')).to_have_attribute('max', '12')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth && window.sameDocument')
    page.locator('.variants').evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    page.screenshot(path=f'docs/test-reports/stage20-stock-{width}.png', animations='disabled')
    page.click('.product-detail [data-tone="آبی"]')
    expect(state).to_have_text('موجود: ۳ عدد')
    expect(page.locator('#quantity')).to_have_attribute('max', '3')
    buy.click()
    expect(page.locator('main')).to_contain_text('آبی · M')


@pytest.mark.parametrize('width', [390, 1440])
def test_inventory_editor(live_shop, chromium_page, width):
    app, url = live_shop
    with app.app_context():
        admin = User(email='sizes@example.org', is_admin=True)
        admin.set_password('testing-only')
        db.session.add(admin)
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/login')
    page.fill('#email', 'sizes@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/products/new')
    page.fill('#name', 'مدل نسیم')
    page.select_option('#category', label='اکسسوری')
    page.click('.standard-sizes')
    expect(page.locator('.inventory select')).to_have_value('فری‌سایز')
    page.select_option('#category', label='مانتو')
    page.fill('#price_toman', '650000')
    page.fill('#color', 'سبز')
    page.click('.standard-sizes')
    page.click('.standard-sizes')
    expect(page.locator('.inventory select')).to_have_count(5)
    page.fill('#stock', '4')
    page.locator('[name=extra_stock]').first.fill('2')
    page.click('#add-color')
    page.fill('#v1_color', 'آبی')
    page.fill('#v1_stock', '7')
    page.locator('.add-size').last.click()
    page.select_option('[name=v1_extra_size]', 'XL')
    page.fill('[name=v1_extra_stock]', '13')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('.variant').first.screenshot(path=f'docs/test-reports/stage20-admin-{width}.png')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        products = Product.query.filter_by(name='مدل نسیم').order_by(Product.id).all()
        counts = {(p.color,p.size): p.stock for p in products}
        assert len(products) == 7
        assert counts == {('سبز','M'):4, ('سبز','S'):2, ('سبز','L'):0, ('سبز','XL'):0,
                          ('سبز','XXL'):0, ('آبی','M'):7, ('آبی','XL'):13}
        pid, other = products[0].id, products[-1].id
    page.goto(url + f'/admin/products/{pid}/edit')
    page.fill(f'[name=inventory_{other}]', '1')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        assert db.session.get(Product, other).stock == 1
