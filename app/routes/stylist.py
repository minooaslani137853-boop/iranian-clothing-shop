import re
from dataclasses import asdict
import json
from random import choice
from flask import Blueprint, abort, current_app, g, jsonify, render_template, request, url_for

from app.routes.shop import group_variants, image_helpers, normalize
from app.services.catalog import FREE
from app.services.limits import limit
from app.services.outfits import (COMPLEMENT, NEUTRAL, compose, harmony, inventory,
                                   ranking, size_advice)
from app.services.sizes import DIGITS
from app.services.style_context import (MORE, OCCASIONS, garment, measure_help, occasion,
                                        prioritize, workplace)
from app.services.style_search import (APPAREL, CHOICES, current_search, product_gender, size_label)
from app.services.style import COLORS, LOOKS, OpenAIProvider, advice, estimate, provider_for, suggestions

stylist = Blueprint('stylist', __name__)
DEMO = 'حالت نمایشی — پیشنهادها بر اساس قانون‌های فروشگاه و رفتار شما ساخته می‌شوند'


@stylist.app_context_processor
def disclosure():
    return dict(demo_label='گفت‌وگو با هوش مصنوعی در صفحهٔ دستیار فعال است.'
                if provider_for(current_app.config) else DEMO)


def support_topic(text):
    compact = re.sub(r'[\W_]+', '', normalize(text))
    return any(word in compact for word in (
        'سفارش', 'پیگیری', 'رهگیری', 'ردگیری', 'پرداخت', 'بانک', 'کارتبهکارت', 'پستی',
        'ارسال', 'نرسید', 'بستم', 'بسته', 'مرسوله', 'کیمیرسه', 'کیبهدستم', 'تاخیر', 'تأخیر', 'تحویل', 'مرجوع', 'بازگشت', 'برگشت',
        'تعویض', 'پسداد', 'پسبدم', 'لغو', 'پشتیبان', 'پول', 'واریز',
        'فاکتور', 'وضعیتخرید', 'خریدمکجاست', 'رمز', 'حساب', 'ورود', 'شکایت', 'تراکنش', 'آدرس', 'شماره',
        'order', 'refund', 'tracking', 'shipping', 'payment', 'support', 'return', 'delivery'
    )) or '@' in text or bool(re.search(r'[a-zA-Z0-9_-]{32,}', text)) or len(re.findall(r'\d', text)) >= 9


def conversation():
    raw = request.form.get('history', '[]')
    if len(raw) > 6000:
        return []
    try:
        turns = json.loads(raw)
    except (ValueError, RecursionError):
        return []
    if not isinstance(turns, list):
        return []
    return [t for t in turns[-3:] if isinstance(t, str) and len(t) <= 900 and not support_topic(t)]


def intent(q):
    for name, words in [('size', ('سایز','اندازه','قد و وزن')),
                        ('price', ('قیمت','چند تومان','گران','ارزان','بودجه','تخفیف')),
                        ('color', ('رنگ','مکمل','همرنگ','خنثی'))]:
        if any(word in q for word in words):
            return name
    return 'look'


def reply(mode, answer, chosen=(), looks=(), tracking=False, base=''):
    picture = image_helpers()['picture'] if chosen else None
    items = [dict(id=p.id, color=p.color, size=p.size, name=f'{p.name} · {p.color} {p.size}', url=url_for('shop.product_detail', product_id=p.id),
                  photo=picture(p) or url_for('shop.outline', category=p.category),
                  price=p.final_price, match=harmony(base,p.color)) for p in chosen]
    return dict(mode=mode, answer=answer, items=items, tracking=tracking, looks=looks)


