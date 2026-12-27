import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_checkout_creates_account(chromium_page, live_shop, width):
    app, url = live_shop
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.goto(url + '/products/1')
    page.click('main form button')
    page.click('[href="/checkout"]')
    expect(page.locator('#email')).to_be_visible()
    expect(page.locator('.style-privacy, main input[type=checkbox]')).to_have_count(0)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate('document.fonts.ready')
    page.locator('.purchase-layout').screenshot(path=f'docs/test-reports/checkout-account-{width}.png')
    page.fill('#email', 'buyer@example.org')
    page.fill('#password', 'checkout-test')
    page.fill('#recipient_name', 'خریدار آزمایشی')
    page.fill('#phone', '۰۹۱۲۳۴۵۶۷۸۹')
    page.fill('#address', 'نشانی آزمایشی')
    page.click('main form button')
    expect(page.locator('main')).to_contain_text('سفارش ثبت شد')
    order = page.url
    page.goto(url + '/info/privacy')
    page.click('.style-privacy [value=clear]')
    expect(page.locator('.style-privacy [value=accept]')).to_be_visible()
    page.goto(order)
    expect(page.locator('main')).to_contain_text('سفارش ثبت شد')
    page.goto(url + '/products/1')
    page.click('main form button')
    page.click('[href="/checkout"]')
    expect(page.locator('main #email, main #password')).to_have_count(0)
