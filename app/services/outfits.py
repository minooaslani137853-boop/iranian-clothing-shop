"""Local catalogue ranking, outfit composition and approximate adult sizing."""
from collections import Counter, defaultdict
from itertools import product
import re

from app.extensions import db
from app.models import Category, CustomerOrder, OrderItem, Product
from app.services.catalog import FREE, hidden
from app.services.interests import PAID, attributes, history, interests
from app.services.product import item_info
from app.services.sizes import DIGITS
from app.services.style import estimate

NEUTRAL = {'سفید', 'مشکی', 'طوسی', 'کرم', 'بژ', 'شیری', 'خاکستری', 'دودی'}
PAIRS = [('آبی','نارنجی'), ('قرمز','سبز'), ('زرد','بنفش'), ('سرمه‌ای','خردلی'),
         ('صورتی','زیتونی'), ('فیروزه‌ای','آجری'), ('قهوه‌ای','آسمانی')]
COMPLEMENT = dict(PAIRS + [(b,a) for a,b in PAIRS])
FAMILIES = [('آبی','سرمه‌ای','سورمه‌ای','آسمانی','نفتی','فیروزه‌ای'),
            ('سبز','زیتونی'), ('قرمز','آجری','زرشکی','آلبالویی'), ('صورتی','گلبهی'),
            ('قهوه‌ای','نسکافه‌ای','عسلی','فندقی'), ('بنفش','یاسی'), ('زرد','خردلی')]
SIZES = ('XXS','XS','S','M','L','XL','XXL','XXXL','4XL')


def harmony(base, color):
    if not base or not color:
        return ''
    if color == base or any(base in group and color in group for group in FAMILIES):
        return 'همرنگ'
    if COMPLEMENT.get(base) == color:
        return 'مکمل'
    if base in NEUTRAL or color in NEUTRAL:
        return 'خنثی'
    return ''


def inventory():
    return Product.query.filter(Product.is_active, Product.category.not_in(hidden())).order_by(Product.id).all()


def ranking(catalog):
    row = history()
    scores = interests(row.events if row else [], {p.id:p for p in catalog})
    sales = dict(db.session.query(OrderItem.product_id, db.func.sum(OrderItem.quantity))
                 .join(CustomerOrder).filter(CustomerOrder.status.in_(PAID))
                 .group_by(OrderItem.product_id).all())
    def priority(p):
        return (sum(scores[a] for a in attributes(p)), sales.get(p.id,0), p.id)
    return sorted((p for p in catalog if p.stock), key=priority, reverse=True), scores, sales


def slot(p):
    for role, words in [('bottom', ('شلوار','دامن','شلوارک')),
                        ('bag', ('کیف',)), ('shoe', ('کفش','کتانی','بوت','صندل')),
                        ('head', ('کلاه','شال','روسری','ست زمستانی')),
                        ('extra', ('کمربند','اکسسوری','جوراب','دستبند'))]:
        if any(word in p.category for word in words):
            return role
    return 'top'


def explanation(items, scores, sales):
    matches = Counter({a:scores[a] for p in items for a in attributes(p) if scores[a]})
    if matches:
        phrases = []
        for (key,value), _ in matches.most_common(2):
            phrases.append({'price':'بازهٔ قیمت مشابه', 'category':f'دستهٔ {value}',
                            'color':f'رنگ {value}', 'label':f'برچسب {value}'}[key])
        return 'با توجه به علاقه‌ات به ' + ' و '.join(phrases) + ' در این فروشگاه.'
    if any(sales.get(p.id) for p in items):
        return 'از میان کالاهای پرفروش و تازهٔ پوشه انتخاب شده است.'
    return 'از تازه‌ترین کالاهای موجود پوشه برای شروع انتخاب کردیم.'


def compose(ranked, scores, sales, anchor=None):
    """Prefer a top and bottom, then distinct accessories. Never pad with duplicates."""
    by_role = defaultdict(list)
    seen = set()
    for p in ranked:
        if not p.stock or not p.is_active:
            continue
        key = (p.model_key,p.color)
        if key not in seen:
            by_role[slot(p)].append(p)
            seen.add(key)
    if not by_role['top'] or not by_role['bottom']:
        return []
    fixed = slot(anchor) if anchor and anchor.stock and anchor.is_active else None
    if fixed:
        by_role[fixed] = [anchor]
    roles = ['top','bottom']
    if fixed and fixed not in roles:
        roles.append(fixed)
    roles.extend(r for r in ('bag','head','shoe','extra') if r not in roles and by_role[r])
    roles = roles[:4]
    pools = [by_role[r][:5] for r in roles]
    combos = []
    for indices in product(*(range(len(pool)) for pool in pools)):
        items = [pool[i] for pool,i in zip(pools,indices)]
        if len({p.gender for p in items if p.gender and p.gender != 'یونیسکس'}) > 1:
            continue
        base = anchor if fixed else items[0]
        penalty = sum(not harmony(base.color,p.color) for p in items if p != base)
        combos.append((sum(indices) + penalty, items))
    looks, used = [], Counter()
    while combos and len(looks) < 4:
        best = min(range(len(combos)),key=lambda i: combos[i][0]+
                   3*sum(used[p.id] for p in combos[i][1]))
        _, items = combos.pop(best)
        used.update(p.id for p in items)
        looks.append(dict(pieces=items, reason=explanation(items,scores,sales),
                          total=sum(p.final_price for p in items)))
    return looks


def outfits(catalog, anchor=None):
    return compose(*ranking(catalog), anchor=anchor)


def height_distance(text, height):
    values = re.findall(r'\b\d{3}\b', str(text).translate(DIGITS))
    limits = [int(x) for x in values if 130 <= int(x) <= 220]
    return max(min(limits)-height, height-max(limits), 0) if limits else None


def size_advice(p, available, height, weight, fit):
    cut = item_info(p).get('fit','')
    ease = -1 if cut in ('اورسایز','ریلکس','آزاد') and fit <= 0 else 0
    if cut in ('فیت بدن','استاندارد (اسلیم)') and fit >= 0:
        ease = 1
    base = estimate(height,weight,fit+ease)
    category = Category.query.filter_by(name=p.category).first()
    chart = category.size_chart if category else {}
    distances = {}
    for size, values in chart.items():
        distance = height_distance(values[0],height) if values else None
        if distance is not None:
            distances[size] = distance
    def distance(size, target):
        if size in SIZES and target in SIZES:
            return abs(SIZES.index(size)-SIZES.index(target))
        if size.isdecimal() and target.isdecimal():
            return abs(int(size)-int(target))
        return 0 if size == target else 100
    target = min(distances,key=lambda s: distances[s] + 4*distance(s,base)) if distances else base
    if p.size == FREE:
        target = FREE
    reason = 'با توجه به قد، وزن و فیت دلخواه'
    if cut:
        reason += f' و برش {cut} این مدل'
    if target in distances:
        reason += f' و قد {chart[target][0]} در جدول دسته'
    same = [v for v in available if v.model_key == p.model_key]
    pool = same or [v for v in available if v.category == p.category]
    match = min(pool, key=lambda v: (distance(v.size,target), v.color != p.color), default=None)
    message = f'سایز تقریبی {target} است. {reason} پیشنهاد شده است.'
    if not match:
        message += ' در این دسته گزینهٔ موجودی پیدا نشد.'
    elif match.size != target or match.color != p.color or not same:
        message += f' این انتخاب موجود نیست. گزینهٔ موجود نزدیک‌تر: {match.name} {match.color} {match.size}.'
    return message, match
