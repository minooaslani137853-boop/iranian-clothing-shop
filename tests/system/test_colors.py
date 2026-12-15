from io import BytesIO

import pytest
from PIL import Image
from playwright.sync_api import expect

from app.extensions import db
from app.models import Product
from app.services.editorial import save_image

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_color_posts_and_purchase(live_shop, chromium_page, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    with app.app_context():
        for color, size, price in [('آبی','L',350000), ('سبز','M',450000), ('سبز','L',450000)]:
            db.session.add(Product(name='مانتو ایرانی', category='مانتو', color=color,
                                   size=size, price_toman=price, stock=3))
        db.session.commit()
        for pid, fill in [(1, 'navy'), (5, 'olive')]:
            data = BytesIO()
            Image.new('RGB', (40, 60), fill).save(data, 'PNG')
            data.seek(0)
            save_image(f'product-{pid}', data)
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/products')
    for section in ['#results', '.showcase']:
        cards = page.locator(section+' .product-card').filter(has_text='مانتو ایرانی')
        expect(cards).to_have_count(2)
        expect(cards.locator('.tone-name')).to_have_text(['آبی','سبز'] if section == '#results' else ['سبز','آبی'])
    card = page.locator('#results .product-card').first
    card.locator('[data-tone="سبز"]').click()
    expect(card).to_have_attribute('data-product', '5')
    page.mouse.move(0, 0)
    expect(card.locator('.tone-name')).to_have_text('سبز')
    expect(card.locator('.price')).to_contain_text('450,000')
    assert '/media/product-5.webp' in card.locator('img').get_attribute('src')
    card.hover()
    card.locator('.quick').click()
    page.click('#preview [data-tone="آبی"]')
    expect(page.locator('#preview [name=product_id]')).to_have_value('1')
    page.keyboard.press('Escape')
    page.goto(url + '/products/4')
    page.click('.product-detail [data-tone="سبز"]')
    expect(page.locator('.buy [name=product_id]')).to_have_value('6')
    assert '/media/product-5.webp' in page.locator('.detail-visual img').get_attribute('src')
    expect(page.locator('.product-detail [aria-current=true]')).to_have_attribute('data-tone','سبز')
    page.click('.buy button')
    expect(page.locator('.bag')).to_contain_text('450,000')


@pytest.mark.parametrize('width', [390, 1440])
def test_swatch_grid(live_shop, chromium_page, width):
    app, url = live_shop
    with app.app_context():
        for color in ['مشکی','زیتونی','دودی','نسکافه‌ای','کرم','آسمانی','سبز','طوسی','سرمه‌ای']:
            db.session.add(Product(name='مانتو ایرانی', category='مانتو', color=color,
                                   size='M', price_toman=350000, stock=3))
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=900))
    page.goto(url + '/products/1')
    page.click('.product-detail [data-tone="زیتونی"]')
    panel = page.locator('.product-detail .swatches')
    expect(panel.locator('.tone-name')).to_have_text('زیتونی')
    expect(panel.locator('a')).to_have_count(10)
    assert panel.locator('a').evaluate_all('links => new Set(links.map(a => a.offsetTop)).size') == 2
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    panel.evaluate("node => node.scrollIntoView({block: 'center'})")
    page.mouse.move(0, 0)
    panel.screenshot(path=f'docs/test-reports/colors-{width}.png', animations='disabled')
