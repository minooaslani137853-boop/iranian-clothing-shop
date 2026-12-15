import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Category, Product, User
from tests.system.test_gallery import sample

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_create_color_family(chromium_page, live_shop, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        admin = User(email='studio@example.org', is_admin=True)
        admin.set_password('testing-only')
        db.session.add_all([admin, Category(name='بارانی', sizes='M,L,XL')])
        db.session.commit()
    page = chromium_page
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_viewport_size(dict(width=width, height=960))
    page.goto(url + '/login')
    page.fill('#email', 'studio@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/products/new')
    page.fill('#name', 'مدل بهار')
    page.select_option('#gender', label='زنانه')
    page.select_option('#category', label='بارانی')
    expect(page.locator('#size')).to_have_value('M')
    page.fill('#color', 'آبی')
    page.fill('#stock', '4')
    page.fill('#price_toman', '870000')
    page.set_input_files('#photos', [sample('navy'), sample('blue')])
    page.click('#add-color')
    page.fill('#v1_color', 'زیتونی')
    page.fill('#v1_stock', '2')
    page.fill('#v1_price_toman', '960000')
    page.set_input_files('#v1_photos', [sample('olive'), sample('green')])
    expect(page.locator('#sample-color')).to_contain_text('زیتونی')
    expect(page.locator('#sample-title')).to_have_text('مدل بهار')
    expect(page.locator('#sample-meta')).to_contain_text('زنانه')
    assert page.locator('#sample-image').evaluate('async i=>{await i.decode();return i.src}') == page.locator('#variants .pending img').nth(2).get_attribute('src')
    page.click('#add-color')
    page.click('#variants .variant:last-child .discard')
    expect(page.locator('.variant')).to_have_count(2)
    page.locator('#sample-tabs button').last.click()
    page.evaluate('window.scrollTo(0,0)')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=f'docs/test-reports/studio-{width}.png', animations='disabled', full_page=True)
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    page.select_option('main select[name=gender]',label='زنانه')
    page.click('main form.actions button')
    expect(page.locator('tbody tr')).to_have_count(2)
    with app.app_context():
        items = Product.query.filter_by(gender='زنانه').order_by(Product.id).all()
        assert [(p.color, p.price_toman, p.stock) for p in items] == [('آبی',870000,4), ('زیتونی',960000,2)]
        first, second = [p.id for p in items]
    page.goto(url + f'/products/{first}')
    expect(page.locator('.thumbnail')).to_have_count(2)
    page.click('.product-detail [data-tone="زیتونی"]')
    page.wait_for_url(f'**/products/{second}')
    expect(page.locator('.thumbnail')).to_have_count(2)
    expect(page.locator('.large-price')).to_contain_text('960,000')
    assert not errors
