import pytest
from playwright.sync_api import expect
from app.models import CustomerOrder, Product, User
from app.extensions import db

pytestmark = pytest.mark.system


def test_discounted_purchase(chromium_page, live_shop):
    app, url = live_shop
    app.config['DISCOUNT_CODE'] = 'WELCOME'
    page = chromium_page
    page.goto(url + '/products/1')
    page.locator('#quantity').fill('2')
    page.locator('main form button').click()
    page.locator('[name=code]').fill('WELCOME')
    page.locator('[action="/discount"] button').click()
    page.locator('[href="/checkout"]').click()
    expect(page.locator('main')).to_contain_text('630,000')
    page.fill('#email', 'buyer@example.org')
    page.fill('#password', 'checkout-test')
    page.fill('#recipient_name', 'خریدار')
    page.fill('#address', 'نشانی تست')
    page.fill('#phone', '09123456789')
    page.click('main button')
    expect(page.locator('main')).to_contain_text('سفارش ثبت شد')
    with app.app_context():
        assert CustomerOrder.query.one().total_toman == 630000
        assert db.session.get(Product, 1).stock == 1


def test_two_contexts(chromium_page, live_shop):
    app, url = live_shop
    guest = chromium_page
    guest.goto(url + '/products')
    guest.click('#widget summary')
    guest.fill('#send input[name=body]', 'راهنمایی')
    guest.click('#send button')
    expect(guest.locator('#messages')).to_contain_text('راهنمایی')
    with guest.context.browser.new_context() as admin:
        page = admin.new_page()
        page.goto(url + '/register')
        page.fill('#email', 'support@test.org')
        page.fill('#password', 'test-password')
        page.click('main button')
        page.wait_for_url(url + '/products')
        with app.app_context():
            User.query.one().is_admin = True
            db.session.commit()
        page.goto(url + '/admin/support')
        expect(page.locator('#inbox')).to_contain_text('جدید')
        page.click('#threads button')
        expect(page.locator('#messages')).to_contain_text('راهنمایی')
        page.fill('#send input[name=body]', 'در خدمتم')
        page.click('#send button')
        expect(guest.locator('#messages')).to_contain_text('در خدمتم', timeout=9000)
        page.click('#state')
        expect(guest.locator('#send')).to_be_hidden(timeout=9000)


def test_ai_choice(chromium_page, live_shop):
    from unittest.mock import Mock
    app, url = live_shop
    provider = Mock()
    provider.choose.return_value = [1]
    app.config['AI_PROVIDER'] = provider
    page = chromium_page
    page.goto(url + '/style')
    page.fill('[name=question]', 'لباس تابستان')
    page.click('#style-form button')
    expect(page.locator('#answers')).to_contain_text('هوش مصنوعی')
    page.click('#answers .suggestion a')
    expect(page.locator('h1')).to_have_text('مانتو ایرانی')
    provider.choose.assert_called_once()
