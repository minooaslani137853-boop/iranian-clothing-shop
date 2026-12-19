"""Persian storefront and session authentication."""
from app.services.catalog import ordered, hidden, visible, ICONS
from app.services.departments import ROOTS, menu, expanded_names, belongs
from app.services.product import MEASUREMENTS, chart_rows, item_info, product_options, related
from app.services.sizes import persian, size_options, split_sizes
from app.services.offer import public_offer
from app.services.editorial import details, ITEM_FIELDS, color_posts, color_target
import hmac
import re
import secrets
import unicodedata

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.services.interests import record, leave_guest
from app.models import Product, User, Review, Category

shop = Blueprint('shop', __name__)
DUMMY_HASH = generate_password_hash('not-a-real-user-password')


def normalize(value):
    return unicodedata.normalize('NFKC', value).translate(str.maketrans('يك', 'یک')).strip().casefold()


@shop.before_app_request
def prepare_request():
    g.user = db.session.get(User, session['user_id']) if session.get('user_id') else None
    if (g.user and g.user.is_admin and request.endpoint in
            {'admin.showcase', 'admin.create_product', 'admin.edit_product'}):
        request.max_content_length = 64 * 1024 * 1024
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    if request.method == 'POST':
        token = request.form.get('csrf_token', '')
        if not hmac.compare_digest(token.encode('utf-8'), session['csrf_token'].encode('utf-8')):
            abort(400, description='درخواست نامعتبر است؛ صفحه را تازه کنید.')


@shop.route('/')
def index():
    return redirect(url_for('shop.products'))


@shop.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        email = request.form.get('email', '').strip().casefold()
        password = request.form.get('password', '')
        if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            error = 'ایمیل معتبر وارد کنید.'
        elif not 8 <= len(password) <= 128:
            error = 'رمز عبور باید بین ۸ تا ۱۲۸ نویسه باشد.'
        else:
            user = User(email=email)
            user.set_password(password)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                error = 'این ایمیل قبلاً ثبت شده است.'
            else:
                cart_id = session.get('cart_id')
                leave_guest()
                session.clear()
                if cart_id:
                    session['cart_id'] = cart_id
                session['user_id'] = user.id
                return redirect(url_for('shop.products'))
    return render_template('auth.html', registering=True, error=error), 400 if error else 200


@shop.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form.get('email', '').strip().casefold()
        password = request.form.get('password', '')
        user = db.session.scalar(db.select(User).where(User.email == email))
        valid = check_password_hash(user.password_hash if user else DUMMY_HASH, password) if len(password) <= 128 else False
        if user and valid:
            cart_id = session.get('cart_id')
            leave_guest()
            session.clear()
            if cart_id:
                session['cart_id'] = cart_id
            session['user_id'] = user.id
            return redirect(url_for('shop.products'))
        error = 'ایمیل یا رمز عبور نادرست است.'
    return render_template('auth.html', registering=False, error=error), 400 if error else 200


@shop.post('/logout')
def logout():
    leave_guest()
    session.clear()
    return redirect(url_for('shop.products'))


