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
    page.wait_for_timeout(400)
    expect(page.locator('.suggestion img')).to_have_attribute('src', re.compile(r'^/media/product-1'))
    page.locator('.suggestion img').evaluate('img => img.decode()')
    page.screenshot(path=f'docs/test-reports/stage25-{width}.png')
    page.click('#theme')
    expect(page.locator('html')).to_have_class('dark')
    if width == 390:
        page.screenshot(path='docs/test-reports/stage25-dark.png')
    page.click('.keep')
    expect(page.locator('.keep')).to_have_attribute('aria-pressed', 'true')
    page.locator('.feedback button').first.click()
    expect(page.locator('[name=question]')).to_have_value('بیشتر مثل همین پیشنهاد بده')
    page.click('.suggestion form button')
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


@pytest.mark.parametrize('width', [390, 1440])
def test_floating_composer(live_shop, chromium_page, width, tmp_path):
    from app.models import Product
    from app.extensions import db
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    with app.app_context():
        for name in ['کیف', 'شلوار', 'تیشرت', 'پالتو']:
            db.session.add(Product(name=name, price_toman=450000, stock=2))
        db.session.commit()
        for i, family in zip([1,2,4,5,6,7], [7,8,4,9,10,11]):
            copyfile(f'app/static/images/catalog/{family}-1.webp', tmp_path / f'product-{i}.webp')
    page = chromium_page
    page.set_default_timeout(6000)
    page.set_viewport_size(dict(width=width,height=800))
    page.goto(url + '/style')
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(400)
    page.screenshot(path=f'docs/test-reports/stylist-start-{width}.png')
    entry = page.locator('.entry')
    y = entry.bounding_box()['y']
    assert 680 < y < 760
    thread = page.locator('.thread')
    assert thread.evaluate('e=>{e.scrollTop=500;return e.scrollTop}') > 0
    assert entry.bounding_box()['y'] == y
    assert thread.evaluate('e=>e.scrollWidth<=e.clientWidth')
    items = [dict(id=i, name=name,size='M',color='آبی',price=350000,
                  photo=f'/media/product-{i}.webp',url=f'/products/{i}',match='همرنگ')
             for i,name in zip([1,2,4,5,6,7],['مانتو','پیراهن','کیف','شلوار','تیشرت','پالتو'])]
    page.route('**/style',lambda r:r.fulfill(json=dict(answer='این مدل‌ها رو برای ست آبی ببین.',items=items,mode='تست')))
    page.fill('[name=question]', 'ست آبی می‌خوام')
    page.press('[name=question]', 'Enter')
    expect(page.locator('.suggestion')).to_have_count(6)
    expect(page.locator('.refinement')).to_have_count(1)
    thread.evaluate('e=>e.scrollTop=0')
    page.locator('.suggestion img').evaluate_all('imgs=>Promise.all(imgs.map(i=>i.decode()))')
    page.screenshot(path=f'docs/test-reports/studio-chat-{width}.png')
    assert thread.evaluate('e=>{e.scrollTop=500;return e.scrollTop}') > 0
    assert entry.bounding_box()['y'] == y
    assert thread.evaluate('e=>e.scrollWidth<=e.clientWidth')
    page.click('.options button')
    page.click('.refinement button[type=submit]')
    expect(page.locator('.my-message')).to_have_count(2)
