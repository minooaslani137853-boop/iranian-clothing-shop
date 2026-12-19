import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Category, Product, User

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width',[390,1440])
def test_shared_category_purchase(live_shop,chromium_page,width):
    app,url = live_shop
    with app.app_context():
        result = app.test_cli_runner().invoke(args=['upgrade-db'])
        assert result.exit_code == 0, result.exception
        admin = User(email='catalog25@example.org',is_admin=True)
        admin.set_password('testing-only')
        db.session.add(admin)
        db.session.commit()
        extra = Category.query.filter_by(name='لباس ورزشی').one().id
    page=chromium_page
    page.set_default_timeout(10000)
    page.set_viewport_size(dict(width=width,height=920))
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url+'/login')
    page.fill('#email','catalog25@example.org')
    page.fill('#password','testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url+'/admin/products/new')
    page.fill('#name','مدل کوهستان')
    page.select_option('#gender','یونیسکس')
    page.select_option('#category',label='شلوار جین')
    expect(page.locator('#size')).to_have_value('30')
    page.select_option('#category',label='کفش')
    expect(page.locator('#size')).to_have_value('39')
    page.click('.extra-categories summary')
    page.check(f'[name=extra_category][value="{extra}"]')
    page.fill('#price_toman','600000')
    page.fill('#stock','4')
    page.fill('#color','سبز')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    with app.app_context():
        p=Product.query.filter_by(name='مدل کوهستان').one()
        assert p.category=='کفش' and p.stock==4 and p.extra_categories[0].id==extra
    for i,root in enumerate(['زنانه','مردانه']):
        page.goto(url+'/products')
        if width==390:
            page.click('#hamburger')
        menu=page.locator('#menu details').nth(i)
        menu.locator('summary').click()
        if width==390:
            assert page.locator('#menu').bounding_box()['width'] >= width * .85
        expect(menu.locator('svg.category-mark')).to_have_count(20 if not i else 15)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if not i:
            page.screenshot(path=f'docs/test-reports/stage25-{width}.png',animations='disabled')
        menu.get_by_text('لباس ورزشی',exact=True).click()
        expect(page.locator('h1')).to_have_text('لباس ورزشی')
        expect(page.locator('[aria-label="مسیر صفحه"]')).to_contain_text(root)
        expect(page.locator('#results .product-card')).to_have_count(1)
        expect(page.locator('#results')).to_contain_text('مدل کوهستان')
        page.check('[name=available]') if width>760 else page.select_option('[name=sort]','low')
        page.wait_for_url('**/*'+('available=1*' if width>760 else 'sort=low*'))
        assert 'department=' in page.url
    page.click('.product-info h3 a')
    page.click('.buy button')
    expect(page.locator('.bag')).to_contain_text('600,000')
    assert not errors
