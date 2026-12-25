import json

import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Category, Product

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [360, 1360])
def test_listing(live_shop, chromium_page, width):
    app, url = live_shop
    with app.app_context():
        db.session.add(Category(name='مانتو', listing=dict(title='مانتوی فصل', description='پوشاک بهاره',
            banner1='ست بهاره', link1='/style', image1='/static/images/ui.svg', guide='انتخاب قد مناسب',
            question1='چه رنگی؟', answer1='آبی روشن')))
        db.session.add_all([Product(name=f'بهار {i}', category='مانتو', size='S', color='سبز',
                            price_toman=400000+i, stock=i, discount_percent=10,
                            specifications=dict(material='کتان', collar='گرد', sleeve='بلند', labels='۱۰۰٪ نخ، پرفروش'))
                            for i in range(25)])
        db.session.commit()
    page = chromium_page
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(6000)
    page.set_viewport_size(dict(width=width,height=900))
    page.goto(url+'/products?category=مانتو')
    page.evaluate('window.stillHere = true')
    assert 'مانتوی فصل' in page.title()
    assert 'پوشاک بهاره' in page.locator('meta[name=description]').get_attribute('content')
    assert json.loads(page.locator('#catalog script').text_content())['numberOfItems'] == 26
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    expect(page.locator('.campaign')).to_have_attribute('href','/style')
    expect(page.locator('.campaign img')).to_have_attribute('src','/static/images/ui.svg')
    expect(page.locator('.advice details')).to_have_count(3)
    page.locator('.advice summary').first.click()
    expect(page.get_by_text('آبی روشن',exact=True)).to_be_visible()
    expect(page.locator('.progress')).to_contain_text('۲۴ از ۲۶')
    page.screenshot(path=f"docs/test-reports/stage22-{width}.png", animations="disabled")
    page.evaluate('''() => {
        const grid = document.querySelector('#results')
        new MutationObserver(() => {
          if (grid.hasAttribute('aria-busy'))
            window.skeleton = getComputedStyle(grid, '::before').backgroundImage
        }).observe(grid,{attributes:true})
    }''')
    page.click('#more')
    expect(page.locator('#results article')).to_have_count(26)
    assert 'gradient' in page.evaluate('window.skeleton')
    boxes = page.locator('[data-compare]')
    for i in range(4):
        boxes.nth(i).check()
    expect(boxes.nth(4)).to_be_disabled()
    page.click('#compare-bar button:first-child')
    expect(page.locator('#comparison tr')).to_have_count(4)
    expect(page.locator('#comparison')).to_contain_text('کتان')
    page.click('#comparison button')
    page.click('#compare-bar button:last-child')
    if width == 360:
        page.click('.drawer summary')
    page.select_option('#material','کتان')
    expect(page.locator('.progress')).to_contain_text('۲۴ از ۲۵')
    assert 'material=' in page.url
    page.check('[name=available]')
    expect(page.locator('#more')).to_have_count(0)
    if width == 360:
        page.click('#done')
    expect(page.locator('.tags').first).to_contain_text('۱۰۰٪ نخ')
    page.select_option('[name=sort]','high')
    expect(page.locator('article h3').first).to_contain_text('بهار 24')
    assert page.evaluate('window.stillHere')
    page.reload()
    expect(page.locator('#results article')).to_have_count(24)
    if width == 360:
        page.click('.drawer summary')
    page.click('[data-dot="آبی"]')
    expect(page.locator('.empty-state')).to_have_count(1)
    if width == 360:
        page.click('#done')
    page.click('.empty-state a')
    expect(page.locator('.progress')).to_contain_text('۲۴ از ۲۶')
    assert not errors


def test_banner_editor_and_price(live_shop, chromium_page, tmp_path):
    from app.models import User
    from tests.system.test_gallery import sample
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path / 'media'
    with app.app_context():
        manager = User(email='catalog@example.org',is_admin=True)
        manager.set_password('testing-only')
        db.session.add_all([manager, Category(name='مانتو')])
        db.session.commit()
    page = chromium_page
    page.set_default_timeout(7000)
    page.goto(url+'/login')
    page.fill('#email','catalog@example.org')
    page.fill('#password','testing-only')
    page.click('main button')
    page.wait_for_url('**/products')
    page.goto(url+'/admin/categories')
    page.click('a[href$="/listing"]')
    page.fill('[name=banner1]','ست فصل')
    page.fill('[name=link1]','/style')
    page.set_input_files('[name=photo1]',sample('green'))
    page.fill('[name=guide]','راهنمای انتخاب مانتو')
    page.click('main form button')
    page.wait_for_url('**/admin/categories')
    page.goto(url+'/products?category=مانتو')
    expect(page.locator('.campaign')).to_contain_text('ست فصل')
    assert page.locator('.campaign img').evaluate('async img => {await img.decode(); return img.naturalWidth}') == 120
    expect(page.locator('.advice')).to_contain_text('راهنمای انتخاب مانتو')
    page.locator('[data-bound=max_price]').press('ArrowLeft')
    expect(page.locator('.empty-state')).to_be_visible()
    assert 'max_price=349999' in page.url
    page.click('[data-remove=max_price]')
    expect(page.locator('.progress')).to_contain_text('۱ از ۱')


@pytest.mark.parametrize('width', [360, 1360])
def test_storefront_faq(live_shop, chromium_page, width):
    _, url = live_shop
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=800))
    page.goto(url + '/products')
    expect(page.locator('main .questions')).to_have_count(0)
    expect(page.locator('main')).not_to_contain_text('راهنمای خرید')
    expect(page.locator('#catalog .voices + section > h2')).to_have_text('سؤال‌های متداول')
    expect(page.locator('main details[name=faq]')).to_have_count(3)
    page.locator('details[name=faq] summary').first.click()
    expect(page.locator('details[name=faq] p').first).to_be_visible()
