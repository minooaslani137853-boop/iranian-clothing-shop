"""Catalog defaults, silhouettes and storefront visibility."""
from app.extensions import db
from app.models import Category, Product

FREE = 'فری‌سایز'
WEAR = 'M,L,S,XL,XXL'
# The position is the stable image family identifier.
FAMILIES = [
    ('کلاه', 'کلاه بافت', FREE, 245, 'لبهٔ برگشته و بافت کشی، گوش‌ها را در هوای سرد گرم نگه می‌دارد.', 'M4 15V12a8 8 0 0 1 16 0v3M3 15h18v5H3zM9 15Q8 7 12 4q4 3 3 11'),
    ('کمربند', 'کمربند سگک‌دار', '95,100,105,110,115', 480, 'طول بر حسب سانتی‌متر است. برای انتخاب دقیق، فاصلهٔ سگک تا سوراخ پرکاربرد را اندازه بگیرید.', 'M2 9h7m6 0h7v6h-7m-6 0H2zM9 7h6v10H9zM12 12h4'),
    ('جوراب', 'جوراب طرح‌دار', FREE, 89, 'پنجهٔ نرم و ساق کشی برای استفادهٔ روزمره با کتانی و کفش راحتی.', 'M11 3h8v12l-9 6a4 4 0 0 1-5-6l6-4zM11 7h8M14 18q-1-5 5-5'),
    ('شال و روسری', 'روسری چاپی', '90×90,110×110,120×120,140×140', 390, 'روسری مربع با لبه‌دوزی ظریف، مناسب گره آزاد روی مانتوی ساده. ابعاد به سانتی‌متر است.', 'M2 6l10-3 10 3-10 15zM2 6l10 6 10-6'),
    ('کیف', 'کیف دستی', 'متوسط,کوچک,بزرگ', 990, 'دستهٔ مقاوم و محفظهٔ داخلی برای همراه داشتن کلید، موبایل و کیف پول.', 'M5 8h14l2 13H3zM9 11V6a3 3 0 0 1 6 0v5'),
    ('اکسسوری', 'دستبند مهره‌ای', '18,16,17,19,20', 185, 'مهره‌های صیقلی برای ترکیب با ساعت و النگو. اندازه بر حسب سانتی‌متر دور مچ است.', 'M4 12a8 8 0 1 1 16 0 8 8 0 1 1-16 0M9 20l3-3 3 3-3 3z'),
    ('ست زمستانی', 'ست زمستانی کلاه و شال', FREE, 670, 'بافت هماهنگ کلاه و شال گردن، همراهی گرم برای پالتوی روزهای زمستان.', 'M7 3h10v6H7zM9 9v12h4V9m1 0 3 10 4-1-4-9'),
    ('مانتو', 'مانتو بلند', WEAR, 1250, 'برش آزاد و افت نرم برای پوشیدن روی شومیز و شلوار راسته.', 'M9 3h6l5 4 2 9-4 1-2-7 2 11H6l2-11-2 7-4-1 2-9zM9 3l3 6 3-6M12 9v12'),
    ('پیراهن', 'پیراهن دکمه‌دار', WEAR, 830, 'یقهٔ کلاسیک و دکمه‌های هم‌رنگ، مناسب استایل اداری زیر کت.', 'M9 3h6l6 4-2 5-3-1v10H8V11l-3 1-2-5zM9 3l3 5 3-5M12 8v13'),
    ('شلوار', 'شلوار روزمره', '40,38,42,44,46', 940, 'کمر استاندارد و فرم راحت برای نشستن طولانی و پیاده‌روی شهری.', 'M6 3h12l2 18h-6l-2-11-2 11H4zM6 7h12'),
    ('تیشرت', 'تیشرت یقه‌گرد', WEAR, 345, 'پارچهٔ پنبه‌ای سبک و خنک، مناسب استفادهٔ تکی در تابستان یا زیر کت.', 'M9 3q3 6 6 0l7 5-3 4-3-2v11H8V10l-3 2-3-4z'),
    ('پالتو', 'پالتو زمستانی', WEAR, 2150, 'آستر نرم و پارچهٔ گرم برای پوشیدن روی بافت در روزهای سرد.', 'M8 3h8l5 4v10h-4v4H7v-4H3V7zM8 3l6 9v9m2-18-4 6'),
]
ICONS = {name: path for name, *_, path in FAMILIES}
ICONS.update({
    'زنانه': 'M9 3h6l2 5-2 4 5 9H4l5-9-2-4zM9 12h6',
    'مردانه': 'M8 3h8l5 4-3 5-2-1v10H8V11l-2 1-3-5zM8 3l4 5 4-5M12 8v13',
    'تاپ': 'M7 3h3q2 6 4 0h3v6l2 2-1 10H6L5 11l2-2z',
    'تی‌شرت': ICONS['تیشرت'],
    'بلوز': 'M8 4h8l5 4v10h-4V9l1 12H6L7 9v9H3V8zM8 4q4 6 8 0',
    'هودی و سوییشرت': 'M8 7Q8 1 12 2q4-1 4 5l5 3v9h-4v3H7v-3H3v-9zM8 7l4 3 4-3M8 19l2-4h4l2 4z',
    'ژاکت و کت': 'M9 3h6l6 4v13h-4V9v12H7V9v11H3V7zM9 3l3 9 3-9M12 12v9',
    'شلوار جین': 'M6 3h12l2 18h-6l-2-10-2 10H4zM6 6h12M6 10q4 0 4-4M18 10q-4 0-4-4M12 6v4',
    'دامن': 'M8 4h8l5 16H3zM7 8h10M11 8 9 20M13 8l2 12',
    'لباس ورزشی': 'M9 3h6l6 4-2 5-3-1v10H8V11l-3 1-2-5zM9 3l3 4 3-4M9 17l6-6M9 20l6-6',
    'لباس راحتی': 'M8 4h8l5 4-2 4-2-1v9H7v-9l-2 1-2-4zM9 4l3 5 3-5M12 9v11M14 12h2v3h-2z',
    'کفش': 'M3 8h4l3 3 4-4 3 5 5 3v4H2zM2 16h20M12 10l2 2M15 9l2 2',
})
ICONS['عمومی'] = 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z'


def ordered():
    return Category.query.order_by(Category.position, Category.id).all()


def hidden(rows=None):
    rows = ordered() if rows is None else rows
    disabled = {c.id for c in rows if not c.active}
    return {c.name for c in rows if c.id in disabled or
            (c.parent_ids and c.parent_ids <= disabled)}


def visible(product):
    return product.is_active and product.category not in hidden()


def register_existing():
    known = {c.name for c in ordered()}
    for name, in db.session.query(Product.category).distinct().all():
        if name and name not in known:
            db.session.add(Category(name=name, position=len(known), icon=name if name in ICONS else 'عمومی'))
            known.add(name)
    db.session.flush()
