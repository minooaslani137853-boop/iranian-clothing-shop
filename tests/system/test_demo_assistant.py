import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Category, Product, StyleHistory, CartItem

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width',[390,1440])
def test_local_stylist(live_shop,chromium_page,width):
    app,url = live_shop
    with app.app_context():
        db.session.add(Category(name='مانتو',size_chart={'M':['۱۶۵–۱۷۵']}))
        for category,color in [('شلوار','سرمه‌ای'),('شلوار','نارنجی'),('کیف','سفید'),('کلاه','کرم')]:
            db.session.add(Product(name=f'{category} {color}',category=category,
                                   price_toman=140000,stock=4,color=color,size='M'))
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width,height=920))
    page.set_default_timeout(10000)
    errors, external = [], []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('request',lambda r: external.append(r.url) if r.url.startswith('http') and not r.url.startswith(url) else None)
    page.goto(url+'/products')
    expect(page.locator('.look, .home-stylist')).to_have_count(0)
    expect(page.locator('.advisor a')).to_have_attribute('href','/style')
    expect(page.locator('.style-privacy')).to_have_count(0)
    page.goto(url+'/products/1')
    expect(page.locator('.style-privacy')).to_have_count(0)
    page.goto(url+'/info/privacy')
    page.click('.style-privacy [value=accept]')
    expect(page.locator('.style-privacy [value=clear]')).to_be_visible()
    page.goto(url+'/style')
    expect(page.locator('.looks .look')).to_have_count(4)
    page.goto(url+'/products/1')
    expect(page.locator('.look').first).to_contain_text('مانتو ایرانی')
    expect(page.locator('.look p, .look details')).to_have_count(0)
    page.goto(url+'/style')
    expect(page.locator('.stylist')).to_contain_text('حالت نمایشی — پیشنهادها')
    page.click('#attach')
    page.click('.choice[data-id="1"]')
    page.click('#profile-open')
    page.fill('[name=height]','170')
    page.fill('[name=weight]','65')
    page.click('#measure button')
    page.click('#style-form button')
    expect(page.locator('#answers')).to_contain_text('سایز تقریبی M')
    expect(page.locator('#answers')).to_contain_text('جدول')
    expect(page.locator('[name=question]')).to_be_enabled()
    page.fill('[name=question]', 'چه رنگی با این بپوشم؟')
    page.press('[name=question]', 'Enter')
    expect(page.locator('#answers')).to_contain_text('مکمل')
    expect(page.locator('#answers')).to_contain_text('همرنگ')
    assert page.locator('#answers img').last.evaluate('async i=>{await i.decode();return i.naturalWidth}')>0
    if width == 390:
        page.click('#nav-toggle')
    page.get_by_role('button',name='پیگیری سفارش',exact=True).click()
    expect(page.locator("#widget #send")).to_be_visible()
    page.locator("#widget summary").click()
    expect(page.locator('#answers a[href="/orders"]')).to_be_visible()
    page.fill('[name=question]', 'ست پیشنهادی برای من')
    page.press('[name=question]', 'Enter')
    expect(page.locator('#answers .look')).to_have_count(2)
    expect(page.locator('#answers .look p, #answers .look details')).to_have_count(0)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#answers .look').first.screenshot(path=f'docs/test-reports/stage24-{width}.png')
    page.locator('#answers .look input[type=submit]').first.click()
    page.wait_for_url('**/cart')
    with app.app_context():
        assert CartItem.query.count()==4
        assert StyleHistory.query.one().events[0]==['view',1]
    page.goto(url+'/info/privacy')
    page.click('.style-privacy [value=clear]')
    expect(page.locator('.style-privacy [value=accept]')).to_be_visible()
    with app.app_context():
        assert StyleHistory.query.count()==0 and CartItem.query.count()==4
    assert not errors and not external


def test_free_text_handoff_and_clear(live_shop, chromium_page):
    app, url = live_shop
    page = chromium_page
    page.goto(url + '/style')
    page.fill('#style-form [name=question]', 'مرسوله من کجاست؟')
    page.click('#style-form button')
    expect(page.locator('#widget #send')).to_be_visible()
    expect(page.locator('#send [name=body]')).to_have_value('')
    page.locator('#widget summary').click()
    page.click('#clear-style')
    expect(page.locator('#answers')).to_be_empty()
    page.goto(url + '/orders')
    page.click('main [data-support]')
    expect(page.locator('#widget #send')).to_be_visible()
    page.locator('#widget summary').click()
    page.click('footer [data-support]')
    expect(page.locator('#widget #send')).to_be_visible()
