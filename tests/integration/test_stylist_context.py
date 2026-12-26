import json
from shutil import copyfile
from urllib.parse import urlparse
import pytest

from app.extensions import db
from app.models import Product
from app.services.style import OpenAIProvider
from tests.integration.test_orders import post
from tests.integration.test_stylist24 import wardrobe

pytestmark = pytest.mark.integration


def test_same_color_photos_and_cache(app, wardrobe, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    sibling = db.session.get(Product, 2)
    sibling.stock = 0
    db.session.commit()
    for pid in (2, 3):
        copyfile('app/static/images/catalog/7-1.webp', tmp_path / f'gallery-{pid}-first.webp')
    def item():
        return post(wardrobe, '/style', dict(question='هودی سایز M')).json['items'][0]
    choice = item()
    assert choice['id'] == 1 and choice['photo'].startswith('/media/gallery-2-first.webp?v=')
    assert choice['photo'] in wardrobe.get('/style').get_data(as_text=True)
    asset = wardrobe.get(choice['photo'])
    assert asset.cache_control.max_age == 86400 and 'Set-Cookie' not in asset.headers
    assert wardrobe.get(urlparse(choice['photo']).path).cache_control.no_store
    assert wardrobe.get('/style').cache_control.no_store
    assert wardrobe.get('/media/missing.webp?v=1').cache_control.no_store
    sibling.color = 'قرمز'
    db.session.commit()
    assert item()['photo'].startswith('/outline.svg')
    copyfile('app/static/images/catalog/7-1.webp', tmp_path / 'product-1.webp')
    assert item()['photo'].startswith('/media/product-1.webp?v=')


def test_product_page_looks_resolve_photos_of_other_sizes(app, wardrobe, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    for pid in (1, 5):
        copyfile('app/static/images/catalog/7-1.webp', tmp_path / f'gallery-{pid}-first.webp')
    db.session.add(Product(name='جین', category='شلوار', color='سرمه‌ای', size='36', stock=2, price_toman=300000))
    db.session.commit()
    html = wardrobe.get('/products/2?choose=1').get_data(as_text=True)
    looks = html.split('class="looks">')[1]
    assert '/media/gallery-1-first.webp' in looks.split('</a>')[0]
    assert '/media/gallery-5-first.webp' in looks.split('href="/products/12?size=36"')[1].split('</a>')[0]


def test_measurement_help_follows_product_and_skips_provider(app, wardrobe, monkeypatch):
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    monkeypatch.setattr(provider, 'chat', lambda *_: pytest.fail('A measurement tutorial needs no model'))
    for subject, expected in [('شلوار بگ سایز ۳۶', 'فاق'), ('کفش', 'پاشنه'), ('مانتو', 'سرشانه')]:
        result = post(wardrobe, '/style', dict(question='من چطور باید سایزم رو اندازه بگیرم',
                      history=json.dumps([subject + ' — محصول — پاسخ']))).json
        assert expected in result['answer'] and 'اینچ' not in result['answer']
        assert not result['ask_occasion'] and not result['items']


def test_contextual_style_and_rejected_bags(app, wardrobe, monkeypatch):
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    calls = []

    def suggest(context, options):
        ids = {p['id'] for p in options}
        calls.append((context, ids))
        return dict(answer='شلوار راسته رو با مانتوی ساده بپوش. برای کجا می‌خوای بپوشیش؟', ids=[6])

    monkeypatch.setattr(provider, 'chat', suggest)
    db.session.add(Product(name='کیف اداری', category='کیف', color='مشکی', stock=2, price_toman=450000))
    db.session.add(Product(name='کیف مجلسی', category='کیف', color='طلایی', stock=2, price_toman=350000))
    db.session.commit()
    question = 'برای محل کار چی بپوشم؟'
    first = post(wardrobe, '/style', dict(question=question)).json
    assert first['mode'] == 'هوش مصنوعی' and first['answer'].endswith('بپوش.')
    assert not first['ask_occasion'] and first['occasion'] == 'محل کار'
    assert 12 in calls[-1][1] and not calls[-1][1].intersection({7, 8, 13})
    second = post(wardrobe, '/style', dict(question='بدون کیف پیشنهاد بده', history=json.dumps([question]))).json
    assert not second['ask_occasion'] and calls[-1][0]['occasion'] == 'محل کار'
    assert not calls[-1][1].intersection({7, 8, 12, 13})
    post(wardrobe, '/style', dict(question='برای مهمونی چی؟', occasion='محل کار'))
    assert calls[-1][0]['occasion'] == 'مهمانی' and 13 in calls[-1][1]


def test_workplace_restrictions_also_hold_offline(wardrobe):
    result = post(wardrobe, '/style', dict(question='برای سر کار چی بپوشم؟')).json
    assert result['items'] and not result['ask_occasion']
    assert all(item['id'] not in {7, 8} for item in result['items'])
    bag = post(wardrobe, '/style', dict(question='کیف برای محل کار')).json
    assert not bag['items'] and 'پیدا نکردم' in bag['answer']


def test_different_suggestion_excludes_same_color_in_another_size(app, wardrobe, monkeypatch):
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    seen = []
    def suggest(context, options):
        seen.extend(item['id'] for item in options)
        return dict(answer='پیراهن رو امتحان کن.', ids=[3])
    monkeypatch.setattr(provider, 'chat', suggest)
    turn = 'لباس می‌خوام — هودی آسمان · آبی M — این مدل رو ببین.'
    result = post(wardrobe, '/style', dict(question='یک پیشنهاد متفاوت بده', history=json.dumps([turn]))).json
    assert result['items'][0]['id'] == 3 and not {1, 2}.intersection(seen)
    assert not result['ask_occasion']
