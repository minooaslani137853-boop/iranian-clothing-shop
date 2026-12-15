import pytest
from playwright.sync_api import expect

from app.services.seed import seed
from app.services.editorial import write_details

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1600])
def test_product_preview_and_order(chromium_page, live_shop, tmp_path, width):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        seed()
        write_details(1, {'material': 'پنبه', 'wash': 'شست‌وشوی دستی', 'model': 'P-01'})
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=940))
    page.goto(url + '/products')
    page.click('#pause')
    page.screenshot(path=f'docs/test-reports/window-{width}.png', animations='disabled')
    assert page.locator('#new').evaluate("e => e.compareDocumentPosition(document.querySelector('.promos')) & 4")
    if width > 1000:
        page.locator('#menu summary').first.click()
        expect(page.locator('.collections-menu').first).to_be_visible()
        page.screenshot(path='docs/test-reports/window-menu.png', animations='disabled')
        page.keyboard.press('Escape')
    page.goto(url + '/products?q=مانتو+ایرانی')
    card = page.locator('#results .product-card').first
    card.hover()
    card.locator('.quick').click()
    preview = page.locator('#preview')
    expect(preview).to_be_visible()
    expect(preview).to_contain_text('P-01')
    preview.locator('[data-step="1"]').click()
    expect(preview.locator('[name=quantity]')).to_have_value('2')
    preview.locator('.buy button').click()
    expect(page.locator('.bag')).to_contain_text('700,000')
    page.goto(url + '/products/1')
    expect(page.locator('.specs')).to_contain_text('پنبه')
    expect(page.locator('.care')).to_contain_text('شست‌وشوی دستی')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=f'docs/test-reports/window-item-{width}.png', animations='disabled')
    page.click('#widget summary')
    expect(page.locator('#send')).to_be_visible()
    page.screenshot(path=f'docs/test-reports/window-chat-{width}.png', animations='disabled')