@shop.get('/products')
def products():
    from app.services.listing import FACETS, filter_cards, rank
    filters = {k: request.args.get(k, '').strip() for k in
               ('q', 'category', 'min_price', 'max_price', 'saved', *FACETS)}
    disabled = hidden()
    enabled = db.and_(Product.is_active.is_(True), Product.category.not_in(disabled))
    categories = {c.name: c for c in ordered() if c.name not in disabled}
    current = categories.get(filters['category'])
    parents = [c for c in categories.values() if current and c.id in current.parent_ids]
    department = categories.get(request.args.get('department'))
    if current and current.catalog_key in ROOTS:
        department = current
    elif department not in parents or department.catalog_key not in ROOTS:
        department = None
    parent = department if department in parents else (parents[0] if len(parents)==1 else None)
    if current and request.method == 'GET':
        record('category', current.name)
    content = current.listing if current else {}
    error = None
    bounds = {}
    for key in ('min_price', 'max_price'):
        value = filters[key]
        if value:
            try:
                number = int(value)
                if number < 0 or number > 9223372036854775807:
                    raise ValueError
                bounds[key] = number
            except ValueError:
                error = 'قیمت باید عدد صحیح نامنفی باشد.'
    if bounds.get('min_price', 0) > bounds.get('max_price', 9223372036854775807):
        error = 'حداقل قیمت نباید بیشتر از حداکثر باشد.'
    groups = {}
    query = db.select(Product).where(enabled).order_by(Product.id).options(db.selectinload(Product.extra_categories))
    rows = list(db.session.scalars(query))
    for row in rows:
        groups.setdefault(row.model_key, []).append(row)
    names = {p.category for p in rows if p.category}
    names.update(c.name for p in rows for c in p.extra_categories if c.name in categories)
    used_parents = {pid for n in names if n in categories for pid in categories[n].parent_ids}
    options = dict(category=[n for n,c in categories.items() if c.catalog_key or n in names or c.id in used_parents]
                   + sorted(names - categories.keys()))
    children = [c.name for c in categories.values() if current and current.id in c.parent_ids]
    parent_ids = {parent.id} if parent else {c.id for c in parents}
    related = [c.name for c in categories.values() if c != current and
               (c.parent_ids & parent_ids if parent_ids else not c.parent_ids)]
    related.extend(sorted(names - categories.keys() - {filters['category']}))
    if filters['category']:
        selected_names = [filters['category']] + ([] if request.args.get('exact') else children)
        allowed = expanded_names(categories, selected_names) - disabled
        rows = [p for p in rows if belongs(p, allowed)]
        if department:
            rows = [p for p in rows if p.gender in ('', 'یونیسکس', department.catalog_key)]
    ceiling = max([1, *bounds.values(), *(p.final_price for p in rows)])
    if filters['q']:
        term = normalize(filters['q'])
        rows = [p for p in rows if term in normalize(p.name + ' ' + p.description)]
    if filters['saved']:
        rows = [p for p in rows if p.id in session.get('saved', [])]
    specs = {p.id: item_info(p) for p in rows}
    from app.services.options import vocabulary
    matches, counts = filter_cards(rows, specs, filters, bounds, vocabulary())
    home = landing(matches) if not request.args else None
    cards = [] if error else rank(matches, request.args.get('sort', 'special') if request.args else None)
    shown = min(len(cards), 24 * max(1, request.args.get('page', 1, type=int)))
    products = cards if home else cards[:shown]
    schema = {'@context': 'https://schema.org', '@type': 'ItemList', 'numberOfItems': len(cards),
              'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': p.name,
                                   'url': url_for('shop.product_detail', product_id=p.id, _external=True)}
                                  for i, p in enumerate(products, 1)]}
    from app.services.outfits import outfits
    looks = outfits(rows) if home else []
    return render_template('products.html', groups=groups, looks=looks, products=products, categories=categories,
                           icons=ICONS, options=options, promo=public_offer(), home=home, recent={p.id for p in rows[-4:]},
                           filters=filters, error=error, facets=FACETS, counts=counts, ceiling=ceiling,
                           specs=specs, children=children, related=related, parent=parent, department=department, content=content,
                           title=content.get('title') or filters['category'], body=content.get('description'),
                           total=len(cards), shown=shown, schema=schema), 400 if error else 200


