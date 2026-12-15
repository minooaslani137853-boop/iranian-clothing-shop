import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Product, User
from tests.system.test_gallery import sample

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_order_new_and_saved_photos(chromium_page, live_shop, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        user = User(email='order@example.org', is_admin=True)
        user.set_password('testing-only')
        db.session.add(user)
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url + '/login')
    page.fill('#email', 'order@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/products/new')
    page.fill('#name', 'کت پاییزی')
    page.fill('#stock', '4')
    page.fill('#price_toman', '950000')
    page.fill('#color', 'آبی')
    page.set_input_files('#photos', [sample('navy'), sample('lightskyblue'), sample('steelblue')])
    tiles = page.locator('#pending .photo-tile')
    src = tiles.nth(2).locator('img').get_attribute('src')
    tiles.nth(2).locator('[data-move=cover]').click()
    expect(page.locator('#sample-image')).to_have_attribute('src', src)
    tiles.nth(1).locator('[data-move=later]').click()
    page.click('#add-color')
    page.fill('#v1_color', 'سبز')
    page.fill('#v1_stock', '2')
    page.set_input_files('#v1_photos', [sample('olive'), sample('darkgreen')])
    page.locator('.variant').last.locator('[data-move=earlier]').last.click()
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        blue, green = Product.query.filter_by(name='کت پاییزی').order_by(Product.id).all()
        assert [key[-4:] for key in blue.photo_order] == ['0002','0001','0000']
        assert [key[-4:] for key in green.photo_order] == ['0001','0000']
        pid = blue.id
    edit = url + f'/admin/products/{pid}/edit'
    page.goto(edit)
    original = tiles.locator('img').evaluate_all('imgs=>imgs.map(i=>i.src)')
    page.set_input_files('#photos', sample('royalblue'))
    tiles.last.locator('[data-move=cover]').click()
    tiles.nth(2).locator('[data-move=earlier]').click()
    expect(tiles.first.locator('[data-move=cover]')).to_be_disabled()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#pending').evaluate("el=>el.scrollIntoView({block:'center'})")
    page.screenshot(path=f'docs/test-reports/priority-{width}.png', animations='disabled')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    page.goto(edit)
    ordered = tiles.locator('img').evaluate_all('imgs=>imgs.map(i=>i.src)')
    assert ordered[1:] == [original[1], original[0], original[2]]
    assert ordered[0] not in original
    page.goto(url + '/products?q=پاییزی')
    card = page.locator('#results .product-card').first
    image = card.locator('.product-visual img')
    expect(image).to_have_js_property('src', ordered[0])
    image.hover()
    expect(image).to_have_js_property('src', ordered[1])
    card.locator('.quick').click()
    expect(page.locator('#preview .detail-visual img')).to_have_js_property('src', ordered[0])
    page.goto(url + f'/products/{pid}')
    assert page.locator('.thumbnail img').evaluate_all('imgs=>imgs.map(i=>i.src)') == ordered
    page.goto(edit)
    page.once('dialog', lambda d: d.accept())
    page.locator('.photo-list form button').first.click()
    expect(tiles).to_have_count(3)
    expect(page.locator('#sample-image')).to_have_js_property('src', ordered[1])
    assert not errors