@stylist.route('/style', methods=['GET', 'POST'])
def style():
    if request.method == 'POST':
        limit('style', 10)
    provider = provider_for(current_app.config)
    catalog = inventory()
    group_variants(catalog)
    ranked, scores, sales = ranking(catalog)
    colors = sorted(set(COMPLEMENT) | NEUTRAL | {p.color for p in ranked if p.color})
    initial, question, history = None, '', []
    if request.method == 'POST':
        previous = conversation()
        questions = [normalize(turn.partition(' — ')[0]) for turn in previous]
        selected = request.form.get('choice')
        question = selected if selected in CHOICES else request.form.get('question', '').strip()
        prompt = normalize(question)
        remembered = request.form.get('occasion', '')
        where = occasion(prompt) or (remembered if remembered in OCCASIONS else '')
        if not where:
            where = next((occasion(t) for t in reversed(questions) if occasion(t)), '')
        search, active = current_search(request.form.get('selection'), questions, prompt, colors)
        initial = _answer(provider, catalog, ranked, scores, sales, colors, previous, questions, where,
                          search if active else None, prompt)
        initial['selection'] = asdict(search) if not initial['tracking'] else {}
        initial['occasion'] = where
        initial['ask_occasion'] = bool(prompt and initial['items'] and not where and not previous and not search.gender
                                      and not any(w in prompt for w in ('قیمت', 'رنگ', 'اندازه', 'هدیه', 'چطور', 'چه سایز'))
                                      and (intent(prompt) == 'look' or 'میخوام' in prompt or 'می‌خوام' in prompt)
                                      and not any(c in initial['answer'] for c in '؟?'))
        # Native form navigation needs a page. Keep JSON for legacy fetch clients (*/*).
        preferred = request.accept_mimetypes.best_match(['application/json', 'text/html'])
        if request.headers.get('Sec-Fetch-Mode') != 'navigate' and preferred != 'text/html':
            looks = initial['looks']
            initial['looks'] = render_template('looks.html', looks=looks) if looks else ''
            return jsonify(initial)
        if initial['tracking']:
            question = ''
        else:
            history = previous.copy()
            if 'در دسترس نیست' not in initial['mode']:
                names = '، '.join(item['name'] for item in initial['items'])
                history.append(f"{question} — {names} — {initial['answer']}"[:850])
    return render_template('style.html', enabled=bool(provider), catalog=ranked,
                           colors=colors, looks=compose(ranked, scores, sales),
                           initial=initial, question=question, history=json.dumps(history[-3:], ensure_ascii=False) if history else None)


