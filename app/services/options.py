"""Editable product vocabulary. Product values remain readable by older clients."""
import re

from app.extensions import db
from app.models import Product, SpecificationList
from app.services.product import item_info
from app.services.sizes import DIGITS, FREE, STANDARD

DEFAULTS = {
    'season': ['بهار', 'تابستان', 'پاییز', 'زمستان', 'چهارفصل'],
    'fit': ['ریلکس', 'اورسایز', 'استاندارد (اسلیم)', 'کراپ', 'فیت بدن'],
    'collar': ['گرد', 'هفت', 'دکمه‌دار', 'کلاه‌دار', 'ایستاده', 'چهارگوش', 'یقه‌دار'],
    'sleeve': ['بلند', 'سه‌ربع', 'کوتاه', 'حلقه‌ای (بدون آستین)', 'لانگ‌پیکر'],
    'material': ['نخ ۱۰۰٪', 'پلی‌استر', 'پشم', 'کتان', 'ژاکارد', 'جین', 'ساتن',
                 'اکریلیک', 'پنبه', 'ترکیبی'],
    'wash': ['شستشو با دست', 'ماشین ۳۰ درجه', 'ماشین ۴۰ درجه', 'فقط خشکشویی', 'شستشو جداگانه', 'شست‌وشوی ملایم'],
    'iron': ['اتو ندارد', 'اتو کم (۱۱۰ درجه)', 'اتو متوسط (۱۵۰ درجه)', 'اتو داغ (۲۰۰ درجه)', 'اتو بخار'],
    'dry': ['پهن کردن', 'آویز', 'خشک‌کن ماشین (دمای پایین)', 'خشک‌کن ممنوع'],
    'bleach': ['مجاز است', 'غیرمجاز است', 'فقط بدون کلر'],
    'labels': ['جدید', 'پرفروش', 'تخفیف ویژه', '۱۰۰٪ نخ', 'ست', 'هدیه'],
    'model_size': ['XXS', 'XS', *STANDARD, 'XXXL', '4XL', FREE, *map(str, range(32, 55))],
    'model': ['سری روزمره', 'سری رسمی', 'سری ورزشی'],
    'features': ['جیب‌دار', 'آستردار', 'کمر کشی', 'دکمه‌دار', 'زیپ‌دار'],
    'guide': ['سایز معمول خود را انتخاب کنید.', 'اندازه‌ها را با جدول سایز مقایسه کنید.'],
}
MULTI = {'season': '، ', 'labels': '، ', 'features': '\n'}
OTHER = '__other__'
ALIASES = {
    'fit': {'آزاد': 'ریلکس', 'اسلیم': 'استاندارد (اسلیم)', 'استاندارد': 'استاندارد (اسلیم)'},
    'material': {'۱۰۰٪ نخ': 'نخ ۱۰۰٪', 'تمام نخ': 'نخ ۱۰۰٪'},
    'wash': {'شست‌وشوی دستی': 'شستشو با دست', 'دستی': 'شستشو با دست',
             'ماشین لباسشویی ۳۰ درجه': 'ماشین ۳۰ درجه', 'ماشین لباسشویی ۴۰ درجه': 'ماشین ۴۰ درجه'},
    'sleeve': {'بدون آستین': 'حلقه‌ای (بدون آستین)', 'حلقه‌ای': 'حلقه‌ای (بدون آستین)'},
    'iron': {'بدون اتو': 'اتو ندارد'},
    'bleach': {'ممنوع': 'غیرمجاز است', 'مجاز': 'مجاز است'},
}
BLEND = 'ترکیبی'


def vocabulary():
    lists = {row.field: row for row in SpecificationList.query.all()}
    for key, choices in DEFAULTS.items():
        if key not in lists:
            lists[key] = SpecificationList(field=key, choices=choices.copy(),
                                           blend=BLEND if key == 'material' else '', revision=0)
    return {key: lists[key] for key in DEFAULTS}


def parts(key, value):
    if key == 'features':
        return value.splitlines()
    if key in MULTI:
        return [s.strip() for s in re.split('[,،]', value) if s.strip()]
    return [value] if value else []


def normalized(value):
    value = value.translate(DIGITS).translate(str.maketrans('يك%', 'یک٪')).casefold()
    return re.sub(r'[\s‌-]', '', value)


def mapped(key, value, choices):
    lookup = {normalized(v): v for v in choices}
    for source, target in ALIASES.get(key, {}).items():
        if target in choices:
            lookup.setdefault(normalized(source), target)
    if key == 'collar':
        lookup.update({normalized('یقه ' + v): v for v in choices})
    if key == 'season':
        tokens = re.split(r'\s+و\s+|[/؛]', value)
        if all(normalized(v) in lookup for v in tokens):
            value = '،'.join(tokens)
    return MULTI.get(key, '').join(lookup.get(normalized(v), v) for v in parts(key, value))


def migrate_options():
    lists = vocabulary()
    db.session.add_all([row for row in lists.values() if not row.revision])
    for product in Product.query.yield_per(100):
        info = item_info(product)
        if '_original_specs' in info:
            continue
        originals = {}
        for key, row in lists.items():
            raw = info.get(key)
            if raw:
                value = mapped(key, raw, row.choices)
                if value and value != raw:
                    originals[key] = raw
                    info[key] = value
        if info:
            product.specifications = info | {'_original_specs': originals}


