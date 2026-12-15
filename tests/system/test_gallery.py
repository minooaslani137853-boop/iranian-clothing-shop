from io import BytesIO

import pytest
from PIL import Image
from playwright.sync_api import expect

from app.extensions import db
from app.models import User

pytestmark = pytest.mark.system


def sample(color):
    data = BytesIO()
    Image.new('RGB', (120, 160), color).save(data, 'PNG')
    return dict(name='same.png', mimeType='image/png', buffer=data.getvalue())


@pytest.mark.parametrize('width', [390, 1440])
def test_upload_append_browse_delete(chromium_page, live_shop, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        user = User(email='gallery@example.org', is_admin=True)
        user.set_password('testing-only')
        db.session.add(user)
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/login')
    page.fill('#email', 'gallery@example.org')
    page.fill('#password', 'testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    edit = url + '/admin/products/1/edit'
    page.goto(edit)
    page.set_input_files('#photos', [sample('navy'), sample('olive'), sample('tan')])
    expect(page.locator('#pending img')).to_have_count(3)
    assert page.locator('#pending img').first.evaluate('async i=>{await i.decode();return i.naturalWidth}') == 120
    page.click('.form-grid button')
    page.wait_for_url('**/admin/products')
    page.goto(edit)
    expect(page.locator('.photo-list form')).to_have_count(3)
    page.set_input_files('#photos', sample('maroon'))
    page.click('.form-grid button')
    page.wait_for_url('**/admin/products')
    page.goto(url + '/products/1')
    thumbs = page.locator('.thumbnail')
    expect(thumbs).to_have_count(4)
    urls = thumbs.locator('img').evaluate_all('imgs=>imgs.map(i=>i.src)')
    assert len(set(urls)) == 4
    thumbs.nth(2).click()
    assert page.locator('.detail-visual img').evaluate('async i=>{await i.decode();return i.src}') == urls[2]
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('.thumbnails').scroll_into_view_if_needed()
    page.screenshot(path=f'docs/test-reports/gallery-{width}.png', animations='disabled')
    page.goto(url + '/products?q=مانتو+ایرانی')
    card = page.locator('#results .product-card').first
    card.locator('.product-visual img').hover()
    expect(card.locator('.product-visual img')).to_have_js_property('src', urls[1])
    card.locator('.quick').click()
    expect(page.locator('#preview .thumbnail')).to_have_count(4)
    page.locator('#preview .thumbnail').last.click()
    expect(page.locator('#preview .detail-visual img')).to_have_js_property('src', urls[3])
    page.goto(edit)
    page.once('dialog', lambda d: d.accept())
    page.locator('.photo-list form button').nth(1).click()
    expect(page.locator('.photo-list form')).to_have_count(3)
    page.goto(url + '/products/1')
    assert thumbs.locator('img').evaluate_all('imgs=>imgs.map(i=>i.src)') == [urls[0], *urls[2:]]
