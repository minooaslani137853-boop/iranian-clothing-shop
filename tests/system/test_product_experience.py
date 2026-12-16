from io import BytesIO

import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Category, Product, Review, User
from app.services.editorial import save_image
from tests.system.test_gallery import sample

pytestmark = pytest.mark.system


@pytest.fixture
def product_site(live_shop, tmp_path):
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        p = db.session.get(Product, 1)
        p.specifications = dict(model='PM-54', model_size='M', material='کتان', fit='آزاد',
                                features='دو جیب کناری\nدکمه‌های مخفی', wash='آب سرد')
        p.discount_percent = 40
        admin = User(email='editor@example.org', is_admin=True)
        admin.set_password('testing-only')
        db.session.add_all([admin, Category(name='مانتو', size_chart={'M':['170','90','72','97','']})])
        for name, category, color, size, stock in [
             (p.name, 'مانتو', 'آبی', 'S', 8), (p.name, 'مانتو', 'کرم', 'M', 5),
             ('مانتو بهار', 'مانتو', 'کرم', 'XS', 4), ('شلوار راسته', 'شلوار', 'کرم', '38', 3)]:
            db.session.add(Product(name=name, category=category, color=color, size=size, stock=stock,
                                   price_toman=350000, specifications=p.specifications,
                                   discount_percent=40 if name == p.name else 0))
        db.session.flush()
        db.session.add_all([Review(product_id=1, user_id=admin.id, stars=5, body='خوش‌دوخت'),
                            Review(product_id=5, user_id=admin.id, stars=4, body='سبک')])
        db.session.commit()
        for pid, colors in [(1, ('navy','steelblue')), (5, ('wheat','tan'))]:
            for slot, shade in zip(('product','back'), colors):
                save_image(f'{slot}-{pid}', BytesIO(sample(shade)['buffer']))
    return app, url


