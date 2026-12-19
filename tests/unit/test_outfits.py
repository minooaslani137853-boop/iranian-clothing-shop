import pytest
from app.models import Product
from app.services.interests import interests
from app.services.outfits import harmony, height_distance, compose
from app.services.style import provider_for, OpenAIProvider

pytestmark = pytest.mark.unit


@pytest.mark.parametrize('color,expected', [('نارنجی','مکمل'),('سفید','خنثی'),('سرمه‌ای','همرنگ'),('سبز','')])
def test_color_rules(color, expected):
    assert harmony('آبی',color) == expected
    assert harmony(color,'آبی') == expected


def test_signals_and_final_price_band():
    p = Product(id=1,category='هودی',color='آبی',price_toman=600000,discount_percent=25,
                specifications={'labels':'هدیه، ست'})
    scores = interests([['view',1],['category','هودی'],['purchase',1],['cart',1],['favorite',1]],{1:p})
    assert scores['category','هودی'] == 20
    assert scores['label','هدیه'] == scores['color','آبی'] == scores['price',0] == 19
    assert scores['price',1] == 0


def test_chart_ranges():
    assert height_distance('۱۶۵–۱۷۵',170) == 0
    assert height_distance('۱۶۵–۱۷۵',180) == 5
    assert height_distance('—',170) is None


def test_optional_provider():
    assert provider_for({}) is None
    assert provider_for({'AI_API_KEY':'  '}) is None
    from secrets import token_urlsafe
    assert isinstance(provider_for({'AI_API_KEY':token_urlsafe(), 'AI_MODEL':'test'}), OpenAIProvider)


def test_missing_bottom_never_invents_look():
    assert compose([Product(name='کت',stock=1,category='کت',is_active=True)],{}, {}) == []
