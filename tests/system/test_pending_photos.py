import pytest
from PIL import Image
from playwright.sync_api import expect

from app.extensions import db
from app.models import Product, User
from tests.system.test_gallery import sample

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_remove_pending_uploads(live_shop, chromium_page, tmp_path, width):
    app, url = live_shop
    media = tmp_path / 'media'
    app.config['MEDIA_ROOT'] = media
    with app.app_context():
        user = User(email='photos@example.org', is_admin=True)
        user.set_password('testing-only')
        db.session.add(user)
        db.session.commit()

    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/login')
    page.fill('#email', 'photos@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/products/new')
    page.fill('#name', 'کت آسمان')
    page.fill('#stock', '4')
    page.fill('#price_toman', '950000')
    page.fill('#color', 'آبی')
    # Identical filenames must not cause the wrong image to disappear.
    page.set_input_files('#photos', [sample(c) for c in ['red','green','blue','yellow','black']])
    tiles = page.locator('#pending .photo-tile')
    expect(tiles.locator('.remove-photo')).to_have_count(5)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#pending').screenshot(path=f'docs/test-reports/photo-remove-{width}.png')
    tiles.last.locator('[data-move=cover]').click()
    tiles.nth(2).locator('.remove-photo').click()
    expect(tiles).to_have_count(4)
    assert page.locator('#photos').evaluate('el=>el.files.length') == 4
    tiles.first.locator('.remove-photo').click()
    expect(page.locator('#sample-image')).to_have_js_property('src', tiles.first.locator('img').evaluate('img => img.src'))
    tiles.nth(1).locator('[data-move=cover]').click()
    expect(tiles.locator('.photo-index')).to_have_text(['۱','۲','۳'])
    page.click('#add-color')
    page.fill('#v1_color', 'سبز')
    page.fill('#v1_stock', '2')
    page.set_input_files('#v1_photos', sample('green'))
    page.click('.variant:last-child .remove-photo')
    assert page.locator('#v1_photos').evaluate('el=>el.files.length') == 0
    assert '/outline.svg' in page.locator('#sample-image').get_attribute('src')
    expect(tiles).to_have_count(3)
    expect(page.locator('#name')).to_have_value('کت آسمان')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        blue, green = Product.query.filter_by(name='کت آسمان').order_by(Product.id).all()
        assert not green.photo_order and len(blue.photo_order) == 3
        assert len(list(media.glob('*.webp'))) == 3
        for key, expected in zip(blue.photo_order, [(0,0,255),(255,0,0),(255,255,0)]):
            with Image.open(media / f'{key}.webp') as photo:
                assert photo.getpixel((5,5)) == pytest.approx(expected, abs=5)
        edit = url + f'/admin/products/{blue.id}/edit'
    page.goto(edit)
    expect(tiles.locator('.remove-photo')).to_have_count(0)
    page.set_input_files('#photos', sample('orange'))
    tiles.last.locator('[data-move=cover]').click()
    tiles.first.locator('.remove-photo').click()
    expect(tiles).to_have_count(3)
    expect(page.locator('#sample-image')).to_have_js_property('src', tiles.first.locator('img').evaluate('img => img.src'))
