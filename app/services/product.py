"""Presentation rules for complete size ranges and catalogue recommendations."""
from app.services.catalog import FREE
from app.services.editorial import color_posts, details
from app.services.sizes import STANDARD, single_size, size_options
from app.services.style import suggestions

CLOTHING = ('XXS', 'XS', *STANDARD)
NUMERIC = tuple(map(str, range(36, 47)))
MEASUREMENTS = ('قد', 'دور سینه', 'دور کمر', 'دور باسن', 'طول پا')


def size_range(category):
    if any(word in category for word in ('کفش', 'کتانی', 'شلوار', 'بوت', 'صندل')):
        return NUMERIC
    if any(word in category for word in ('اکسسوری', 'کمربند', 'جوراب', 'شال', 'روسری',
                                         'کلاه', 'کیف', 'زیورآلات', 'دستبند')):
        return (FREE,)
    return CLOTHING


def product_options(variants, product, defaults=None):
    actual = size_options(variants, product.color)
    # A legacy item without a size remains purchasable as a single size.
    if list(actual) == ['']:
        return actual
    return dict.fromkeys(defaults or size_range(product.category)) | actual


def read_chart(form):
    sizes = form.getlist('chart_size')
    columns = [form.getlist(f'measure_{i}') for i in range(len(MEASUREMENTS))]
    if len(sizes) > 60 or any(len(column) != len(sizes) for column in columns):
        raise ValueError('ساختار جدول سایز معتبر نیست.')
    chart = {}
    for raw, *values in zip(sizes, *columns):
        values = [value.strip() for value in values]
        if not any(values):
            continue
        key = single_size(raw.strip())
        if key in chart or any(len(v) > 24 for v in values):
            raise ValueError('هر سایز را یک بار و هر اندازه را حداکثر در ۲۴ نویسه بنویسید.')
        chart[key] = values
    return chart


def chart_rows(category, sizes):
    chart = category.size_chart if category else {}
    names = dict.fromkeys([*sizes, *chart])
    return {name: chart.get(name, [''] * len(MEASUREMENTS)) for name in names}


def item_info(product):
    if not product:
        return {}
    # Keep reading uploaded legacy metadata, including on installations
    # where media storage is mounted separately from the SQLite file.
    return details(product.id) | product.specifications


def related(product, catalog):
    """Offer real collections and complementary in-stock pieces only."""
    matches = [p for p in catalog if p.stock and p.model_key != product.model_key
               and (not product.gender or not p.gender or 'یونیسکس' in (product.gender, p.gender)
                    or p.gender == product.gender)]
    peers = color_posts(p for p in matches if p.category == product.category)
    other = [p for p in matches if p.category and p.category != product.category]
    partners = ('پیراهن', 'تیشرت', 'کفش') if 'شلوار' in product.category else ('شلوار', 'کیف', 'کفش')
    other.sort(key=lambda p: p.category not in partners)
    by_category = {}
    for p in other:
        by_category.setdefault(p.category, []).append(p)
    # Ask the same local style engine as /style, without sending browsing
    # information to a provider. Prefer one piece per category.
    picks = [suggestions(product.color, None, items, None)[2][0]
             for items in list(by_category.values())[:3]]
    collections = list(dict.fromkeys([p.category for p in peers[:1] + picks if p.category]))
    return peers[:4], picks, collections