@shop.get('/products/<int:product_id>')
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if product is None or not visible(product):
        abort(404)
    variants = Product.query.filter_by(name=product.name, category=product.category, gender=product.gender, is_active=True).all()
    if request.args.get('view') == 'card':
        recent = db.session.scalars(db.select(Product.id).where(
            Product.is_active, Product.category.not_in(hidden())).order_by(Product.id.desc()).limit(4))
        return render_template('card.html', product=product, specs={product.id: item_info(product)}, recent=set(recent),
                               shelf=request.args.get('shelf') == '1', promo=public_offer(),
                               groups={product.model_key: variants})
    if request.method == 'GET':
        record('view', product.id)
    from app.models import CartItem
    same_color = sorted((p for p in variants if p.color == product.color), key=lambda p: p.id)
    # Catalog links ask for a choice. A direct link to a specific secondary SKU
    # or a size chip already identifies a size.
    requested = request.args.get('size')
    selected = bool(product.stock and (
        len({p.size for p in variants}) == 1 or requested == product.size or
        (requested is None and not request.args.get('choose') and product != same_color[0])))
    in_cart = db.session.get(CartItem, (session['cart_id'], product.id)) if session.get('cart_id') else None
    remaining = max(0, product.stock - (in_cart.quantity if in_cart else 0)) if selected else 0
    info = item_info(product)
    if product != same_color[0]:
        info = item_info(same_color[0]) | info
    gallery = storefront()['product_gallery'](product, variants)
    groups = {}
    catalog = Product.query.filter(Product.is_active, Product.category.not_in(hidden())).order_by(Product.id).all()
    for item in catalog:
        groups.setdefault(item.model_key, []).append(item)
    similar, outfit, collections = related(product, catalog)
    from app.services.outfits import outfits
    reviews = Review.query.filter(Review.product_id.in_([p.id for p in variants])).order_by(Review.id.desc()).all()
    rating = sum(r.stars for r in reviews) / len(reviews) if reviews else None
    category = Category.query.filter_by(name=product.category).first()
    defaults = split_sizes(category.sizes) if category and category.catalog_key else None
    options = product_options(variants, product, defaults)
    extras = [c for c in product.extra_categories if c.name not in hidden()]
    return render_template(
        'product.html', similar=similar, outfit=outfit, looks=outfits(catalog, product), collections=collections,
        groups=groups, info=info, selected=selected, remaining=remaining,
        available=any(p.stock for p in same_color), fields=ITEM_FIELDS, recent=set(),
        gallery=gallery, product=product, variants=variants, reviews=reviews, rating=rating, extras=extras,
        choices=options, chart=chart_rows(category, options), measurements=MEASUREMENTS,
        has_chart=bool(category and category.size_chart), model_id=min(p.id for p in variants),
        multi=len({p.size for p in variants}) > 1)


@shop.app_errorhandler(404)
def not_found(_error):
    return render_template('error.html', code=404, message='صفحه یا محصول یافت نشد.'), 404


@shop.app_errorhandler(400)
def bad_request(_error):
    return render_template('error.html', message='درخواست نامعتبر است؛ اطلاعات را بررسی و صفحه را تازه کنید.'), 400


@shop.post('/products/<int:pid>/save')
def save(pid):
    Product.query.filter(Product.id == pid, Product.is_active, Product.category.not_in(hidden())).first_or_404()
    saved = session.get('saved', [])
    record('unfavorite' if pid in saved else 'favorite', pid)
    session['saved'] = [i for i in saved if i != pid] if pid in saved else (saved + [pid])[-100:]
    return redirect(url_for('shop.product_detail', product_id=pid))


@shop.post('/products/<int:pid>/review')
def review(pid):
    if not g.user:
        abort(403)
    Product.query.filter(Product.id == pid, Product.is_active, Product.category.not_in(hidden())).first_or_404()
    stars = request.form.get('stars', type=int)
    body = request.form.get('body', '').strip()
    if stars not in range(1, 6) or not 1 <= len(body) <= 600:
        abort(400)
    row = Review.query.filter_by(product_id=pid, user_id=g.user.id).first() or Review(product_id=pid, user_id=g.user.id)
    row.body, row.stars = body, stars
    db.session.add(row)
    db.session.commit()
    return redirect(url_for('shop.product_detail', product_id=pid))


