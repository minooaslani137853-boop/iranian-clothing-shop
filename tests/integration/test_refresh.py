def test_policy_and_metadata(app):
    client = app.test_client()
    for path, keyword in [('/info/privacy', 'کوکی'), ('/info/terms', 'انصراف'), ('/products', 'کاتالوگ')]:
        html = client.get(path).get_data(as_text=True)
        assert keyword in html and '<meta name="description"' in html
        assert '/info/privacy' in html and 'ضمانت اصالت' in html


def test_mobile_header(live_shop, chromium_page):
    page = chromium_page
    page.set_viewport_size(dict(width=360, height=740))
    page.goto(live_shop[1] + '/products')
    assert page.locator('.site-header').evaluate('h => getComputedStyle(h).position') == 'sticky'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('.ribbon').count() == 2
