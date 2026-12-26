import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from secrets import token_urlsafe

import pytest

from app.models import User, Product
from app.extensions import db
from app.services.style import provider_for
from tests.integration.test_stylist24 import wardrobe, consent
from tests.integration.test_orders import post, checkout, prepare

pytestmark = pytest.mark.integration


def test_transport_and_support(app, wardrobe):
    seen = []
    secret = token_urlsafe()
    class Gateway(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.path == '/v1/chat/completions'
            assert self.headers['Authorization'] == 'Bearer ' + secret
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            assert body['model'] == 'claude-haiku-5.5'
            seen.append(json.loads(body['messages'][1]['content']))
            answer = dict(answer='این ترکیب مناسب است', ids=[1] if len(seen)==1 else [9])
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(dict(choices=[dict(message=dict(content=json.dumps(answer)))])).encode())

    with HTTPServer(('127.0.0.1',0), Gateway) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            provider = provider_for(dict(ZHARF_API_KEY=secret, ZHARF_MODEL=app.config['ZHARF_MODEL']))
            assert provider.base == 'https://platform.zharf.ai/v1'
            provider.base = f'http://127.0.0.1:{server.server_port}/v1'
            app.config['AI_PROVIDER'] = provider
            for q in ['پی‌گیری سفارشم', 'پرداخت ناموفق', 'تعویض سایز', 'مرجوعی', 'کد رهگیری', token_urlsafe(32), 'مرسوله کجاست', 'تماس ۰۹۱۲۳۴۵۶۷۸۹']:
                assert post(wardrobe,'/style',dict(question=q)).json['tracking']
            assert not seen
            result = post(wardrobe,'/style',dict(question='آزادتر چی؟',history=json.dumps(['لباس آبی','پیگیری سفارش']))).json
            assert result['mode']=='هوش مصنوعی' and result['items'][0]['url']=='/products/1'
            assert seen[0]['request']['previous']==['لباس آبی']
            assert {p['id'] for p in seen[0]['options']}==set(range(1,9))
            assert secret not in str(result)
            fallback = post(wardrobe,'/style',dict(question='لباس مهمانی')).json
            assert 'قانون' in fallback['mode'] and len(seen)==2
            assert all(p['url']!='/products/9' for p in fallback['items'])
        finally:
            server.shutdown()
            thread.join()


def test_account_shelf(app, wardrobe):
    c = wardrobe
    user = User(email='personal@example.com')
    user.set_password('testing-only')
    db.session.add(user)
    db.session.commit()
    assert post(c,'/login',dict(email=user.email,password='testing-only')).status_code==302
    assert checkout(c,prepare(c,db.session.get(Product,3))).status_code==302
    def shelf():
        return c.get('/products').get_data(as_text=True).partition('id="for-you"')[2].partition('</section>')[0]
    assert not shelf()
    consent(c)
    assert 'data-product="4"' in shelf() and 'data-product="3"' not in shelf()
    c.get('/products/1')
    assert 'data-product="1"' in shelf() and 'data-product="9"' not in shelf()
    consent(c,'clear')
    assert not shelf()


def test_style_response_format_and_escaping(app, wardrobe, monkeypatch):
    # The mock returns id 1. It must match the requested garment.
    item = db.session.get(Product, 1)
    item.name = item.category = 'مانتو'
    db.session.commit()
    from app.services.style import OpenAIProvider
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    monkeypatch.setattr(provider, 'chat', lambda *_: dict(answer='**مانتو** <b>آبی</b>', ids=[1]))
    wardrobe.get('/style')
    with wardrobe.session_transaction() as session:
        token = session['csrf_token']

    def submit(question, **headers):
        return wardrobe.post('/style', headers=headers, data=dict(question=question, csrf_token=token))

    for accept in ['*/*', 'application/json', 'application/json,text/html;q=0.1']:
        response = submit('مانتو', Accept=accept)
        assert response.is_json and response.json['items'][0]['url'] == '/products/1'
    for headers in [{'Accept': 'text/html'}, {'Sec-Fetch-Mode': 'navigate', 'Accept': '*/*'}]:
        response = submit('مانتو <i>خنک</i>', **headers)
        assert response.mimetype == 'text/html'
        html = response.get_data(as_text=True)
        assert '&lt;i&gt;خنک&lt;/i&gt;' in html and '<i>خنک</i>' not in html
        assert '<strong>مانتو</strong> &lt;b&gt;آبی&lt;/b&gt;' in html
    support = submit('پیگیری سفارش ۰۹۱۲۳۴۵۶۷۸۹', Accept='text/html').get_data(as_text=True)
    assert '۰۹۱۲۳۴۵۶۷۸۹' not in support and 'name="history"' not in support
    assert 'دیدن سفارش‌های من' in support
