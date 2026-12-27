import pytest
from playwright.sync_api import expect

from app.extensions import db
from app.models import Conversation, Message

pytestmark = pytest.mark.system


@pytest.mark.parametrize('width', [390, 1440])
def test_support_panel(live_shop, chromium_page, tmp_path, width):
    app, url = live_shop
    app.config['SUPPORT_ROOT'] = tmp_path / 'private'
    page = chromium_page
    page.set_viewport_size(dict(width=width, height=840))
    page.set_default_timeout(8500)
    page.goto(url + '/products')
    chat = page.locator('#widget')
    page.click('#widget summary')
    page.mouse.move(0, 0)
    expect(chat.locator('#send')).to_be_visible()
    expect(chat.locator('summary')).to_have_css('background-color', 'rgb(22, 22, 22)')
    expect(chat.locator('[type=submit]')).to_be_hidden()
    page.evaluate('document.fonts.ready')
    chat.locator('.support-heading img').evaluate('img=>img.decode()')
    assert chat.evaluate('w=>w.scrollWidth<=w.clientWidth && w.scrollHeight<=w.clientHeight+1')
    assert chat.locator('#send').bounding_box()['y'] > chat.bounding_box()['y'] + chat.bounding_box()['height'] - 65
    chat.screenshot(path=f'docs/test-reports/support-empty-{width}.png')
    page.fill('#send input[name=body]', 'سلام، این مدل رنگ دیگه هم داره؟ ')
    page.click('#support-smile')
    page.locator('#support-emojis button').first.click()
    expect(page.locator('#send input[name=body]')).to_have_value('سلام، این مدل رنگ دیگه هم داره؟ 😊')
    with page.expect_file_chooser() as pick:
        page.click('#support-clip')
    pick.value.set_files('app/static/images/catalog/10-15.webp')
    expect(page.locator('#support-preview')).to_be_visible()
    page.click('#support-preview button')
    expect(page.locator('#support-preview')).to_be_hidden()
    page.set_input_files('input[name=photo]', 'app/static/images/catalog/10-15.webp')
    page.click('#send [type=submit]')
    expect(page.locator('#messages')).to_contain_text('سلام، این مدل رنگ دیگه هم داره؟ 😊')
    page.locator('#messages img').evaluate('img=>img.decode()')
    with app.app_context():
        thread = Conversation.query.one()
        thread.messages.append(Message(staff=True, body='سلام، بله! کرم و سرمه‌ای هم موجوده.'))
        db.session.commit()
    expect(page.locator('#messages')).to_contain_text('سرمه‌ای', timeout=9000)
    page.fill('#send input[name=body]', 'ممنونم')
    page.mouse.move(0, 0)
    chat.screenshot(path=f'docs/test-reports/support-replies-{width}.png')
    page.keyboard.press('Escape')
    expect(chat.locator('#send')).to_be_hidden()
    page.goto(url + '/products/1')
    page.click('#widget summary')
    expect(chat.locator('#messages img')).to_have_count(1)
    page.set_viewport_size(dict(width=width, height=420))
    assert chat.evaluate('w=>w.getBoundingClientRect().top>=0 && w.getBoundingClientRect().bottom<=innerHeight')
    assert chat.locator('#send').bounding_box()['y'] > chat.bounding_box()['y'] + chat.bounding_box()['height'] - 65
    page.click('.support-close')
    expect(chat.locator('#send')).to_be_hidden()
