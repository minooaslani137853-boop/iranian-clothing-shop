import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import User, Product

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width',[390,1440])
def test_admin_to_storefront(live_shop,chromium_page,width):
    app,url = live_shop
    with app.app_context():
        staff = User(email='options@example.org',is_admin=True)
        staff.set_password('testing-only')
        db.session.add(staff)
        db.session.commit()
    page = chromium_page
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_viewport_size(dict(width=width,height=960))
    page.set_default_timeout(10000)
    page.goto(url+'/login')
    page.fill('#email','options@example.org')
    page.fill('#password','testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url+'/admin/products')
    page.click('a[href="/admin/options"]')
    page.click('[href$="field=fit"]')
    page.fill('form:has([value=add]) [name=value]','کلاسیک')
    page.click('[value=add]')
    expect(page.locator('.option-row').last.locator('[name=value]')).to_have_value('کلاسیک')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.goto(url+'/admin/products/1/edit')
    page.click('.model-fields summary')
    for k,v in dict(fit='کلاسیک',material='ترکیبی',wash='ماشین ۳۰ درجه',iron='اتو ندارد',
                    dry='آویز',bleach='غیرمجاز است',model_size='M',collar='__other__').items():
        page.select_option(f'[name=pick_{k}]',v)
    page.fill('[name=collar]','انگلیسی')
    page.fill('[name=percent]','۷۰')
    for key,values in [('season',['بهار','تابستان']),('labels',['ست','هدیه'])]:
        for value in values:
            page.check(f'[name=pick_{key}][value="{value}"]')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('.spec-picker').evaluate("el=>el.scrollIntoView({block:'start',behavior:'instant'})")
    page.screenshot(path=f'docs/test-reports/stage23-{width}.png',animations='disabled')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        info = db.session.get(Product,1).specifications
        assert info['material']=='ترکیبی (70٪)' and info['season']=='بهار، تابستان'
    page.goto(url+'/admin/details/1')
    expect(page.locator('[name=pick_collar]')).to_have_value('__other__')
    expect(page.locator('[name=percent]')).to_have_value('70')
    expect(page.locator('[name=pick_labels][value="هدیه"]')).to_be_checked()
    page.goto(url+'/products?sort=special')
    if width==390:
        page.click('.drawer summary')
    for key,value in [('season','تابستان'),('fit','کلاسیک'),('material','ترکیبی')]:
        with page.expect_response(lambda response: '/products?' in response.url and key+'=' in response.url):
            page.select_option('#'+key,value)
        expect(page.locator('[data-remove='+key+']')).to_be_attached()
    if width==390:
        page.click('#done')
    expect(page.locator('.product-card')).to_have_count(1)
    expect(page.locator('.tags')).to_contain_text('هدیه')
    page.click('.product-card h3 a')
    page.get_by_text('جزئیات محصول',exact=True).click()
    expect(page.locator('.folds details').first).to_contain_text('کلاسیک')
    page.get_by_text('مراقبت و شستشو',exact=True).click()
    expect(page.locator('[data-care]')).to_have_count(4)
    expect(page.locator('.care')).to_contain_text('ماشین ۳۰ درجه')
    page.click(".delivery")
    expect(page.locator("#delivery")).to_have_attribute("open","")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors
