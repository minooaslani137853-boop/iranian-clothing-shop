"""Local catalogue ranking, outfit composition and approximate adult sizing."""
from collections import Counter, defaultdict
from itertools import product
from heapq import nlargest
import re

from app.extensions import db
from app.models import Category, CustomerOrder, OrderItem, Product
from app.services.catalog import FREE, hidden
from app.services.coordination import affinity, compatible, extras, garment_type, profile, reasoning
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
    return garment_type(p)[0]


def personalization(items, scores):
    if not scores:
        return ''
    matches = Counter({a:scores[a] for p in items for a in attributes(p) if scores.get(a)})
    if matches:
        phrases = []
        for (key,value), _ in matches.most_common(2):
            phrases.append({'price':'بازهٔ قیمت مشابه', 'category':f'دستهٔ {value}',
                            'color':f'رنگ {value}', 'label':f'برچسب {value}'}[key])
        return 'با توجه به علاقه‌ات به ' + ' و '.join(phrases) + ' در این فروشگاه.'
    return ''


def compose(ranked, scores, sales, anchor=None):
    """Build distinct silhouettes, then select optional pieces against the whole look."""
    if anchor and (not anchor.stock or not anchor.is_active):
        return []
    by_role = defaultdict(list)
    seen = set()
    fixed = profile(anchor) if anchor else None
    if fixed:
        by_role[fixed.role].append(fixed)
    for p in ranked:
        if not p.stock or not p.is_active:
            continue
        key = (p.model_key, p.color)
        if key in seen:
            continue
        seen.add(key)
        part = profile(p)
        if not fixed or part.role != fixed.role:
            by_role[part.role].append(part)

    required = [fixed] if fixed and fixed.role not in ('top', 'bottom') else []
    options = [p for role in ('shoe', 'bag', 'head', 'extra') for p in by_role[role]]

    def candidates():
        for (i, top), (j, bottom) in product(enumerate(by_role['top']), enumerate(by_role['bottom'])):
            pieces = [top, bottom, *required]
            if not compatible(pieces):
                continue
            # Stock ranking already includes opt-in preferences, sales and recency.
            # Rank within each role so unrelated accessories cannot distort the base.
            score = 1 / (1 + i) + 1 / (1 + j)
            score += affinity(top, bottom)
            if required:
                score += (affinity(top, fixed) + affinity(bottom, fixed)) / 2
            if top.loose and bottom.loose:
                score -= 3
            if not top.hue or not bottom.hue:
                score -= 1
            # With strongly contrasting colours prefer a quieter alternative first.
            if {top.hue, bottom.hue} in ({'blue', 'orange'}, {'purple', 'yellow'}):
                score -= 1
            if {top.hue, bottom.hue} == {'brown', 'blue'}:
                score += 1
            yield score, pieces

    # Bound accessory work even for a large catalogue. Each base is considered once.
    shortlist = nlargest(24, candidates(), key=lambda entry: entry[0])
    looks, used = [], Counter()
    while shortlist and len(looks) < 4:
        def priority(entry):
            score, pieces = entry
            return score - sum(used[s.item.id] for s in pieces if s != fixed)
        best = max(shortlist, key=priority)
        shortlist.remove(best)
        selected = extras(best[1], options, used)
        items = [s.item for s in selected]
        used.update(p.id for p in items)
        reason, source = reasoning(selected)
        looks.append(dict(pieces=items, reason=reason, source=source,
                          personal=personalization(items, scores),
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
