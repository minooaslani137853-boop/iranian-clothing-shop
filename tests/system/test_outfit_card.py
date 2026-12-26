from shutil import copyfile

import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import CartItem, Product

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_outfit_card_and_cart(live_shop, chromium_page, tmp_path, width):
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
    expect(card.locator('.look-items a').nth(1)).to_contain_text('شلوار واید · سرمه‌ای')
    expect(card).not_to_contain_text('کلاه')
    expect(card.locator('img')).to_have_count(3)
    expect(card.locator('p, details, summary, a[href*="polyvore"]')).to_have_count(0)
    expect(card).not_to_contain_text('این ست چطور انتخاب شده؟')
    expect(card).not_to_contain_text('Polyvore')
    expect(card).not_to_contain_text('۱,۰۴۲')
    page.mouse.move(0, 0)
    page.evaluate('document.fonts.ready')
    card.evaluate('e=>e.scrollIntoView({block:"center", behavior:"instant"})')
    card.locator('img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    assert card.evaluate('e=>e.scrollWidth<=e.clientWidth && e.getBoundingClientRect().right<=innerWidth')
    card.screenshot(path=f'docs/test-reports/coordinated-{width}.png', animations='disabled')
    card.locator('input[type=submit]').click()
    page.wait_for_url(url + '/cart', timeout=5000)
    with app.app_context():
        assert {i.product_id for i in CartItem.query.all()} == {4, 5, 6}
