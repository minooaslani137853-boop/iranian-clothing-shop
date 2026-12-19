"""One sellable row per size and colour. Keep stock totals across upgrades."""
import re

from app.extensions import db
from app.models import CartItem, Category, Product
from app.services.catalog import FREE

STANDARD = ('S', 'M', 'L', 'XL', 'XXL')
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def split_sizes(raw):
    value = raw.upper().translate(DIGITS).replace('ي', 'ی')
    value = re.sub(r'فری[\s‌-]*سایز|\bFREE(?:[ -]*SIZE)?\b', FREE, value)
    value = re.sub(r'(?<![آ-ی])و(?![آ-ی])', ' ', value)
    return list(dict.fromkeys(s for s in re.split(r'[.,،/\s–—‐‑-]+', value) if s))


def single_size(raw):
    sizes = split_sizes(raw)
    if len(sizes) != 1 or len(raw) > 100:
        raise ValueError('در هر ردیف فقط یک سایز انتخاب کنید.')
    return sizes[0]


def migrate_sizes():
    for category in Category.query.all():
        category.sizes = ','.join(split_sizes(category.sizes))
    existing = {}
    pending = []
    for product in Product.query.order_by(Product.id):
        sizes = split_sizes(product.size)
        key = (*product.model_key, product.color, product.is_active)
        if len(sizes) > 1:
            pending.append((key, product, sizes))
        elif sizes:
            product.size = sizes[0]
            existing[key, product.size] = product

    for key, product, sizes in pending:
        # A legacy cart did not record which of these sizes the buyer wanted.
        CartItem.query.filter_by(product_id=product.id).update({'needs_size': True})
        amount, remainder = divmod(product.stock, len(sizes))
        product.stock = 0
        first = next((s for s in sizes if (key, s) not in existing), None)
        product.size = first or sizes[0]
        if first:
            existing[key, first] = product
        else:
            # Keep the referenced ID for historical orders.
            product.is_active = False
        for index, size in enumerate(sizes):
            if (key, size) not in existing:
                row = Product(name=product.name, category=product.category, gender=product.gender,
                              description=product.description, price_toman=product.price_toman,
                              discount_percent=product.discount_percent, specifications=product.specifications,
                              extra_categories=list(product.extra_categories),
                              color=product.color, size=size, stock=0, is_active=product.is_active)
                db.session.add(row)
                existing[key, size] = row
            existing[key, size].stock += amount + int(index < remainder)
    return len(pending)


def size_options(variants, color):
    """Show missing combinations as unavailable for the current colour."""
    sequence = ('XXS', 'XS', *STANDARD, 'XXXL', '4XL')
    def rank(size):
        if size in sequence:
            return 0, sequence.index(size)
        if size.isdecimal():
            return 1, int(size)
        return 2, size
    options = dict.fromkeys(sorted({p.size for p in variants}, key=rank))
    for row in variants:
        if row.color == color and (not options[row.size] or row.stock):
            options[row.size] = row
    return options


def persian(value):
    return str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
