"""Local outfit rules. Historical category pair statistics are independent of colour."""
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import re

from app.models import Product
from app.services.style_context import describe, workplace
from app.services.style_search import product_gender

# Rebuilt offline with scripts/build_outfit_pairs.py. No visitor requests leave the shop.
DATA = json.loads(Path(__file__).with_name('outfit_pairs.json').read_text(encoding='utf-8'))
SOURCE = 'https://github.com/xthan/polyvore-dataset/tree/ba8aa71b6589e8920d172a8b5df84746be724d00#dataset'
TYPES = (
    ('bottom', 'شلوارک', ('شلوارک',)),
    ('bottom', 'شلوار', ('شلوار', 'لگینگ')),
    ('bottom', 'دامن', ('دامن',)),
    ('bag', 'کیف', ('کیف', 'کوله')),
    ('shoe', 'کتانی', ('کتانی', 'کتونی', 'اسنیکر')),
    ('shoe', 'صندل', ('صندل',)),
    ('shoe', 'بوت', ('بوت', 'چکمه')),
    ('shoe', '', ('کفش', 'دمپایی')),
    ('head', 'کلاه', ('کلاه', 'ست زمستانی')),
    ('head', 'شال و روسری', ('شال', 'روسری')),
    ('extra', 'کمربند', ('کمربند',)),
    ('extra', '', ('اکسسوری', 'جوراب', 'دستبند', 'زیورآلات')),
    ('top', 'تیشرت', ('تیشرت', 'تی شرت')),
    ('top', 'هودی و سویشرت', ('هودی', 'سویشرت', 'سوییشرت')),
    ('top', 'پالتو', ('پالتو',)),
    ('top', 'کت و ژاکت', ('ژاکت', 'کاپشن', 'بلیزر')),
    ('top', 'بلوز', ('بلوز', 'شومیز')),
    ('top', 'تاپ', ('تاپ',)),
    ('top', 'بافت', ('پلیور', 'بافت')),
)


def garment_type(p):
    for field in (p.category, p.name):
        text = (field or '').replace('\u200c', ' ').replace('ي', 'ی').replace('ك', 'ک')
        if re.search(r'\bکت\b', text):
            return 'top', 'کت و ژاکت'
        if 'مانتو' in text or 'پیراهن' in text:
            return 'top', ''
        for role, label, words in TYPES:
            if any(word in text for word in words):
                return role, label
    return 'top', ''


# Neutral shades can bridge the other colours. Restrict the entire look to two
# non-neutral families, including accessories. Prefix matching groups light and dark blue.
TONES = {
    'neutral': ('سفید', 'مشکی', 'سیاه', 'طوسی', 'توسی', 'خاکستری', 'دودی', 'کرم', 'بژ', 'شیری', 'استخوانی', 'نقره ای'),
    'brown': ('قهوه ای', 'قهوه', 'نسکافه ای', 'شتری', 'شکلاتی', 'عسلی', 'فندقی', 'کاراملی', 'خاکی'),
    'blue': ('آبی', 'ابی', 'آسمانی', 'سرمه ای', 'سورمه ای', 'نفتی', 'فیروزه ای', 'سرمه', 'سورمه'),
    'green': ('سبز', 'زیتونی', 'یشمی', 'لجنی'), 'red': ('قرمز', 'زرشکی', 'آجری', 'آلبالویی'),
    'pink': ('صورتی', 'گلبهی', 'کالباسی'), 'purple': ('بنفش', 'یاسی'),
    'orange': ('نارنجی', 'مسی'), 'yellow': ('زرد', 'خردلی', 'طلایی'),
}
PALETTES = {frozenset(pair.split()) for pair in (
    'brown blue', 'brown green', 'brown red', 'brown yellow', 'blue orange',
    'blue red', 'blue green', 'blue yellow', 'blue pink', 'green pink', 'purple yellow',
)}
SEASONS = frozenset(('بهار', 'تابستان', 'پاییز', 'زمستان'))


def tone(color):
    clean = re.sub(r'[\s‌]+', '', (color or '').replace('ي', 'ی').replace('ك', 'ک'))
    if not clean:
        return ''
    for family, words in TONES.items():
        if any(clean.startswith(word.replace(' ', '')) for word in words):
            return family
    return clean


@dataclass(frozen=True)
class Piece:
    item: Product
    role: str
    group: str
    hue: str
    seasons: frozenset
    pattern: bool
    loose: bool
    office: bool
    office_ok: bool
    casual: bool
    dressy: bool
    gender: str


def profile(p):
    role, group = garment_type(p)
    specs = p.specifications or {}
    text = describe(p)
    seasons = {s for s in SEASONS if s in str(specs.get('season', ''))}
    if not seasons and 'چهارفصل' not in str(specs.get('season', '')).replace(' ', ''):
        if re.search('زمستانی|پشم|کلاه بافت|پالتو', text):
            seasons = {'پاییز', 'زمستان'}
        elif re.search('تابستانی|صندل|ساحلی|شلوارک', text):
            seasons = {'بهار', 'تابستان'}
    gender = product_gender(p)
    return Piece(p, role, group, tone(p.color), frozenset(seasons or SEASONS),
                 bool(re.search('راه راه|راهراه|چهارخانه|چهار خانه|طرح دار|گل دار|گلدار|پلنگی|لوگو|چاپی', text)),
                 bool(re.search(r'اورسایز|ریلکس|بگ\b|واید|گشاد', text)),
                 bool(re.search('اداری|محل کار|دفتر کار', text)), workplace(p),
                 group in ('هودی و سویشرت', 'شلوارک') or bool(re.search('ورزشی|ساحلی|کارگو|اسپرت', text)),
                 bool(re.search('مجلسی|پولکی|کلاچ|شب نشینی', text)),
                 gender if gender in ('زنانه', 'مردانه') else '')