@shop.get('/info/<page>')
def info(page):
    pages = {
        'blog': ('بلاگ پوشه | لایه‌پوشی شهری', 'از یک تیشرت ساده شروع کن. پیراهن آزاد را با دکمه‌های باز روی آن بپوش و آستینش را تا آرنج برگردان. برای تعادل، شلوار راسته و کیفی هم‌رنگ تیشرت انتخاب کن.'),
        'about': ('درباره ما', 'پوشه فروشگاه پوشاک ایرانی است. لباس‌ها را بر اساس رنگ، اندازه و بودجه کنار هم ببینید و انتخاب‌های دلخواه را ذخیره کنید.'),
        'contact': ('تماس با ما', 'برای پیگیری خرید از پشتیبانی پایین صفحه استفاده کنید. کد پیگیری سفارش را بنویسید و اطلاعات بانکی نفرستید.'),
        'privacy': ('حریم خصوصی', 'ایمیل و رمز هش‌شده برای ورود، نام و تلفن و نشانی برای تحویل، و پیام‌ها برای رسیدگی به درخواست‌ها ذخیره می‌شوند. کوکی نشست، سبد و علاقه‌مندی‌ها را به مرورگر شما پیوند می‌دهد. روی دستگاه مشترک خارج شوید و داده‌های سایت را پاک کنید. نظر محصول عمومی است؛ مشخصات شخصی ننویسید. در صورت فعال بودن سرویس هوشمند، پرسش و مشخصات کالاها برای ارائه‌دهنده ارسال می‌شود. اطلاعات بانکی را فقط در درگاه وارد کنید. برای دسترسی، اصلاح، لغو عضویت خبرنامه یا حذف داده‌ها با پشتیبانی تماس بگیرید. سوابق لازم برای رسیدگی مالی و قانونی ممکن است باقی بمانند.'),
        'terms': ('قوانین خرید', 'قیمت‌ها به تومان است. موجودی هنگام ثبت بررسی می‌شود. برای درخواست تغییر یا لغو، پیش از ارسال با پشتیبانی تماس بگیرید. پیش از پرداخت، رنگ، اندازه، نشانی و مبلغ نهایی را بررسی کنید. زمان و شیوه تحویل را از پشتیبانی بپرسید. پرداخت آزمایشی موجب برداشت وجه یا ارسال واقعی نمی‌شود. برای مغایرت، آسیب یا تردید درباره اصالت، کد سفارش و شرح مشکل را در گفت‌وگو ثبت کنید. تا دریافت راهنمای بازگشت، کالا و برچسب را سالم نگه دارید. مهلت انصراف در موارد مشمول قانون تجارت الکترونیکی حداقل هفت روز کاری از تحویل است. محدودیت‌های بهداشتی و استثناهای قانونی اعمال می‌شوند. هزینه برگشت در انصراف عادی با خریدار است. در مغایرت، فروشگاه هزینه برگشت را می‌پردازد. بازپرداخت پس از بررسی از مسیر پرداخت پیگیری می‌شود.'),
        'faq': ('سؤالات متداول', 'خرید مهمان ممکن است؟ بله. سفارش را کجا ببینم؟ با همان مرورگر به سفارش‌ها بروید. برای انتخاب سایز، مشخصات هر مدل را بررسی کنید.'),
    }
    if page not in pages:
        abort(404)
    return render_template('info.html', title=pages[page][0], body=pages[page][1], page=page)


@shop.post('/newsletter')
def newsletter():
    from app.models import Subscriber
    from flask import flash
    email = request.form.get('email', '').strip().casefold()
    if len(email) > 254 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        abort(400)
    db.session.add(Subscriber(email=email))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
    flash('عضویت شما در خبرنامه پوشه ثبت شد.', 'success')
    return redirect('/')


