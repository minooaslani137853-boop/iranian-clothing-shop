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
    # Hold the response to check pending UI even on a fast local server.
    pending = []
    page.route('**/style', lambda route: pending.append(route), times=1)
    with page.expect_request(url + '/style'):
        page.press('[name=question]', 'Enter')
    expect(page.locator('.typing')).to_be_visible()
    expect(page.locator('[name=question]')).to_be_disabled()
    pending[0].continue_()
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
    expect(page.locator('.suggestion')).to_have_count(12)
    expect(page.locator('.refinement')).to_have_count(0)


@pytest.mark.parametrize('width', [390, 1440])
def test_storefront_entry(live_shop, chromium_page, width):
    from app.models import Product
    from app.extensions import db
    app, url = live_shop
    with app.app_context():
        for name, size in [('شلوار بگ', '۳۶'), ('شلوار بگ', '40'), ('هودی', '36')]:
            db.session.add(Product(name=name, price_toman=300000, size=size, stock=2))
        db.session.commit()
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=800))
    page.goto(url + '/products')
    page.evaluate('document.fonts.ready')
    form = page.locator('#style-entry')
    expect(form).to_be_visible()
    y = form.bounding_box()['y']
    assert 680 < y < 760
    for fraction in [.5, 1]:
        page.evaluate('n=>window.scrollTo(0,document.documentElement.scrollHeight*n)', fraction)
        page.wait_for_function('window.scrollY > 0')
        expect(form).to_be_in_viewport()
        assert abs(form.bounding_box()['y'] - y) < 1
        if fraction == .5:
            page.screenshot(path=f'docs/test-reports/entry-{width}.png')
    form.locator('input').fill('من سایزم 36 هست ی شلوار بگ میخوام')
    form.locator('input').press('Enter')
    expect(page.locator('.suggestion strong')).to_have_count(1)
    expect(page.locator('.suggestion strong')).to_contain_text('شلوار بگ')
    page.click('.options button')
    page.click('.refinement button[type=submit]')
    expect(page.locator('.suggestion')).to_have_count(2)
    expect(page.locator('.answer').last).to_contain_text('روزمره')
    expect(page.locator('.refinement')).to_have_count(0)
    page.reload()
    expect(page.locator('#answers')).to_be_empty()


@pytest.mark.parametrize('width', [390, 1440])
def test_direct_chat_submission(live_shop, chromium_page, width, tmp_path, monkeypatch):
    """A late or missing chat script must never turn the tab into a JSON document."""
    from app.services.style import OpenAIProvider
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    copyfile('app/static/images/catalog/7-1.webp', tmp_path / 'product-1.webp')
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    calls = []

    def answer(context, options):
        calls.append(context)
        return dict(answer='برای قرار عصرانه، **مانتوی آبی** رو با شال سفید ست کن.', ids=[1])

    monkeypatch.setattr(provider, 'chat', answer)
    page = chromium_page
    page.set_default_timeout(6000)
    page.set_viewport_size(dict(width=width, height=800))
    # In one case the script recovers on the response page.
    page.route('**/static/js/style.js*', lambda route: route.abort(), times=1 if width == 1440 else 2)
    page.goto(url + '/style')
    field = page.locator('#style-form [name=question]')
    question = 'برای قرار عصرانه چی بپوشم؟'
    field.fill(question)
    with page.expect_navigation() as navigation:
        field.press('Enter')
    assert navigation.value.headers['content-type'].startswith('text/html')
    assert page.url == url + '/style'
    expect(page.locator('.my-message')).to_have_text(question)
    expect(page.locator('.answer')).to_contain_text('مانتوی آبی')
    expect(page.locator('#answers .suggestion a')).to_have_attribute('href', '/products/1')
    expect(page.locator('.entry')).to_be_in_viewport()
    assert len(calls) == 1
    page.evaluate('document.fonts.ready')
    page.locator('#answers img').evaluate('img=>img.decode()')
    page.wait_for_timeout(300)
    page.screenshot(path=f'docs/test-reports/response-{width}.png')
    field.fill('با چی ست کنم؟')
    with page.expect_response(url + '/style') as followup:
        field.press('Enter')
    mime = 'application/json' if width == 1440 else 'text/html'
    assert followup.value.headers['content-type'].startswith(mime)
    assert len(calls) == 2 and question in calls[1]['previous'][0]
    if width == 1440:
        expect(page.locator('#answers .suggestion')).to_have_count(2)
        page.click('#clear-style')
        expect(page.locator('#answers')).to_be_empty()


def test_variant_photos_and_work_context(live_shop, chromium_page, tmp_path):
    from app.models import Product
    from app.extensions import db
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    with app.app_context():
        for name, category, color, size in [
            ('مانتو ایرانی', 'مانتو', 'آبی', 'L'), ('شلوار راسته', 'شلوار', 'مشکی', '38'),
            ('شلوار راسته', 'شلوار', 'مشکی', '36'), ('کیف ساحلی', 'کیف', 'آبی', 'بزرگ')]:
            db.session.add(Product(name=name, category=category, color=color, size=size, price_toman=450000, stock=2))
        db.session.commit()
    for pid, source in [(1, 7), (5, 8)]:
        copyfile(f'app/static/images/catalog/{source}-1.webp', tmp_path / f'gallery-{pid}-first.webp')
    page = chromium_page
    page.goto(url + '/products/4?choose=1')
    for pid, image_id in [(4, 1), (6, 5)]:
        image = page.locator(f'.look-items a[href^="/products/{pid}?"] img').first
        image.scroll_into_view_if_needed()
        expect(image).to_have_attribute('src', re.compile(f'/media/gallery-{image_id}-first'))
        assert image.evaluate('async img => {await img.decode();return img.naturalWidth}') > 0
    page.goto(url + '/style')
    field = page.locator('#style-form [name=question]')
    field.fill('برای محل کار چی بپوشم؟')
    field.press('Enter')
    expect(page.locator('#answers .suggestion')).to_have_count(2)
    expect(page.locator('#answers')).not_to_contain_text('کیف ساحلی')
    expect(page.locator('.refinement')).to_have_count(0)
    expect(page.locator('#answers img[src^="/media/"]')).to_have_count(2)
    field.fill('سایز شلوار رو چطور اندازه بگیرم؟')
    field.press('Enter')
    expect(page.locator('.answer').last).to_contain_text('فاق')
    expect(page.locator('.refinement')).to_have_count(0)