def compatible(items):
    if len({s.gender for s in items if s.gender}) > 1:
        return False
    if not SEASONS.intersection(*(s.seasons for s in items)):
        return False
    if sum(s.pattern for s in items) > 1:
        return False
    if any(s.office for s in items) and not all(s.office_ok for s in items):
        return False
    if any(s.casual for s in items) and any(s.dressy for s in items):
        return False
    hues = {s.hue for s in items} - {'', 'neutral'}
    return len(hues) < 2 or frozenset(hues) in PALETTES


def occurrences(a, b):
    return DATA['pairs'].get('|'.join(sorted((a.group, b.group))), 0)


def affinity(a, b):
    """Smoothed co-occurrence lift. Ignore unmapped types and cap rare-pair influence."""
    if not a.group or not b.group:
        return 0
    expected = DATA['counts'][a.group] * DATA['counts'][b.group] / DATA['total']
    return min(2, (occurrences(a, b) + 10) / (expected + 10)) - 1


def extras(base, options, used):
    """Choose supporting pieces only when they echo the palette or are neutral."""
    chosen = list(base)
    while len(chosen) < 4:
        roles = {s.role for s in chosen}
        hues = {s.hue for s in chosen}
        candidates = []
        for s in options:
            if s.role in roles or not s.hue or not compatible([*chosen, s]):
                continue
            if s.hue != 'neutral' and s.hue not in hues:
                continue
            if s.role == 'head' and s.group == 'کلاه':
                if base[0].group in ('تیشرت', 'تاپ') and not (base[0].seasons < SEASONS and 'زمستان' in base[0].seasons):
                    continue
                if 'bag' in roles and s.hue != 'neutral':
                    continue
            if s.role == 'bag' and 'head' in roles and s.hue != 'neutral':
                continue
            score = {'shoe': 3, 'bag': 1.6, 'head': 1, 'extra': .6}[s.role]
            score += sum(affinity(p, s) for p in chosen) / len(chosen)
            if s.hue == 'neutral':
                score += .5
            score -= 1.5 * used[s.item.id]
            if score >= 1:
                candidates.append((score, s))
        if not candidates:
            break
        chosen.append(max(candidates, key=lambda x: x[0])[1])
    return chosen


def reasoning(items):
    a, b = items[:2]
    first, second = a.item, b.item
    if {a.hue, b.hue} == {'brown', 'blue'}:
        blue, warm = (first, second) if a.hue == 'blue' else (second, first)
        if re.search('سرمه|سورمه|تیره|نفتی', blue.color):
            text = f'{blue.name} {blue.color} کنار {warm.name} {warm.color} ترکیب تیره و گرمی می‌سازه.'
        elif re.search('روشن|آسمانی|یخی', blue.color):
            text = f'{blue.name} {blue.color} با {warm.name} {warm.color} تضاد ملایمی داره و برای یه استایل روزمره انتخاب خوبیه.'
        else:
            text = f'رنگ گرم {warm.name} {warm.color} کنار {blue.name} {blue.color} بیشتر به چشم میاد.'
    elif a.hue and a.hue == b.hue and a.hue != 'neutral':
        text = f'رنگ {first.name} و {second.name} از یک خانواده‌ست. برای تنوع، بافت پارچه‌ها رو متفاوت انتخاب کن.'
    elif 'neutral' in (a.hue, b.hue) and a.hue and b.hue:
        plain, accent = (first, second) if a.hue == 'neutral' else (second, first)
        text = f'{plain.name} {plain.color} زمینهٔ آرومی برای {accent.name} {accent.color} می‌سازه.'
    elif first.color and second.color:
        text = f'رنگ‌های اصلی این ست {first.color} و {second.color} هستن. برای بقیهٔ تکه‌ها همین رنگ‌ها یا رنگ‌های خنثی رو نگه دار.'
    else:
        text = f'{first.name} رو با {second.name} امتحان کن. برای انتخاب رنگ، عکس هر دو رو کنار هم ببین.'
    for part in items[2:]:
        item = part.item
        if part.hue == 'neutral' and re.search('کرم|سفید|شیری|استخوانی', item.color):
            text += f' {item.name} {item.color} ست رو روشن‌تر می‌کنه.'
            break
        if part.hue != 'neutral' and part.hue in (a.hue, b.hue):
            echo = first if part.hue == a.hue else second
            text += f' {item.name} {item.color} هم با {echo.name} هم‌خانواده‌ست.'
            break
    patterned = next((p for p in items if p.pattern), None)
    if patterned:
        text += f' فقط {patterned.item.name} رو طرح‌دار انتخاب کردم تا ست شلوغ نشه.'
    elif b.loose and not a.loose and b.group == 'شلوار' and a.group in ('تیشرت', 'تاپ', 'بلوز'):
        text += ' جلوی بالاتنه رو کمی داخل کمر شلوار بذار تا خط کمر مشخص بمونه.'
    pair = next(((p, q) for p, q in combinations(items, 2) if occurrences(p, q)), None)
    if not pair:
        return text, None
    p, q = pair
    return text, dict(first=p.group, second=q.group, count=occurrences(p, q), total=DATA['total'], url=SOURCE)