@pytest.mark.parametrize('width', [390, 1440])
def test_interactive_product(product_site, chromium_page, width):
    app, url = product_site
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=920))
    page.context.grant_permissions(['clipboard-read','clipboard-write'])
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(url + '/products/1')
    page.click('#cookie-note button')
    page.reload()
    expect(page.locator('#cookie-note')).to_be_hidden()
    expect(page.locator('.item-codes')).to_contain_text('PM-54')
    expect(page.locator('.rating')).to_contain_text('۴.۵ از ۵ · ۲ نظر')
    expect(page.locator('.price-line')).to_contain_text('210,000')
    expect(page.locator('.price-line del')).to_contain_text('350,000')
    expect(page.locator('.saving')).to_have_text('ذخیره ۴۰٪')
    expect(page.locator('.installment')).to_have_text('پرداخت اقساطی به‌زودی')
    expect(page.locator('.variants .size-chip')).to_have_count(7)
    expect(page.locator('.buy button')).to_be_disabled()
    expect(page.locator('.glance span')).to_have_count(3)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    image = page.locator('.detail-visual img')
    assert image.evaluate('async img => {await img.decode();return img.naturalWidth}') == 120
    if width == 390:
        session = page.context.new_cdp_session(page)
        session.send('Emulation.setTouchEmulationEnabled', {'enabled':True})
        for kind, x in [('touchStart',310), ('touchMove',210), ('touchMove',65), ('touchEnd',None)]:
            session.send('Input.dispatchTouchEvent', dict(type=kind, touchPoints=[dict(x=x,y=250)] if x else []))
        expect(image).to_have_js_property('src', page.locator('.thumbnail img').last.evaluate('img=>img.src'))
        expect(page.locator('main .buy')).to_have_css('position','fixed')
        page.select_option('.size-picker','1')
    else:
        image.hover()
        expect(image).to_have_css('transform','matrix(1.95, 0, 0, 1.95, 0, 0)')
        page.click('.variants [data-size=M]')
    expect(page.locator('.stock-state')).to_have_text('موجود: ۳ عدد')
    page.mouse.move(0,0)
    page.locator('.size-heading').evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    page.screenshot(path=f'docs/test-reports/stage21-product-{width}.png', animations='disabled')
    page.click('.product-detail [data-tone="کرم"]')
    expect(page.locator('.stock-state')).to_have_text('موجود: ۵ عدد')
    expect(page.locator('.tone-name').first).to_have_text('کرم')
    assert '/product-5.webp' in image.get_attribute('src')
    page.locator('.thumbnail').last.click()
    assert '/back-5.webp' in image.get_attribute('src')
    page.click('[data-popup=measure]')
    chart = page.locator('[data-panel=measure]')
    expect(chart).to_be_visible()
    expect(chart.locator('.chosen td')).to_have_text(['170','90','72','97','—'])
    chart.screenshot(path=f'docs/test-reports/stage21-chart-{width}.png')
    page.keyboard.press('Escape')
    page.click('[data-popup=advisor]')
    page.fill('.size-advisor [name=height]', '170')
    page.fill('.size-advisor [name=weight]', '65')
    page.click('.size-advisor [type=submit]')
    expect(page.locator('.size-advisor output')).to_contain_text('سایز تقریبی M')
    page.keyboard.press('Escape')
    page.click('[data-support]')
    expect(page.locator('#send')).to_be_visible()
    page.fill('#send input[name=body]', 'سایز این مدل را می‌خواهم')
    page.click('#send button')
    expect(page.locator('#messages')).to_contain_text('سایز این مدل')
    page.click('#widget summary')
    page.click('[data-popup=share]')
    page.click('[data-copy]')
    expect(page.locator('[data-panel=share] output')).to_have_text('لینک کپی شد.')
    link = page.evaluate('navigator.clipboard.readText()')
    assert link == url + '/products/5?size=M'
    for channel in ['telegram','whatsapp']:
        assert 'products%2F5%3Fsize%3DM' in page.locator(f'[data-channel={channel}]').get_attribute('href')
    page.keyboard.press('Escape')
    for index, phrase in enumerate(['دکمه‌های مخفی','کتان','هفت روز کاری']):
        fold = page.locator('.folds details').nth(index)
        fold.locator('summary').click()
        expect(fold).to_have_attribute('open','')
        expect(fold).to_contain_text(phrase)
        fold.locator('summary').click()
        assert not fold.evaluate('el=>el.open')
    page.click('.delivery')
    expect(page.locator('#delivery')).to_have_attribute('open','')
    expect(page.locator('.related-links')).to_contain_text('شلوار')
    expect(page.locator('.recommendations').first).to_contain_text('مانتو بهار')
    expect(page.locator('.recommendations').last).to_contain_text('شلوار راسته')
    page.click('.rating')
    expect(page.locator('#reviews')).to_be_in_viewport()
    page.click('.save-share input[type=submit]')
    expect(page.locator('.save-share input[type=submit]')).to_have_value('♥ حذف از علاقه‌مندی‌ها')
    page.click('.similar-size[aria-label$=" XS"]')
    expect(page.locator('#results .product-card')).to_have_count(1)
    expect(page.locator('#results')).to_contain_text('مانتو بهار')
    assert not errors


def test_product_editor_and_chart(product_site, chromium_page):
    app, url = product_site
    page = chromium_page
    page.goto(url + '/login')
    page.fill('#email','editor@example.org')
    page.fill('#password','testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url + '/admin/products/1/edit')
    page.click('.model-fields summary')
    page.fill('#discount_percent', '15')
    for field, value in dict(material='نخ', model_size='S', features='آستر سبک\nیقه گرد',
                             wash='شست‌وشوی دستی', fit='استاندارد').items():
        page.fill(f'#studio-form [name={field}]', value)
    page.check('[name=sync_model]')
    page.click('#studio-form button')
    page.wait_for_url('**/admin/products')
    page.goto(url + '/admin/categories')
    page.get_by_role('link', name='جدول سایز').first.click()
    page.fill('[data-chart=M] [name=measure_1]', '92')
    page.click('main form button')
    expect(page.locator('[data-chart=M] [name=measure_1]')).to_have_value('92')
    page.goto(url + '/products/5?size=M')
    expect(page.locator('.price-line')).to_contain_text('297,500')
    expect(page.locator('.folds')).to_contain_text('یقه گرد')
    expect(page.locator('.specs')).to_contain_text('استاندارد')
    page.click('[data-popup=measure]')
    expect(page.locator('.chosen')).to_contain_text('92')
