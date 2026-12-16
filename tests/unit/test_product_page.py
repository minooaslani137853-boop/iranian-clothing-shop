import pytest
from werkzeug.datastructures import MultiDict

from app.models import Product
from app.services.product import product_options, read_chart, size_range

pytestmark = pytest.mark.unit


@pytest.mark.parametrize('price,percent,final', [
    (1000000, 40, 600000), (301, 20, 241), (850000, 0, 850000), (850000, 100, 0),
])
def test_whole_toman_discount(price, percent, final):
    assert Product(price_toman=price, discount_percent=percent).final_price == final


@pytest.mark.parametrize('category,expected', [
    ('پیراهن', ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL']),
    ('شلوار جین', list(map(str, range(36, 47)))),
    ('کفش', list(map(str, range(36, 47)))), ('اکسسوری', ['فری‌سایز']),
])
def test_range_without_inventing_stock(category, expected):
    assert list(size_range(category)) == expected
    p = Product(category=category, color='قرمز', size=expected[-1], stock=3)
    other = Product(category=category, color='آبی', size='XXXL', stock=8)
    options = product_options([p, other], p)
    assert list(options) == [*expected, 'XXXL']
    assert [row for row in options.values() if row] == [p]


def test_chart_normalization_and_duplicates():
    form = MultiDict([('chart_size','۳۸'), *(('measure_'+str(i), ' ۸۰ ') for i in range(5))])
    assert read_chart(form) == {'38': ['۸۰'] * 5}
    form.update(form.copy())
    with pytest.raises(ValueError):
        read_chart(form)
    form.poplist('measure_1')
    with pytest.raises(ValueError):
        read_chart(form)
