import json

import pytest

from app.extensions import db
from app.models import Product
from app.services.style import OpenAIProvider
from tests.integration.test_orders import post

pytestmark = pytest.mark.integration
PROMPT = 'من سایز کمرم 36هست چه شلواری بخرم'


@pytest.fixture
def shop(app):
    for name, category, gender, size, color in [
        ('شلوار راسته', 'شلوار', 'زنانه', '۳۶', 'آبی'),
        ('شلوار راسته', 'شلوار', 'مردانه', '36', 'آبی'),
        ('شلوار راسته', 'شلوار', 'زنانه', 'L', 'آبی'),
        ('تاپ', 'تاپ', 'زنانه', '36', 'صورتی'),
        ('شلوار بگ', 'شلوار', 'زنانه', '38', 'مشکی'),
        ('هودی', 'هودی', 'زنانه', 'M', 'سفید'),
        ('شلوارک', 'شلوارک', 'زنانه', '36', 'قرمز'),
    ]:
        db.session.add(Product(name=name, category=category, gender=gender, size=size, color=color,
                               stock=1, price_toman=450000))
    db.session.commit()
    return app.test_client()


def ask(client, question, state=None, **data):
    if state is not None:
        data['selection'] = json.dumps(state['selection'])
    return post(client, '/style', dict(question=question, **data)).json


def ids(result):
    return [p['id'] for p in result['items']]


def test_short_reply_is_a_filter_not_a_new_request(shop):
    first = ask(shop, PROMPT)
    assert 'شلوار زنانه' in first['answer'] and not first['items']
    assert first['choices'] == ['زنانه', 'مردانه', 'فرقی نداره']
    assert first['selection']['size'] == '36' and not first['ask_occasion']
    girls = ask(shop, 'ددخترونه میخوام', first)
    assert ids(girls) == [1] and not girls.get('choices') and not girls['ask_occasion']
    boys = ask(shop, 'نه، پسرونه', girls)
    assert ids(boys) == [2]
    either = ask(shop, 'فرقی نداره', boys)
    assert set(ids(either)) == {1, 2}
    assert ids(ask(shop, 'دخترونه می‌خوام', history=json.dumps([PROMPT + ' —  — شلوار دخترونه یا پسرونه؟']))) == [1]


def test_change_item_and_size_without_transferring_trouser_measurements(shop):
    first = ask(shop, 'شلوار دخترونه سایز ۳۶')
    assert ids(first) == [1] and not first.get('choices')
    second = ask(shop, 'سایز ۳۸', first)
    assert ids(second) == [5]
    assert ids(ask(shop, 'مشکی', second)) == [5]
    hoodie = ask(shop, 'حالا هودی میخوام', second)
    assert ids(hoodie) == [6] and not hoodie['selection']['size']
    assert ids(ask(shop, 'زنانه', first)) == [1]
    assert ids(ask(shop, 'مردانه', first)) == [2]
    assert ids(ask(shop, 'L', first)) == [3]
    assert not ids(ask(shop, 'شلوار پسرونه سایز ۳۸'))
    assert not ids(ask(shop, 'شلوار دخترونه سایز ۳۷'))
    assert ids(ask(shop, 'شلوار بگ مشکی دخترونه')) == [5]


def test_model_sees_only_matching_stock_and_no_product_numbers(app, shop, monkeypatch):
    provider = OpenAIProvider('test-only', 'test')
    app.config['AI_PROVIDER'] = provider
    calls = []

    def respond(context, options):
        calls.append((context, options))
        return dict(answer='شلوار راسته (شناسه ۱) رو ببین. شلوار راسته (شناسه ۱) رو ببین.', ids=[1])

    monkeypatch.setattr(provider, 'chat', respond)
    first = ask(shop, PROMPT)
    assert not calls
    result = ask(shop, 'دخترونه میخوام', first)
    assert ids(result) == [1] and result['mode'] == 'هوش مصنوعی'
    assert 'شناسه' not in result['answer'] and result['answer'].count('راسته') == 1
    assert calls[0][0]['explicit_size'] == '36'
    assert calls[0][0]['selection']['gender'] == 'زنانه'
    assert [row['id'] for row in calls[0][1]] == [1]
    monkeypatch.setattr(provider, 'chat', lambda *_: dict(answer='تاپ صورتی', ids=[4]))
    rejected = ask(shop, 'دخترونه', first)
    assert ids(rejected) == [1] and 'صورتی' not in rejected['answer']


def test_invalid_state_does_not_override_stock_or_leak_data(shop):
    result = ask(shop, 'شلوار دخترونه سایز 36', selection='{"kind":"تاپ","size":[]}')
    assert ids(result) == [1]
    assert not ask(shop, 'پیگیری سفارش', result)['selection']


def test_direct_catalog_words_and_short_size(shop):
    first = ask(shop, 'شلوار ۳۶')
    assert first['choices'] == ['زنانه', 'مردانه', 'فرقی نداره']
    assert ids(ask(shop, 'زنانه', first)) == [1]
    assert ids(ask(shop, 'شلوار مردانه ۳۶')) == [2]
    assert ids(ask(shop, 'شلوار زنانه ۳۶ می‌خوام')) == [1]
    blue = ask(shop, 'شلوار زنونه آبی')
    assert blue['selection']['color'] == 'آبی'
    neutral = ask(shop, 'رنگش فرقی نداره', blue)
    assert neutral['selection']['gender'] == 'زنانه' and not neutral['selection']['color']
    assert 5 in ids(neutral) and 2 not in ids(neutral)
    assert not ask(shop, 'شلوار زنانه سایز ۳۶ اینچ')['selection']['size']