def landing(products):
    from app.models import OrderItem, CustomerOrder
    available = {p.id: p for p in products if p.stock}
    sales = (db.session.query(OrderItem.product_id, db.func.sum(OrderItem.quantity))
             .join(CustomerOrder).filter(CustomerOrder.status.in_(['paid', 'processing', 'shipped', 'delivered']))
             .group_by(OrderItem.product_id).order_by(db.func.sum(OrderItem.quantity).desc()))
    reviews = (db.session.query(Review, Product).join(Product)
               .filter(Product.id.in_(available.keys())).order_by(Review.id.desc()).limit(3).all())
    latest = color_posts(reversed(available.values()))
    models = list(dict.fromkeys(p.model_key for p in latest))[:4]
    return dict(best=color_posts(available[i] for i, _ in sales if i in available)[:4],
                latest=[p for p in latest if p.model_key in models], voices=reviews)


@shop.get('/media/<slot>.webp')
def media_file(slot):
    from flask import send_from_directory
    from app.services.editorial import directory
    return send_from_directory(directory(), slot + '.webp')


@shop.app_context_processor
def storefront():
    from app.models import Cart
    from app.routes.orders import total
    from app.services.editorial import directory, category_slot, gallery_entries
    cart = db.session.get(Cart, session['cart_id']) if session.get('cart_id') else None
    media = {}
    for p in directory().glob('*.webp'):
        try:
            media[p.stem] = url_for('shop.media_file', slot=p.stem, v=p.stat().st_mtime_ns)
        except FileNotFoundError:
            continue

    galleries = {}
    for key in sorted(media):
        if key.startswith('gallery-'):
            galleries.setdefault(key.split('-')[1], []).append(key)

    def ordered_images(p):
        keys = [f'product-{p.id}', f'back-{p.id}', *galleries.get(str(p.id), [])]
        return gallery_entries(p, {key: media[key] for key in keys if key in media})

    def upload_slots(p):
        return [key for key in ordered_images(p) if key in media]

    def product_gallery(p, variants=()):
        urls = list(ordered_images(p).values())
        if not urls:
            for other in variants:
                if other.id != p.id and other.color == p.color:
                    urls = product_gallery(other)
                    if urls:
                        break
        return list(dict.fromkeys(urls))

    def picture(p):
        return next(iter(product_gallery(p)), '')

    def color_photo(p, variants):
        return next(iter(product_gallery(p, variants)), '')

    def alternate(p, variants=()):
        urls = product_gallery(p, variants)
        return urls[1] if len(urls) > 1 else ''

    store = details()
    has_branches = any(value for key, value in store.items() if key.startswith("branch-"))
    # Error templates must also render while a legacy store awaits upgrade-db.
    from sqlalchemy import inspect
    schema = inspect(db.session.connection())
    ready = schema.has_table('category') and any(
        c['name'] == 'catalog_key' for c in schema.get_columns('category'))
    all_categories = ordered() if ready else []
    inactive = hidden(all_categories)
    return dict(department_menu=menu([c for c in all_categories if c.name not in inactive]),
                installed_departments=any(c.catalog_key in ROOTS for c in all_categories),
                category_icons=ICONS, size_options=size_options, persian=persian, ordered_images=ordered_images, upload_slots=upload_slots, product_gallery=product_gallery, color_photo=color_photo, color_target=color_target, store=store, has_branches=has_branches, alternate=alternate, media=media, category_slot=category_slot, picture=picture,
                bag_count=sum(i.quantity for i in cart.items) if cart else 0,
                bag_total=total(cart) if cart else 0)


@shop.get('/outline.svg')
def outline():
    from flask import Response
    path = ICONS.get(request.args.get('category'), ICONS['عمومی'])
    return Response(f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="620" '
                    f'viewBox="-12 -19 48 62"><path d="{path}" stroke="#505050" '
                    'stroke-width=".45" stroke-linejoin="round" fill="none"/></svg>',
                    mimetype='image/svg+xml')