def split_blend(value, blend):
    if blend:
        match = re.fullmatch(re.escape(blend) + r' \(([0-9]{1,2})٪\)', value)
        if match:
            return blend, match[1]
    return value, ''


def form_fields(specs, form):
    for key, row in vocabulary().items():
        value = specs.get(key, '')
        percent = ''
        if key == 'material':
            value, percent = split_blend(value, row.blend)
        values = parts(key, value)
        chosen = [v for v in values if v in row.choices]
        custom = MULTI.get(key, '').join(v for v in values if v not in row.choices)
        if custom:
            chosen.append(OTHER)
        if 'pick_' + key in form:
            chosen = form.getlist('pick_' + key)
            custom = form.get(key, '')
            percent = form.get('percent', '')
        yield key, row, chosen, custom, percent


def read_specs(form):
    result = {}
    if any(k.startswith('pick_') and k[5:] not in DEFAULTS for k in form):
        raise ValueError('فیلد مشخصات نامعتبر است.')
    if len(form.getlist('percent')) > 1 or ('percent' in form and not {'pick_material','material'}.intersection(form)):
        raise ValueError('درصد مخصوص پارچه ترکیبی است.')
    for key, row in vocabulary().items():
        field = 'pick_' + key
        if field not in form and key not in form:
            continue
        custom = form.get(key, '').strip()
        if len(form.getlist(key)) > 1 or '\x00' in custom:
            raise ValueError('مقدار مشخصات معتبر نیست.')
        if field in form:
            if key not in MULTI and len(form.getlist(field)) != 1:
                raise ValueError('فقط یک گزینه انتخاب کنید.')
            picks = [v for v in form.getlist(field) if v]
            if len(set(picks)) != len(picks) or (key not in MULTI and len(picks) > 1):
                raise ValueError('گزینهٔ تکراری یا اضافی است.')
            if any(v not in row.choices and v != OTHER for v in picks):
                raise ValueError('گزینه معتبر نیست. فهرست را تازه کنید.')
            if (OTHER in picks) != bool(custom):
                raise ValueError('برای سایر، متن و گزینه را با هم وارد کنید.')
            values = [v for v in picks if v != OTHER]
            if custom:
                extra = parts(key, custom)
                if not extra:
                    raise ValueError('متن سایر را وارد کنید.')
                values.extend(extra)
        else:
            # Earlier clients send the label directly, without a picker.
            values = parts(key, custom)
            for v in values:
                if (v not in row.choices and key not in ('features', 'model', 'guide')
                        and v not in ALIASES.get(key, {})):
                    raise ValueError('گزینه نامعتبر است. برای مقدار دلخواه سایر را انتخاب کنید.')
        if key == 'material':
            percent = form.get('percent', '').strip().translate(DIGITS)
            if row.blend and row.blend in values:
                if not re.fullmatch('[1-9][0-9]?', percent):
                    raise ValueError('درصد الیاف اصلی باید بین ۱ و ۹۹ باشد.')
                values = [f'{row.blend} ({percent}٪)']
            elif percent:
                raise ValueError('درصد مخصوص پارچه ترکیبی است.')
        value = MULTI.get(key, '').join(dict.fromkeys(values))
        if len(value) > (2000 if key == 'features' else 250):
            raise ValueError('متن مشخصات بیش از حد طولانی است.')
        result[key] = value
    return result


def rename_products(key, old, new, blend):
    for product in Product.query.yield_per(100):
        info = item_info(product)
        value = info.get(key, '')
        base, percent = split_blend(value, blend)
        values = parts(key, base)
        if old not in values:
            continue
        renamed = MULTI.get(key, '').join(new if v == old else v for v in values)
        if percent:
            renamed += f' ({percent}٪)'
        product.specifications = info | {key: renamed}


def edit_choices(row, action, old, new):
    choices = row.choices.copy()
    if action in ('add', 'rename'):
        if (not normalized(new) or len(new) > 80 or new in (OTHER, 'سایر') or
                re.search(r'[,،\x00-\x1f]', new) or
                any(normalized(new) == normalized(v) for v in choices)):
            raise ValueError('نام معتبر و غیرتکراری تا ۸۰ نویسه و بدون ویرگول وارد کنید.')
    if action == 'add':
        choices.append(new)
        if row.field == 'material' and new == BLEND and not row.blend:
            row.blend = new
    else:
        if old not in choices:
            raise ValueError('این گزینه دیگر وجود ندارد.')
        index = choices.index(old)
        if action == 'rename':
            rename_products(row.field, old, new, row.blend)
            choices[index] = new
            if row.blend == old:
                row.blend = new
        elif action == 'delete':
            choices.pop(index)
            if row.blend == old:
                row.blend = ''
        elif action in ('up', 'down'):
            target = index + (1 if action == 'down' else -1)
            if not 0 <= target < len(choices):
                raise ValueError('جابه‌جایی ممکن نیست.')
            choices[index], choices[target] = choices[target], choices[index]
        else:
            raise ValueError('عملیات نامعتبر است.')
    row.choices = choices
    db.session.add(row)