def _answer(provider, catalog, ranked, scores, sales, colors, previous, questions, where, search, q):
    if support_topic(q):
        return reply('پشتیبانی پوشه', 'پیامت را مستقیم در گفت‌وگو با تیم فروشگاه بنویس. اطلاعات بانکی نفرست.', tracking=True)
    color = request.form.get('tone','')
    pid = request.form.get('focus','')
    anchor = next((p for p in catalog if str(p.id)==pid), None)
    if (pid and not anchor) or (color and color not in colors):
        abort(400)
    h, w = request.form.get('height'), request.form.get('weight')
    fit = request.form.get('fit','0')
    if not q and (color or anchor or h or w):
        q = 'سایز' if h or w else 'ست رنگ'
    if not 2 <= len(q) <= 400 and not (search and search.kind and q in ('s', 'm', 'l')):
        abort(400)
    if h or w:
        if not (h and w and h.isdecimal() and w.isdecimal() and max(len(h),len(w)) <= 3
                and 130 <= int(h) <= 220 and 35 <= int(w) <= 200 and fit in ('-1','0','1')):
            abort(400)
        h, w, fit = int(h), int(w), int(fit)
    mode = 'قانون‌محور'
    guidance = measure_help(q, questions, anchor)
    if guidance:
        return reply('راهنمای اندازه‌گیری', guidance)
    # A short refinement inherits the shopper's request, never text written by the model.
    more = any(term in q for term in MORE)
    if not search and (q in OCCASIONS or more) and not garment(q):
        seed = next((t for t in reversed(questions) if t not in OCCASIONS and not any(k in t for k in MORE)), '')
        if seed and not measure_help(seed, [], None):
            q = f'{q}، {seed}'
    topic = intent(q)
    if search and search.kind and topic == 'color' and not color:
        topic = 'look'
    office = where == 'محل کار' and topic != 'price'
    no_bag = bool(re.search(r'بدون کیف|کیف.{0,10}(?:نمی|نذار|نخواه|نه\b)', q))
    if office or no_bag or more:
        last = previous[-1].split(' — ')[1].split('، ') if more and previous and ' — ' in previous[-1] else []
        # Reject the same colour in another size too when the shopper asks for a change.
        exclude = {(p.model_key, p.color) for p in ranked if f'{p.name} · {p.color} {p.size}' in last}
        ranked = [p for p in ranked if (not office or workplace(p))
                  and (not no_bag or 'کیف' not in p.name + p.category)
                  and (p.model_key, p.color) not in exclude]
        if anchor not in ranked:
            anchor = None
    if more and not ranked:
        return reply(mode, 'گزینهٔ متفاوتی با این شرایط ندارم. کدوم رنگ یا مدل دیگه رو دوست داری؟')
    if office and topic == 'look':
        wants_bag = 'کیف' in q and not no_bag and not re.search(r'\bست\b|چی بپوش|استایل', q)
        if wants_bag:
            ranked = [p for p in ranked if 'کیف' in p.name + p.category]
            if not ranked:
                return reply(mode, 'بین کیف‌ها مدل مناسبی برای محل کار پیدا نکردم. برای دفتر، کیف ساده و فرم‌دار با فضای کافی برای وسایلت کاربردی‌تره.')
        if not ranked:
            return reply(mode, 'برای محل کار گزینهٔ مناسبی پیدا نکردم. شلوار راسته و یک بالاتنهٔ ساده انتخاب خوبی برای شروعه.')
        ranked = prioritize(ranked, where, q, image_helpers()['picture'])

    if search and not search.kind and not anchor:
        return reply(mode, 'چه لباسی تو ذهنته؟ مثلاً شلوار، هودی یا پیراهن؟')
    if search and search.kind:
        candidates = [p for p in ranked if search.category_matches(p)]
        if (search.kind in APPAREL and not search.gender and not anchor and topic != 'price'
                and any(product_gender(p) in ('زنانه', 'مردانه') for p in candidates)):
            label = ' '.join(filter(None, (search.kind, search.cut)))
            return dict(reply(mode, f'{label} زنانه می‌خوای یا مردانه؟'), choices=CHOICES)
        ranked = [p for p in candidates if search.matches(p)]
        if not ranked:
            label = search.label()
            if search.size.isdecimal() and any(p.size.isalpha() for p in candidates):
                return reply(mode, f'{label} پیدا نکردم. بعضی مدل‌ها سایزشون حرفیه و برای انتخابشون باید جدول همون مدل رو ببینیم.')
            if more:
                return reply(mode, f'مدل دیگه‌ای برای {label} پیدا نکردم. دوست داری یه رنگ دیگه رو ببینیم؟')
            return reply(mode, f'الان {label} پیدا نکردم. دوست داری یه مدل دیگه رو با همین مشخصات بگردم؟')
        if anchor not in ranked:
            anchor = None
    words = ['کلاه','کمربند','جوراب','شال','روسری','کیف','اکسسوری','دستبند','لباس',
             'استایل','بپوش','پوشاک','شلوار','مانتو','پیراهن','هودی','کتانی','تیشرت',
             *colors, *COLORS, *LOOKS]
    mentioned = [p for p in ranked if normalize(p.name) in q or (p.category and normalize(p.category) in q)]
    external = isinstance(provider, OpenAIProvider)
    if (not search and not external and not where and not more and topic == 'look' and not mentioned and not any(k in q for k in words)
            and not re.search(r'\bست\b', q)):
        return reply(mode, choice([
            'من در انتخاب لباس‌های پوشه کمکت می‌کنم. دوست داری یک ست ببینی یا سایز مناسب را پیدا کنیم؟',
            'در این مورد اطلاعاتی ندارم. دربارهٔ لباس، رنگ یا فرم لباس از من بپرس.'
        ]))
    target = search.size if search else size_label(q)
    requested = bool(target)
    if requested and not search:
        kind = garment(q)
        candidates = [p for p in ranked if (not kind or kind in normalize(p.name + ' ' + p.category))
                      and p.size.translate(DIGITS).upper().strip() == target]
        if not candidates:
            return reply(mode, f'فعلاً {kind or "لباس"} سایز {target} نداریم. مدل دیگه‌ای توی همین سایز ببینیم؟')
        ranked = candidates
        mentioned = [p for p in mentioned if p in ranked]
        if anchor not in ranked:
            anchor = None
    if external and topic != 'price':
        ordered = ranked if office and topic == 'look' else prioritize(ranked, where, q, image_helpers()['picture'])
        pool = list(dict.fromkeys(([anchor] if anchor and anchor.stock else []) + ordered))
        guide = ''
        if topic == 'size' and not requested and h and pool:
            guide, match = size_advice(anchor or pool[0], ranked, h, w, fit)
            pool = [match] if match else []
        elif not requested and (color or topic == 'color'):
            tone = color or next((c for c in colors if c in q), '') or (anchor.color if anchor else '')
            if tone:
                pool = [p for p in pool if harmony(tone, p.color) and
                        (not anchor or p.model_key != anchor.model_key)]
        context = dict(question=q, previous=previous, tone=color, occasion=where,
                       selection=asdict(search) if search else {},
                       explicit_size=target if requested else None,
                       focus=[anchor.name, anchor.color, anchor.size] if anchor else None,
                       fit={'0':'معمولی', '1':'آزاد', '-1':'جذب'}.get(str(fit)),
                       approximate_size=estimate(h,w,fit) if h and not requested else None, guide=guide)
        result = advice(provider, context, pool)
        if result:
            answer, picks = result
            return reply('هوش مصنوعی', (guide + ' ' + answer).strip(), pool if guide else picks,
                         base=color or (anchor.color if anchor else ''))
        provider = None
        mode += ' (سرویس در دسترس نیست)'
    if topic == 'price':
        pool = [anchor] if anchor and anchor.stock else mentioned or ranked
        if 'تخفیف' in q:
            pool = [p for p in pool if p.discount_percent]
        pool = sorted(pool, key=lambda p:p.final_price, reverse='گران' in q)
        if not pool:
            return reply(mode, 'در این انتخاب کالای موجودی پیدا نکردم.')
        first = pool[0]
        prefix = 'قیمت پس از تخفیف' if first.discount_percent else 'قیمت فعلی'
        return reply(mode, f'{prefix} {first.name} {first.final_price:,} تومان است.', pool[:3])
    if search and search.kind and (requested or topic == 'look'):
        # Only the filtered rows may appear in a local answer, including on model failure.
        from app.services.editorial import color_posts
        picks = color_posts(ranked)[:4]
        label = search.label()
        if len(picks) == 1:
            text = f'برای {label} این مدل رو ببین.'
        else:
            text = f'این چند مدل {label} رو کنار هم ببین.'
        if search.kind == 'شلوار' and where == 'استفاده روزمره':
            text = 'برای استفادهٔ روزمره این شلوار رو با یه تیشرت ساده و کتونی امتحان کن.'
        elif search.kind == 'شلوار' and office:
            text = 'برای محل کار این شلوار رو با یه بالاتنهٔ ساده و کفش بسته ست کن.'
        return reply(mode, text, picks)
    if topic == 'size' and not requested and h and (anchor or mentioned or ranked):
        answer, match = size_advice(anchor or (mentioned or ranked)[0], ranked,h,w,fit)
        return reply(mode,answer,[match] if match else [])
    if topic == 'size' and not requested and not provider:
        return reply(mode, 'برای پیشنهاد دقیق‌تر، محصول، قد، وزن و فیت دلخواهت را در فرم انتخاب کن.')
    base = color or next((c for c in colors if c in q), '') or (anchor.color if anchor else '')
    if topic == 'color' or color:
        if not base:
            return reply(mode, 'یک رنگ یا محصول انتخاب کن تا رنگ‌های هماهنگ را نشانت بدهم.')
        matches = [p for p in ranked if harmony(base,p.color) and
                   (not anchor or p.model_key != anchor.model_key)]
        kinds = [key for key in ('مکمل','خنثی','همرنگ') if key in q]
        if kinds:
            matches = [p for p in matches if harmony(base,p.color) in kinds]
        by_kind = {}
        for p in matches:
            by_kind.setdefault(harmony(base,p.color),p)
        picks = list(by_kind.values()) or matches[:3]
        answer = (f'برای {base} این ترکیب‌ها را امتحان کن. کنار هر کالا دلیل هماهنگی را نوشته‌ام.'
                  if picks else f'برای {base} رنگ هماهنگ موجود پیدا نکردم.')
        return reply(mode,answer,picks,base=base)
    size = estimate(h,w,fit) if h else None
    pool = ranked
    if requested:
        size = target
    elif size:
        pool = [p for p in pool if p.size.upper() in (size, FREE) or p.category in ('کمربند','کیف','شال و روسری','اکسسوری')]
    if office:
        from app.services.outfits import slot
        selections = {}
        for p in pool:
            selections.setdefault(slot(p), p)
        picks = list(selections.values())[:3]
        if not picks:
            return reply(mode, 'برای محل کار با این مشخصات گزینه‌ای پیدا نکردم.')
        names = ' و '.join(p.name for p in picks)
        return reply(mode, f'برای محل کار {names} رو پیشنهاد می‌کنم. برای ظاهر مرتب‌تر، فقط یک تکهٔ طرح‌دار انتخاب کن و بقیه رو ساده نگه دار.', picks)
    selected_mode, answer, chosen = suggestions(q,size,pool,provider)
    if not external:
        mode = selected_mode
    if topic == 'look' and not requested:
        lead = anchor or next((p for p in chosen if p in mentioned), None)
        looks = compose(ranked,scores,sales,lead)
        return reply(mode,answer,chosen,looks)
    return reply(mode,answer,chosen)


@stylist.post('/style/privacy')
def privacy():
    from flask import redirect, flash
    from app.services.interests import enable, forget, prune_guests
    action = request.form.get('action')
    if action == 'accept':
        prune_guests()
        enable()
        flash('پیشنهادهای شخصی فعال شدند.')
    elif action in ('decline', 'clear'):
        forget()
        flash('ثبت رفتار خاموش است و تاریخچهٔ پیشنهادها پاک شد.')
    else:
        abort(400)
    return redirect(url_for('shop.info', page='privacy') if request.form.get('privacy')
                    else url_for('stylist.style'))


@stylist.app_template_global()
def style_consent():
    from app.services.interests import history, profile_for, OFF
    profile = profile_for(g.user.id) if g.user else None
    return OFF not in profile.events if profile else history() is not None


@stylist.app_template_global()
def style_disabled():
    from app.services.interests import profile_for, OFF
    profile = profile_for(g.user.id) if g.user else None
    return profile is not None and OFF in profile.events


@stylist.get('/health/ai')
def ai_health():
    return jsonify(status='فعال' if provider_for(current_app.config) else 'غیرفعال')
