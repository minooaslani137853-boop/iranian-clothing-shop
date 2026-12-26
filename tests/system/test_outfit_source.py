from shutil import copyfile

import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import CartItem, Product

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_visible_outfit_source_and_cart(live_shop, chromium_page, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    with app.app_context():
        for pid, (name, color, size, price, image) in enumerate([
            ('تیشرت', 'قهوه‌ای', 'S', 450000, '10-15'),
            ('شلوار واید', 'سرمه‌ای', '36', 1700000, '9-1'),
            ('کیف', 'کرم', 'بزرگ', 1350000, '4-3'),
            ('کلاه', 'صورتی', 'فری‌سایز', 350000, None),
        ], start=4):
            db.session.add(Product(id=pid, name=name, category=name, gender='زنانه',
                                   price_toman=price, stock=2, color=color, size=size))
            if image:
                copyfile(f'app/static/images/catalog/{image}.webp', tmp_path / f'product-{pid}.webp')
        db.session.commit()

    page = chromium_page
    page.set_viewport_size(dict(width=width, height=1000))
    page.goto(url + '/products/4?choose=1')
    card = page.locator('.recommendations .look').first
    expect(card).to_contain_text('شلوار واید سرمه‌ای')
    expect(card).not_to_contain_text('کلاه')
    expect(card.locator('img')).to_have_count(3)
    card.locator('summary').click()
    source = card.locator('.look-source p')
    expect(source).to_be_visible()
    expect(source).to_contain_text('۱,۰۴۲')
    assert source.locator('a').get_attribute('href').startswith('https://github.com/xthan/polyvore-dataset/')
    page.evaluate('document.fonts.ready')
    card.evaluate('e=>e.scrollIntoView({block:"center", behavior:"instant"})')
    card.locator('img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    assert card.evaluate('e=>e.scrollWidth<=e.clientWidth && e.getBoundingClientRect().right<=innerWidth')
    card.screenshot(path=f'docs/test-reports/coordinated-{width}.png', animations='disabled')
    card.locator('input[type=submit]').click()
    page.wait_for_url(url + '/cart', timeout=5000)
    with app.app_context():
        assert {i.product_id for i in CartItem.query.all()} == {4, 5, 6}
