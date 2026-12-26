"""Small, local checks shared by model-backed and offline styling."""
import re

OCCASIONS = {
    'محل کار': ('محل کار', 'محیط کار', 'سر کار', 'سرکار', 'اداره', 'اداری', 'جلسه', 'شرکت', 'مصاحبه', 'دفتر کار', 'برای کار'),
    'مهمانی': ('مهمانی', 'مهمونی', 'عروسی', 'تولد', 'مجلس', 'دورهمی'),
    'سفر': ('سفر', 'مسافرت', 'ساحل'),
    'استفاده روزمره': ('روزمره', 'خرید روزانه', 'بیرون', 'کژوال'),
    'دانشگاه': ('دانشگاه', 'دانشجویی'),
    'ورزش': ('باشگاه', 'ورزش', 'پیاده روی'),
    'قرار': ('قرار', 'کافه', 'رستوران'),
    'خانه': ('خونه', 'خانه', 'منزل'),
}
GARMENTS = ('شلوارک', 'شلوار', 'مانتو', 'هودی', 'تیشرت', 'پیراهن', 'دامن', 'پالتو',
            'کفش', 'کتانی', 'بوت', 'کیف', 'روسری', 'شال', 'کت', 'تاپ', 'بلوز', 'کاپشن')
MORE = ('یک پیشنهاد متفاوت', 'بیشتر مثل همین', 'یکی دیگه', 'مدل دیگه', 'گزینه دیگه', 'یه چیز دیگه')


def occasion(text):
    text = text.replace('\u200c', ' ')
    for name, phrases in OCCASIONS.items():
        if any(phrase in text for phrase in phrases if phrase != 'برای کار') or (name == 'محل کار' and re.search(r'برای کار\b', text)):
            return name
    return ''


def garment(text):
    return next((word for word in GARMENTS if re.search(r'(?<![آ-ی])' + word, text)), '')


def measure_help(q, previous, anchor):
    if not (re.search(r'اندازه\s*بگیر|اندازه[\s‌]*گیری|متر بزن|متر کنم', q)
            or ('سایز' in q and re.search(r'چطور|چجور|چه جوری|چطوری|از کجا', q))):
        return ''
    kind = garment(q) or (garment(anchor.name + ' ' + anchor.category) if anchor else '')
    if not kind:
        kind = next((garment(text) for text in reversed(previous) if garment(text)), '')
    if kind in ('شلوار', 'شلوارک', 'دامن') or 'دور کمر' in q or 'دور باسن' in q:
        length = '' if kind == 'دامن' else '\nبرای قد شلوار، از درز فاق تا دمپای شلواری که اندازه‌ته رو بگیر.'
        return ('متر رو بدون کشیدن، دور جایی که کمر لباس قرار می‌گیره بگیر. '
                'دور باسن رو از پهن‌ترین قسمت اندازه بگیر.' + length +
                '\nعددها رو به سانتی‌متر با جدول همون مدل مقایسه کن. شمارهٔ سایز، اندازهٔ دور کمر نیست.')
    if kind in ('کفش', 'کتانی', 'بوت') or 'طول پا' in q:
        return ('روی کاغذ بایست و پاشنه و نوک بلندترین انگشتت رو علامت بزن. '
                'فاصله رو برای هر دو پا به سانتی‌متر بگیر و عدد بزرگ‌تر رو با جدول همون کفش مقایسه کن.')
    if kind in ('مانتو', 'هودی', 'تیشرت', 'پیراهن', 'پالتو', 'بلوز', 'تاپ', 'کت', 'کاپشن') or 'دور سینه' in q:
        return ('متر رو صاف و بدون فشار دور پهن‌ترین قسمت سینه بگیر. روی لباسی که اندازه‌ته، '
                'فاصلهٔ دو درز سرشانه و قد از سرشانه تا لبهٔ پایین رو اندازه بگیر. با جدول همون مدل مقایسه کن.')
    return ('متر رو صاف و بدون فشار روی لباس نازک بگیر. برای شلوار دور کمر و باسن، '
            'برای بالاتنه دور سینه و برای کفش طول پا رو به سانتی‌متر با جدول محصول مقایسه کن.')


def describe(p):
    specs = p.specifications or {}
    return ' '.join(str(v) for v in (p.name, p.category, p.description, specs.get('labels', ''),
                     specs.get('features', ''), specs.get('material', ''), specs.get('fit', ''))).replace('\u200c', ' ')


def workplace(p):
    """Only include a bag if the catalogue gives evidence it works in an office."""
    details = describe(p)
    if any(w in details for w in ('ساحلی', 'مجلسی', 'پولک', 'اکلیل', 'مینی بگ', 'دیسکو', 'کلاچ',
                                   'شب نشینی', 'کیف شب', 'حصیری', 'کیف کمری', 'ورزشی', 'باشگاه', 'فانتزی',
                                   'دمپایی', 'روفرشی', 'خواب', 'شلوارک', 'کوتاه مجلسی', 'نیم تنه',
                                   'کراپ', 'زاپ دار', 'پاره', 'کلاه', 'هودی', 'راحتی منزل')):
        return False
    if 'کیف' in p.name + p.category or 'کوله' in p.name + p.category:
        return any(w in details for w in ('اداری', 'لپ تاپ', 'لپتاپ', 'اسناد', 'ساختارمند', 'محل کار', 'کیف کار', 'مدارک'))
    return True


def prioritize(pool, where, prompt, pictured):
    """Preserve existing sales ranking for ties. Never let many sizes bury other models."""
    tokens = set(prompt.split()) - {'برای', 'میخوام', 'یه', 'بده', 'استایل', 'پیشنهاد', 'یک', 'ست'}
    def priority(p):
        words = set(describe(p).split())
        work = where == 'محل کار' and bool(words & {'اداری', 'رسمی', 'راسته', 'ساده', 'کلاسیک', 'پارچه', 'کت', 'مانتو'})
        return (len(words & tokens), work, bool(pictured(p)))

    ordered = sorted(pool, key=priority, reverse=True)
    first, rest, seen = [], [], set()
    for p in ordered:
        key = (p.model_key, p.color)
        (rest if key in seen else first).append(p)
        seen.add(key)
    return first + rest