@pytest.mark.parametrize('width', [390, 1440])
def test_garment_followup(live_shop, chromium_page, width, tmp_path):
    from app.models import Product
    from app.extensions import db
    app, url = live_shop
    app.config['MEDIA_ROOT'] = tmp_path
    with app.app_context():
        for name, category, gender, size, color in [
                ('شلوار راسته', 'شلوار', 'زنانه', '36', 'مشکی'),
                ('شلوار جین', 'شلوار', 'مردانه', '۳۶', 'آبی'),
                ('تاپ', 'تاپ', 'زنانه', 'L', 'صورتی')]:
            db.session.add(Product(name=name, category=category, color=color, size=size, gender=gender,
                                   price_toman=450000, stock=2))
        db.session.commit()
    copyfile('app/static/images/catalog/8-1.webp', tmp_path / 'product-4.webp')
    page = chromium_page
    page.set_default_timeout(6000)
    page.set_viewport_size(dict(width=width, height=800))
    page.goto(url + '/style')
    field = page.locator('#style-form [name=question]')
    prompt = 'من سایز کمرم 36هست چه شلواری بخرم'
    field.fill(prompt)
    field.press('Enter')
    choices = page.locator('.style-choices')
    expect(choices.locator('button')).to_have_text(['زنانه', 'مردانه', 'فرقی نداره'])
    expect(page.locator('.refinement')).to_have_count(0)
    expect(choices).to_be_in_viewport()
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(300)
    page.screenshot(path=f'docs/test-reports/garment-choice-{width}.png')
    if width == 390:
        choices.get_by_text('زنانه').click()
    else:
        field.fill('ددخترونه میخوام')
        field.press('Enter')
    expect(page.locator('#answers .suggestion strong')).to_have_text('شلوار راسته · مشکی 36')
    expect(page.locator('.style-choices')).to_have_count(0)
    expect(page.locator('.refinement')).to_have_count(0)
    expect(page.locator('#answers .my-message')).to_have_count(2)
    field.fill('مردانه')
    field.press('Enter')
    expect(page.locator('#answers .suggestion strong').last).to_contain_text('شلوار جین')
    page.click('#clear-style')
    field.fill(prompt)
    field.press('Enter')
    expect(choices).to_be_visible()
    choices.get_by_text('فرقی نداره').click()
    expect(page.locator('#answers .suggestion')).to_have_count(2)


@pytest.mark.parametrize('width', [390, 1440])
def test_style_product_controls(live_shop, chromium_page, width):
    from app.extensions import db
    from app.models import Product
    app, url = live_shop
    with app.app_context():
        hat = Product(name='کلاه', color='آبی', category='کلاه', size='فری‌سایز',
                      price_toman=450000, stock=2)
        db.session.add(hat)
        db.session.commit()
        hat_id = hat.id
    page = chromium_page
    page.set_default_timeout(5000)
    page.set_viewport_size(dict(width=width, height=880))
    page.goto(url + '/style')
    page.locator(f'.mosaic [data-pick="{hat_id}"]').click()
    label = page.locator('#attached')
    expect(label).to_contain_text('کلاه')
    for theme in ('light', 'dark'):
        if theme == 'dark':
            page.click('#theme')
        label.hover()
        contrast = label.evaluate(r"""el => {
            const luminance = rgb => {
                const [r,g,b] = rgb.match(/\d+/g).map(n => n/255)
                    .map(v => v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4)
                return .2126*r + .7152*g + .0722*b
            }
            const style = getComputedStyle(el)
            const a = luminance(style.color), b = luminance(style.backgroundColor)
            return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
        }""")
        assert contrast >= 4.5
        if width == 1440:
            page.locator('.write').screenshot(path=f'docs/test-reports/attached-{theme}.png')
    label.click()
    expect(label).to_be_hidden()
    page.click('#theme')
    page.fill('[name=question]', 'قیمت کلاه')
    page.press('[name=question]', 'Enter')
    card = page.locator('.suggestion').first
    expect(card.locator('strong')).to_contain_text('کلاه')
    for button in (card.locator('.refine'), card.locator('.keep')):
        button.hover()
        offset = button.evaluate("""button => {
            const box = button.getBoundingClientRect()
            const icon = button.querySelector('svg').getBoundingClientRect()
            return [box.width - box.height, (box.left+box.right-icon.left-icon.right)/2,
                    (box.top+box.bottom-icon.top-icon.bottom)/2]
        }""")
        assert max(map(abs, offset)) <= 0.5
    page.evaluate('document.fonts.ready')
    card.screenshot(path=f'docs/test-reports/assistant-actions-{width}.png')
    card.locator('.refine').click()
    expect(label).to_contain_text('کلاه')
