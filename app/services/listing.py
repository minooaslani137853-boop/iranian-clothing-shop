"""Count matching colour cards once even when several sizes qualify."""
from collections import defaultdict

from app.extensions import db
from app.models import CustomerOrder, OrderItem
from app.services.editorial import color_posts

FACETS = {'gender': 'مناسب برای', 'size': 'سایز', 'color': 'رنگ', 'material': 'جنس',
          'collar': 'مدل یقه', 'sleeve': 'آستین', 'season': 'فصل', 'fit': 'فیت لباس',
          'available': 'فقط موجودها', 'sale': 'فقط تخفیف‌دار'}


def filter_cards(rows, specs, filters, bounds):
    counts = {key: defaultdict(set) for key in FACETS}
    matches = []
    for row in rows:
        values = {k: specs[row.id].get(k, '') for k in FACETS}
        values.update(size=row.size, color=row.color, gender=row.gender,
                      available='1' if row.stock else '', sale='1' if row.discount_percent else '')
        failed = {k for k in FACETS if filters[k] and filters[k] != values[k]}
        inside = bounds.get('min_price', 0) <= row.final_price <= bounds.get('max_price', 2**63-1)
        if inside and not failed:
            matches.append(row)
        for key, value in values.items():
            if value:
                cards = counts[key][value]
                if inside and not failed - {key}:
                    cards.add((row.model_key, row.color))
    return matches, {k: {v: len(ids) for v, ids in sorted(options.items())}
                     for k, options in counts.items()}


def rank(rows, sort):
    scores = defaultdict(int)
    if sort == 'best':
        sales = (db.session.query(OrderItem.product_id, db.func.sum(OrderItem.quantity))
                 .join(CustomerOrder).filter(CustomerOrder.status.in_(
                     ['paid', 'processing', 'shipped', 'delivered'])).group_by(OrderItem.product_id))
        sold = dict(sales.all())
        for row in rows:
            scores[row.model_key, row.color] += sold.get(row.id, 0)
    if sort == 'new':
        rows = sorted(rows, key=lambda p: -p.id)
    cards = color_posts(rows)
    keys = {'best': lambda p: -scores[p.model_key, p.color],
            'low': lambda p: p.final_price, 'high': lambda p: -p.final_price,
            'special': lambda p: (not p.stock, -p.discount_percent)}
    return sorted(cards, key=keys[sort]) if sort in keys else cards
