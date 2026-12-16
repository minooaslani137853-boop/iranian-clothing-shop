import pytest

from app.models import Product
from app.services.listing import FACETS, filter_cards, rank

pytestmark = pytest.mark.unit


def test_counts_group_sizes_and_exclude_own_constraint():
    rows = [Product(id=i, name='کت', color=color, size=size, price_toman=100,
                    discount_percent=20, stock=stock) for i,(color,size,stock) in enumerate(
                        [('آبی','S',1),('آبی','M',2),('قرمز','M',0)])]
    filters = dict.fromkeys(FACETS,'')
    filters.update(color='آبی', material='نخ', collar='گرد', sleeve='بلند', sale='1')
    specs = {p.id: dict(material='نخ', collar='گرد', sleeve='بلند') for p in rows}
    result, counts = filter_cards(rows,specs,filters,dict(max_price=80))
    assert result == rows[:2]
    assert counts['color'] == {'آبی':1,'قرمز':1}
    assert counts['size'] == {'S':1,'M':1}
    assert counts['available'] == {'1':1}
    assert not filter_cards(rows,specs,filters,dict(min_price=81))[0]


@pytest.mark.parametrize('sort,first',[('low',2),('high',1),('special',2),('new',3)])
def test_order_by_final_price_or_recency(sort,first):
    rows = [Product(id=i,name=str(i),price_toman=price,discount_percent=discount,stock=1)
            for i,price,discount in [(1,100,0),(2,150,50),(3,90,0)]]
    assert rank(rows,sort)[0].id == first
