"""Count matching colour cards once even when several sizes qualify."""
from collections import defaultdict

from app.extensions import db
from app.models import CustomerOrder, OrderItem
from app.services.options import parts, split_blend, BLEND
from app.services.editorial import color_posts

FACETS = {'gender': 'مناسب برای', 'size': 'سایز', 'color': 'رنگ', 'material': 'جنس',
          'collar': 'مدل یقه', 'sleeve': 'آستین', 'season': 'فصل', 'fit': 'فیت لباس',
          'available': 'فقط موجودها', 'sale': 'فقط تخفیف‌دار'}


def filter_cards(rows, specs, filters, bounds, lists=None):
    counts = {key: defaultdict(set) for key in FACETS}
    matches = []
    for row in rows:
        values = {k: specs[row.id].get(k, '') for k in FACETS}
        values.update(size=row.size, color=row.color, gender=row.gender,
                      available='1' if row.stock else '', sale='1' if row.discount_percent else '')
        blend = lists['material'].blend if lists else BLEND
        values['material'], _ = split_blend(values['material'], blend)
        terms = {key: parts(key, value) for key, value in values.items()}
        failed = {k for k in FACETS if filters[k] and filters[k] not in terms[k]}
        inside = bounds.get('min_price', 0) <= row.final_price <= bounds.get('max_price', 2**63-1)
        if inside and not failed:
            matches.append(row)
        for key, choices in terms.items():
            for value in choices:
                cards = counts[key][value]
                if inside and not failed - {key}:
                    cards.add((row.model_key, row.color))
    ordered = {}
    for key, options in counts.items():
        preferred = lists[key].choices if lists and key in lists else []
        names = [v for v in preferred if v in options] + sorted(options.keys() - set(preferred))
        ordered[key] = {v: len(options[v]) for v in names}
    return matches, ordered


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
