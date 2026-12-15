from io import BytesIO

import pytest
from PIL import Image
from playwright.sync_api import expect

from app.extensions import db
from app.models import Product, User
from app.services.seed import seed

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [1440, 360])
def test_showcase(chromium_page, live_shop, width):
    app, url = live_shop
    with app.app_context():
        seed()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=960))
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url + '/products')
    page.click('#pause')
    expect(page.locator('.tile')).to_have_count(4)
    expect(page.locator('.poster')).to_have_count(3)
    assert not page.locator('img[src*="/images/catalog/"], img[src*="cover.webp"]').count()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate('document.fonts.ready')
    page.screenshot(path=f'docs/test-reports/stage19-{width}.png', animations='disabled')
    page.click('[aria-label="اسلاید 2"]')
    expect(page.locator('.slide.active')).to_contain_text('جزئیات')
    page.click('#theme')
    page.reload()
    expect(page.locator('html')).to_have_class('dark')
    if width == 360:
        page.click('#hamburger')
    page.locator('#menu summary').first.click()
    page.click('#menu a:has-text("مانتو")')
    expect(page.locator('h1')).to_have_text('مانتو')
    if width == 360:
        page.click('.drawer summary')
    expect(page.locator('#size')).to_be_visible()
    page.locator('.wish button').first.click()
    page.click('a[href="/products?saved=1"]')
    expect(page.locator('.product-card')).to_have_count(1)
    assert not errors


def test_media_and_stock(chromium_page, live_shop, tmp_path):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        admin = User(email='art@example.org', is_admin=True)
        admin.set_password('testing-only')
        db.session.add_all([admin, Product(name='مانتو ایرانی', category='مانتو',
                            color='مشکی', size='L', stock=0, price_toman=350000)])
        db.session.commit()
    page = chromium_page
    page.goto(url + '/admin/showcase')
    expect(page).to_have_url(url + '/login')
    page.fill('#email', 'art@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/showcase')
    # A small solid-color PNG fixture exercises decoding without a catalog photo.
    payload = BytesIO()
    Image.new('RGB', (32, 32), 'white').save(payload, 'PNG')
    for slot in ['hero-1', 'banner-1', 'product-1']:
        page.select_option('[name=slot]', slot)
        page.set_input_files('[name=photo]', dict(name='sample.png', mimeType='image/png', buffer=payload.getvalue()))
        page.click('main button:not([name])')
        expect(page.locator(f'main img[src*="{slot}.webp"]')).to_be_visible()
    page.goto(url + '/products')
    assert page.locator('.slide img').first.evaluate('async i => {await i.decode();return i.naturalWidth}') == 32
    card = page.locator('#results .product-card').first
    expect(card.locator('s')).to_have_text('L')
    card.locator('[data-tone="مشکی"]').hover()
    expect(card.locator('img')).to_have_attribute('src', '/outline.svg?category=%D9%85%D8%A7%D9%86%D8%AA%D9%88')


@pytest.mark.parametrize('width', [1360, 390])
def test_shopping_layout(chromium_page, live_shop, width):
    _, url = live_shop
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=850))
    page.goto(url + '/products/1')
    page.fill('#quantity', '2')
    page.click('main form button')
    expect(page.locator('.bag')).to_contain_text('700,000')
    expect(page.locator('.bag')).to_contain_text('(2)')
    page.click('#theme')
    for path in ('/cart', '/checkout', '/login', '/products/1', '/products?category=مانتو'):
        page.goto(url + path)
        expect(page.locator('#theme')).to_have_attribute('aria-checked', 'true')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), path
    page.screenshot(path=f'docs/test-reports/stage19-dark-{width}.png', animations='disabled')
