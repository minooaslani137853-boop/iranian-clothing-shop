"""Non-destructive demo inventory. One stable key per model and category."""
from app.extensions import db
from app.models import Category, Product, SeedEntry
from app.services.sizes import split_sizes
from app.services.catalog import FAMILIES, ordered, register_existing

MODELS = 'ترمه آوا دیبا یارا باران نارنج سارینا مهتاب لاله سایه نسترن صدف شمیم مرجان رها بهار آبان دریا نیلوفر اطلسی'.split()
COLORS = [
    'زیتونی سرمه‌ای آجری کرم گلبهی نسکافه‌ای شیری آبی سبز کرم آلبالویی آبی بژ عسلی سرمه‌ای صورتی زیتونی کرم آجری طوسی',
    'زیتونی سرمه‌ای فندقی کرم گلبهی قهوه‌ای بژ آبی زیتونی عسلی صورتی مشکی کنفی سرمه‌ای سبز کرم فندقی آبی رزگلد زرشکی',
    'کرم سرمه‌ای آجری سبز صورتی سرمه‌ای کرم زیتونی شیری نارنجی گلبهی سبز سفید سرمه‌ای کرم سفید زیتونی آجری آبی سبز',
    'کرم سرمه‌ای آجری گلبهی سبز آبی صورتی کرم سبز نارنجی آبی زیتونی سرمه‌ای صورتی آجری آبی سبز سفید زرشکی یاسی',
    'زیتونی سرمه‌ای فندقی کرم گلبهی شیری بژ آبی زیتونی عسلی سرمه‌ای صورتی کنفی فندقی سبز کرم سبز صورتی سرمه‌ای آجری',
    'سبز مرواریدی سرمه‌ای نارنجی صورتی زرشکی فیروزه‌ای عسلی زیتونی شیری کرم صورتی مشکی قهوه‌ای سبز طلایی آبی مرجانی مرواریدی زیتونی',
    'کرم سرمه‌ای سبز آجری گلبهی بژ شیری زرشکی طوسی زیتونی آبی قهوه‌ای کرم سرمه‌ای صورتی سبز شیری آجری آبی بژ',
    'سبز سرمه‌ای آجری کرم گلبهی نسکافه‌ای آبی زیتونی دودی بژ کرم زرشکی سبز سرمه‌ای آجری آبی صورتی کرم زیتونی سرمه‌ای',
    'سبز سرمه‌ای کرم آجری گلبهی کرم آبی سفید زیتونی سرمه‌ای بژ سبز صورتی طوسی خردلی آبی شیری زیتونی آسمانی بژ',
    'سبز سرمه‌ای آجری کرم صورتی خاکی کرم آبی سبز سرمه‌ای آجری شیری زیتونی فندقی طوسی سرمه‌ای گلبهی بژ آبی زیتونی',
    'سبز سرمه‌ای آجری کرم صورتی دودی آبی بژ بنفش زیتونی شیری خردلی فیروزه‌ای گلبهی طوسی قهوه‌ای یاسی فندقی سبز نفتی',
    'زیتونی سرمه‌ای آجری کرم گلبهی خاکی طوسی سبز زرشکی بژ آبی شتری شیری زیتونی آجری صورتی دودی سرمه‌ای نسکافه‌ای کرم',
]
ACCENTS = ['#814335', '#455c44', '#653e70', '#385275']


def seed():
    register_existing()
    rows = ordered()
    known = {c.name: c for c in rows}
    assigned = {c.family for c in rows}
    for i, (name, _, sizes, *_) in enumerate(FAMILIES):
        if i in assigned:
            continue
        row = known.get(name)
        if row is None:
            row = Category(name=name, position=len(rows), color=ACCENTS[i % 4], icon=name)
            rows.append(row)
            db.session.add(row)
        row.family = i
        if not row.catalog_key:
            row.sizes = sizes
    db.session.flush()
    existing = {key for key, in db.session.query(SeedEntry.key)}
    added = 0
    for c in rows:
        if c.catalog_key and c.family is None:
            continue  # No sample inventory for department roots or new empty categories.
        i = c.family
        if i is None:
            i = next((k for k, f in enumerate(FAMILIES) if f[0] in c.name or f[0] == c.icon), 8)
        family, label, _, price, detail, _ = FAMILIES[i]
        if c.family is None:
            label = c.name
            detail = 'برای هماهنگی بیشتر، این مدل را کنار رنگ‌های خنثی امتحان کنید.'
        sizes = split_sizes(c.sizes)
        for j, model in enumerate(MODELS):
            key = f'{c.id}/{j}'
            if key in existing:
                continue
            color = COLORS[i].split()[j]
            size = sizes[j % len(sizes)].strip()
            product = Product(
                category=c.name, name=f'{label} مدل {model}',
                description=f'مدل {model} به رنگ {color}، اندازهٔ {size}. {detail}',
                color=color, size=size, stock=4+(j*7+i*3)%29,
                image_path=f'images/catalog/{i}-{j}.webp',
                price_toman=(price + (j*13 % 23)*max(2, price//50))*1000)
            db.session.add(product)
            db.session.flush()
            db.session.add(SeedEntry(key=key, product_id=product.id))
            added += 1
    db.session.commit()
    return added
