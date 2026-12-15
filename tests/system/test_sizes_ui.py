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
