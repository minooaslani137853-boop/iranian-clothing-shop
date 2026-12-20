import re
from shutil import copyfile

import pytest
from playwright.sync_api import expect


pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_style_chat(live_shop, chromium_page, width, tmp_path):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    copyfile('app/static/images/catalog/7-1.webp', tmp_path / 'product-1.webp')
    page = chromium_page
    page.set_default_timeout(12000)
    page.set_viewport_size(dict(width=width, height=900))
    page.goto(url + '/style')
    page.click('#attach')
    page.fill('#picker input', 'مانتو')
    expect(page.locator('.choice:visible')).to_have_count(1)
    page.keyboard.press('Escape')
    if width == 390:
        page.click('#profile-open')
    page.fill('#measure [name=height]', '170')
    page.fill('#measure [name=weight]', '65')
    page.click('#measure button')
    page.reload()
    expect(page.locator('#measure [name=height]')).to_have_value('170')
    page.click('#attach')
    page.click('.choice[data-id="1"]')
    page.fill('[name=question]', 'چه سایزی مناسب منه؟')
    page.press('[name=question]', 'Enter')
    expect(page.locator('.typing')).to_be_visible()
    expect(page.locator('[name=question]')).to_be_disabled()
    expect(page.locator('.suggestion')).to_contain_text('سایز پیشنهادی M')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.evaluate('document.fonts.ready')
    expect(page.locator('.suggestion img')).to_have_attribute('src', re.compile(r'^/media/product-1'))
    page.locator('.suggestion img').evaluate('img => img.decode()')
    page.screenshot(path=f'docs/test-reports/stage25-{width}.png')
    page.click('#theme')
    expect(page.locator('html')).to_have_class('dark')
    if width == 390:
        page.screenshot(path='docs/test-reports/stage25-dark.png')
    page.click('.suggestion button')
    page.wait_for_url('**/cart')
    expect(page.locator('main')).to_contain_text('مانتو ایرانی')


def test_retry_markdown(live_shop, chromium_page):
    page = chromium_page
    page.goto(live_shop[1] + '/style')
    page.route('**/style', lambda r: r.fulfill(json={
        'answer': '## رنگ\n- **آبی**\n- <img src=x>', 'mode': 'هوش مصنوعی', 'items': []
    }))
    page.route('**/style', lambda r: r.abort(), times=1)
    page.click('.prompts button')
    page.click('.retry')
    expect(page.locator('.answer li strong')).to_have_text('آبی')
    expect(page.locator('.answer li')).to_have_count(2)
    expect(page.locator('.answer img')).to_have_count(0)
    expect(page.locator('.answer')).not_to_contain_text('**')
    expect(page.locator('.answer')).not_to_contain_text('#')
    expect(page.locator('.my-message')).to_have_count(1)
