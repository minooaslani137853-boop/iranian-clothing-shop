import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.acceptance


@pytest.fixture
def mobile(chromium_page, live_shop):
    chromium_page.set_viewport_size(dict(width=360, height=780))
    return chromium_page, live_shop[1]


def test_live_discovery(mobile):
    page, url = mobile
    page.goto(url + '/products')
    page.fill('#q', 'مانتو')
    expect(page.locator('.product-card')).to_have_count(1)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.click('.product-info a')
    page.click('input[type=submit]')
    page.click('a[href="/products?saved=1"]')
    expect(page.locator('.product-card')).to_contain_text('مانتو ایرانی')


def test_guest_history(mobile):
    page, url = mobile
    page.goto(url + '/info/contact')
    page.click('#widget summary')
    page.fill('#send [name=body]', 'سلام')
    page.click('#send button')
    expect(page.locator('#messages')).to_contain_text('سلام')
    page.reload()
    page.locator('#widget').evaluate('(e) => e.open = true')
    expect(page.locator('#messages')).to_contain_text('سلام')


def test_local_size(mobile):
    page, url = mobile
    page.goto(url + '/style')
    expect(page.locator('main')).to_contain_text('قانون‌محور')
    page.fill('[name=question]', 'سایز مانتو آبی')
    page.click('#profile-open')
    page.fill('[name=height]', '170')
    page.fill('[name=weight]', '65')
    page.click('#measure button')
    page.click('#style-form button')
    expect(page.locator('#answers')).to_contain_text('تقریبی M')
    expect(page.locator('#answers .selection-title a')).to_have_attribute('href', '/products')
    expect(page.locator('#answers .suggestion a')).to_have_attribute('href', '/products/1')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_guest_buy(mobile):
    page, url = mobile
    page.goto(url + '/products/1')
    page.click('main form button')
    page.click('[href="/checkout"]')
    page.fill('#email', 'buyer@example.org')
    page.fill('#password', 'checkout-test')
    page.fill('#recipient_name', 'مهمان')
    page.fill('#address', 'نشانی نمونه')
    page.fill('#phone', '09123456789')
    page.click('main button')
    expect(page.locator('main')).to_contain_text('پرداخت آزمایشی موفق')
    page.goto(url + '/orders')
    expect(page.locator('main')).to_contain_text('350,000')
