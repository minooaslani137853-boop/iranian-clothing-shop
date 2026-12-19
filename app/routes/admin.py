"""Administrator-only product, inventory and fulfillment management."""
from contextlib import ExitStack
from functools import wraps
from pathlib import PurePosixPath

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.services.editorial import append_gallery, current_photo_keys, gallery_files, set_photo_order
from app.models import Category, CustomerOrder, Product
from app.services.departments import ROOTS, expanded_names
from app.services.product import MEASUREMENTS, chart_rows, item_info, read_chart, size_range
from app.services.editorial import ITEM_FIELDS
from app.services.catalog import FREE
from app.services.sizes import STANDARD, single_size, split_sizes

admin = Blueprint('admin', __name__, url_prefix='/admin')
MAX_INTEGER = 9223372036854775807
TRANSITIONS = {'paid': ('processing',), 'placed': ('processing',), 'mock_paid': ('processing',), 'processing': ('shipped',), 'shipped': ('delivered',), 'delivered': ()}
STATUS_LABELS = {'paid':'پرداخت‌شده','pending':'در انتظار تأیید بانک','placed': 'ثبت‌شده', 'mock_paid': 'پرداخت آزمایشی', 'processing': 'در حال آماده‌سازی', 'shipped': 'ارسال‌شده', 'delivered': 'تحویل‌شده'}


def admin_required(view):
    @wraps(view)
    def guarded(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('shop.login'))
        if not g.user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return guarded


@admin.before_request
@admin_required
def protect_all_routes():
    return None


@admin.get('/')
def dashboard():
    return render_template('admin/dashboard.html', product_count=db.session.scalar(db.select(db.func.count(Product.id))), order_count=db.session.scalar(db.select(db.func.count(CustomerOrder.id))))


GENDERS = ('زنانه', 'مردانه', 'یونیسکس')


@admin.get('/products')
def products():
    query = db.select(Product).order_by(Product.id.desc())
    if request.args.get('gender'):
        query = query.where(Product.gender == request.args['gender'])
    categories = {c.name: c for c in Category.query.order_by(Category.position, Category.id)}
    name = request.args.get('category')
    if name:
        allowed = [name]
        if name in categories:
            allowed += [c.name for c in categories.values() if categories[name].id in c.parent_ids]
        names = expanded_names(categories, allowed)
        query = query.where(db.or_(Product.category.in_(names),
                                   Product.extra_categories.any(Category.name.in_(names))))
    names = sorted(set(categories) | set(db.session.scalars(db.select(Product.category).distinct())))
    query = query.options(db.selectinload(Product.extra_categories))
    return render_template('admin/products.html', products=db.session.scalars(query).all(),
                           genders=GENDERS, names=names)


def specifications():
    from app.services.options import read_specs
    return read_specs(request.form)


def product_values(product):
    values = {key: request.form.get(key, '').strip() for key in
              ('name', 'description', 'category', 'size', 'color', 'image_path', 'gender')}
    if values['category'] == '__custom__':
        values['category'] = request.form.get('custom_category', '').strip()
        if not values['category']:
            raise ValueError('نام دسته جدید را وارد کنید.')
    if values['gender'] and values['gender'] not in GENDERS:
        raise ValueError('گروه پوشاک را انتخاب کنید.')
    if not values['name'] or len(values['name']) > 200:
        raise ValueError('نام محصول الزامی و حداکثر ۲۰۰ نویسه است.')
    if len(values['description']) > 5000 or any(len(values[k]) > 100 for k in ('category', 'size', 'color')):
        raise ValueError('توضیحات حداکثر ۵۰۰۰ و مشخصات حداکثر ۱۰۰ نویسه باشند.')
    path = values['image_path']
    if path and (len(path) > 300 or not path.startswith('images/') or '..' in PurePosixPath(path).parts or '\\' in path or '?' in path or '#' in path or PurePosixPath(path).suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.avif'}):
        raise ValueError('مسیر تصویر باید فایل محلی مانند images/product.webp باشد.')
    if 'size' in request.form:
        values['size'] = single_size(values['size'])
    discount = nonnegative(request.form.get('discount_percent', str(product.discount_percent if product else 0)))
    if discount > 100:
        raise ValueError('درصد تخفیف باید بین صفر و صد باشد.')
    values.update(numbers(''), discount_percent=discount,
                  specifications=item_info(product) | specifications())
    values['is_active'] = request.form.get('is_active') == '1'
    return values


def nonnegative(value):
    value = value.strip()
    if not value.isdecimal() or len(value) > 19 or int(value) > MAX_INTEGER:
        raise ValueError('قیمت و موجودی باید عدد صحیح نامنفی باشند.')
    return int(value)


def numbers(prefix):
    return {field: nonnegative(request.form.get(prefix + field, ''))
            for field in ('price_toman', 'stock')}


def extra_sizes(prefix):
    sizes = request.form.getlist(prefix + 'extra_size')
    stocks = request.form.getlist(prefix + 'extra_stock')
    if len(sizes) != len(stocks):
        abort(400)
    return list(zip(sizes, stocks))


def variant_rows():
    keys = request.form.getlist('variant')
    if len(set(keys)) != len(keys) or any(not k.isdecimal() or len(k) > 8 for k in keys):
        abort(400)
    return [dict(key=k, **{field: request.form.get(f'v{k}_{field}', '').strip()
                           for field in ('size', 'color', 'price_toman', 'stock')}) for k in keys]


def save_variants(product, values, rows):
    from app.services.catalog import register_existing
    links = list(product.extra_categories)
    if 'edit_categories' in request.form or 'extra_category' in request.form:
        ids = request.form.getlist('extra_category')
        valid = {str(c.id): c for c in Category.query.all() if c.catalog_key not in ROOTS}
        if any(i not in valid for i in ids):
            raise ValueError('دستهٔ انتخابی معتبر نیست.')
        links = [valid[i] for i in dict.fromkeys(ids)]
    links = [c for c in links if c.name != values['category']]
    entries = []
    seen = set()

    def add_color(item, fields, prefix):
        entries.append((item, fields, prefix + 'photos'))
        for size, stock in extra_sizes(prefix):
            extra = dict(fields, size=single_size(size), stock=nonnegative(stock), image_path='')
            entries.append((Product(), extra, None))

    add_color(product, values, '')
    for row in rows:
        prefix = f"v{row['key']}_"
        color = row['color']
        if not color or len(color) > 100:
            raise ValueError('برای هر ردیف رنگ را وارد کنید. رنگ حداکثر ۱۰۰ نویسه باشد.')
        variant = dict(values, color=color, size=single_size(row['size']), image_path='', **numbers(prefix))
        add_color(Product(), variant, prefix)

    for _, fields, _ in entries:
        pair = (fields['color'].casefold(), fields['size'].casefold())
        if pair in seen:
            raise ValueError('ترکیب رنگ و سایز تکراری است.')
        seen.add(pair)
    if values['size'] or len(entries) > 1:
        existing = Product.query.filter_by(name=values['name'], category=values['category'],
                                           gender=values['gender']).all()
        if any(other.id != product.id and (other.color.casefold(), other.size.casefold()) in seen
               for other in existing):
            raise ValueError('این رنگ و سایز قبلاً ثبت شده است. ردیف موجود را ویرایش کنید.')

    # Only update siblings in the original model and reject stale edits.
    if product.id:
        siblings = Product.query.filter_by(name=product.name, gender=product.gender,
                                           category=product.category).filter(Product.id != product.id)
        for sibling in siblings:
            if request.form.get('sync_model') == '1':
                sibling.extra_categories = [c for c in links if c.name != sibling.category]
                sibling.discount_percent = values['discount_percent']
                sibling.specifications = item_info(sibling) | specifications()
            name = f'inventory_{sibling.id}'
            if name in request.form:
                stock = nonnegative(request.form[name])
                previous = nonnegative(request.form.get(name + '_original', ''))
                if stock != previous:
                    if previous != sibling.stock:
                        raise ValueError('موجودی تغییر کرده است. صفحه را تازه کنید.')
                    sibling.stock = stock
    for item, fields, _ in entries:
        for key, value in fields.items():
            setattr(item, key, value)
        item.extra_categories = links
        db.session.add(item)
    register_existing()
    with ExitStack() as batch:
        for item, _, field in entries:
            if field is None:
                continue
            uploads = [f for f in request.files.getlist(field) if f.filename]
            added = batch.enter_context(append_gallery(item.id, uploads))
            set_photo_order(item, request.form.getlist(field + '_order'), added)
        db.session.commit()


@admin.route('/products/new', methods=['GET', 'POST'])
def create_product():
    return edit_product_form(None)


@admin.route('/products/<int:product_id>/edit', methods=['GET', 'POST'])
def edit_product(product_id):
    return edit_product_form(db.get_or_404(Product, product_id))


def edit_product_form(product):
    from app.services.catalog import FAMILIES, ordered, hidden
    rows = variant_rows()
    error = None
    if request.method == 'POST':
        try:
            save_variants(product or Product(), product_values(product), rows)
        except ValueError as exc:
            db.session.rollback()
            error = str(exc)
        else:
            flash('محصول با موفقیت ذخیره شد.', 'success')
            return redirect(url_for('admin.products'))
    available = [c for c in ordered() if c.catalog_key not in ROOTS]
    choices = {c.name: c.sizes for c in available}
    selected_ids = ([str(c.id) for c in product.extra_categories] if product else [])
    if request.method == 'POST' and 'edit_categories' in request.form:
        selected_ids = request.form.getlist('extra_category')
    for name, _, sizes, *_ in FAMILIES:
        if name != 'تیشرت' or 'تی‌شرت' not in choices:
            choices.setdefault(name, sizes)
    choices.setdefault('کفش', ','.join(size_range('کفش')))
    siblings = []
    if product:
        choices.setdefault(product.category, '')
        siblings = Product.query.filter_by(name=product.name, gender=product.gender,
                                           category=product.category).filter(Product.id != product.id).all()
    choices = {name: ','.join(split_sizes(sizes)) for name, sizes in choices.items()}
    options = ['XXS', 'XS', *STANDARD, 'XXXL', '4XL', FREE, *map(str, range(16, 65))]
    for sizes in choices.values():
        options.extend(split_sizes(sizes))
    if product and product.size:
        options.append(product.size)
    return render_template('admin/product_form.html', options=list(dict.fromkeys(options)),
                           fields=ITEM_FIELDS, specs=item_info(product), available_categories=available,
                           selected_ids=selected_ids, configured=set(c.name for c in available if c.catalog_key),
                           extra_sizes=extra_sizes, standard=STANDARD, free=FREE, choices=choices, inactive=hidden(), rows=rows,
                           genders=GENDERS, siblings=siblings, product=product, error=error), 400 if error else 200


@admin.post('/products/<int:product_id>/delete')
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)
    from app.services.editorial import directory
    uploaded = directory() / f"product-{product.id}.webp"
    db.session.delete(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return render_template('error.html', code=409, message='این محصول در سبد یا سفارش استفاده شده است؛ به جای حذف، آن را غیرفعال کنید.'), 409
    for path in gallery_files(product_id):
        path.unlink(missing_ok=True)
    uploaded.unlink(missing_ok=True)
    (directory() / f"swatch-{product_id}.webp").unlink(missing_ok=True)
    (directory() / f"back-{product_id}.webp").unlink(missing_ok=True)
    from app.services.editorial import details_path
    details_path(product_id).unlink(missing_ok=True)
    flash('محصول حذف شد.', 'success')
    return redirect(url_for('admin.products'))


@admin.get('/orders')
def orders():
    return render_template('admin/orders.html', purchases=db.session.scalars(db.select(CustomerOrder).order_by(CustomerOrder.id.desc())).all(), labels=STATUS_LABELS)


@admin.route('/orders/<int:order_id>', methods=['GET', 'POST'])
def order_detail(order_id):
    purchase = db.get_or_404(CustomerOrder, order_id)
    if request.method == 'POST':
        target = request.form.get('status', '')
        allowed_sources = [source for source, targets in TRANSITIONS.items() if target in targets]
        # Conditional update also rejects stale forms and concurrent transitions.
        result = db.session.execute(db.update(CustomerOrder).where(CustomerOrder.id == order_id, CustomerOrder.status.in_(allowed_sources)).values(status=target))
        if result.rowcount != 1:
            db.session.rollback()
            return render_template('error.html', code=409, message='تغییر وضعیت مجاز نیست یا سفارش قبلاً تغییر کرده است.'), 409
        db.session.commit()
        flash('وضعیت سفارش به‌روز شد.', 'success')
        return redirect(url_for('admin.order_detail', order_id=order_id))
    return render_template('admin/order.html', purchase=purchase, transitions=TRANSITIONS.get(purchase.status, ()), labels=STATUS_LABELS)


@admin.route('/categories/<int:cid>/chart', methods=['GET', 'POST'])
def category_chart(cid):
    from app.models import Category
    category = db.get_or_404(Category, cid)
    if request.method == 'POST':
        try:
            category.size_chart = read_chart(request.form)
        except ValueError as exc:
            return render_template('error.html', message=str(exc)), 400
        db.session.commit()
        flash('جدول سایز ذخیره شد.', 'success')
        return redirect(request.path)
    sizes = [*size_range(category.name), *split_sizes(category.sizes)]
    sizes.extend(p.size for p in Product.query.filter_by(category=category.name) if p.size)
    return render_template('admin/chart.html', category=category, columns=MEASUREMENTS,
                           rows=chart_rows(category, sizes))


@admin.route('/categories', methods=['GET', 'POST'])
def categories():
    import re
    from app.services.catalog import ordered, ICONS, WEAR
    rows = ordered()
    by_id = {row.id: row for row in rows}
    if request.method == 'GET':
        from collections import Counter
        counts = Counter()
        for item in Product.query.options(db.selectinload(Product.extra_categories)):
            counts.update({item.category, *(c.name for c in item.extra_categories)})
        return render_template('admin/categories.html', rows=rows, counts=counts, icons=ICONS, default_sizes=WEAR, roots=ROOTS)
    form = request.form
    action = form.get('action')
    row = by_id.get(form.get('id', type=int))
    if not row and action != 'create':
        abort(404)
    if action == 'delete':
        if (Product.query.filter(db.or_(Product.category == row.name, Product.extra_categories.any(Category.id == row.id))).first()
                or any(row.id in c.parent_ids for c in rows)):
            flash('ابتدا محصولات و زیردسته‌ها را جابه‌جا کنید.', 'error')
            return redirect(url_for('admin.categories'))
        db.session.delete(row)
    elif action == 'toggle':
        row.active = not row.active
    elif action in ('up', 'down'):
        i = rows.index(row)
        j = i + (1 if action == 'down' else -1)
        if 0 <= j < len(rows):
            rows[i], rows[j] = rows[j], rows[i]
            for pos, item in enumerate(rows):
                item.position = pos
    elif action in ('edit', 'create'):
        name = form.get('name', '').strip()
        icon = form.get('icon', 'عمومی')
        color = form.get('color', '#984238')
        sizes = form.get('sizes', WEAR).strip().replace('،', ',')
        if not all(s.strip() for s in sizes.split(',')):
            abort(400)
        sizes = ','.join(split_sizes(sizes))
        parent = by_id.get(form.get('parent', type=int))
        if (not 1 <= len(name) <= 100 or icon not in ICONS or not re.fullmatch('#[a-fA-F0-9]{6}', color)
                or not 1 <= len(sizes) <= 100 or not all(s.strip() for s in sizes.split(','))
                or (form.get('parent') and (not parent or parent.parent_ids or parent == row
                    or (row and any(row.id in c.parent_ids for c in rows))))):
            abort(400)
        if action == 'create':
            row = Category(position=max((c.position for c in rows), default=-1)+1)
            db.session.add(row)
        elif row.name != name:
            Product.query.filter_by(category=row.name).update({Product.category: name})
        if form.getlist('department') and any(c.parent_id == row.id for c in rows if c.parent_id):
            abort(400)
        if row.catalog_key in ROOTS and (parent or form.getlist('department')):
            abort(400)
        if 'edit_departments' in form:
            roots = {str(c.id):c for c in rows if c.catalog_key in ROOTS}
            selected = form.getlist('department')
            if any(key not in roots for key in selected):
                abort(400)
            row.departments = [roots[key] for key in dict.fromkeys(selected)]
        row.name, row.icon, row.color, row.sizes = name, icon, color, sizes
        row.parent_id = parent.id if parent else None
    else:
        abort(400)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash('نام دسته تکراری است یا دسته هنوز استفاده می‌شود.', 'error')
    else:
        flash('تغییرات دسته‌بندی ذخیره شد.', 'success')
    return redirect(url_for('admin.categories'))


@admin.route('/showcase', methods=['GET', 'POST'])
def showcase():
    from PIL import Image
    from app.services.catalog import ordered
    from app.services.editorial import category_slot, directory, save_image
    slots = {f'{key}-{i}': f'{title} {i}' for key, title, count in
             [('hero', 'اسلاید', 3), ('banner', 'بنر', 3)] for i in range(1, count + 1)}
    names = [c.name for c in ordered()] + [p for p, in db.session.query(Product.category).distinct() if p]
    slots.update({f"branch-{i}": f"شعبه {i}" for i in range(1, 7)})
    slots.update({f"menu-{i}": f"تصویر منو {name}" for i, name in enumerate(("زنانه", "مردانه", "اکسسوری"), 1)})
    slots.update({category_slot(name): name for name in names})
    slots.update({f"swatch-{p.id}": f"نمونه رنگ · {p.name} · {p.color} (#{p.id})"
                  for p in Product.query.filter(Product.color != '').all()})
    slots.update({f"back-{p.id}": f"عکس دوم · {p.name} (#{p.id})" for p in Product.query.all()})
    slots.update({f'product-{p.id}': f'{p.name} · {p.size} · {p.color} (#{p.id})'
                  for p in Product.query.all()})
    if request.method == 'POST':
        slot = request.form.get('slot')
        if slot not in slots:
            abort(400)
        if request.form.get('remove'):
            (directory() / f'{slot}.webp').unlink(missing_ok=True)
        else:
            try:
                uploads = request.files.getlist('photo')
                if len(uploads) > 1:
                    if not slot.startswith('product-'):
                        abort(400, description='فقط برای محصول می‌توانید چند عکس انتخاب کنید.')
                    pid = int(slot.split('-')[1])
                    with append_gallery(pid, uploads):
                        flash('عکس‌ها به گالری اضافه شدند.', 'success')
                    return redirect(url_for('admin.edit_product', product_id=pid))
                upload = request.files['photo']
                if upload.stream.seek(0, 2) > 8 * 1024 * 1024:
                    abort(400, description='هر عکس باید حداکثر ۸ مگابایت باشد.')
                upload.stream.seek(0)
                save_image(slot, upload.stream)
            except (OSError, ValueError, Image.DecompressionBombError):
                abort(400, description='تصویر معتبر تا ۲۰ مگاپیکسل انتخاب کنید.')
        if slot.startswith(('product-', 'back-')):
            kind, pid = slot.split('-')
            product = db.get_or_404(Product, int(pid))
            if product.photo_order:
                order = current_photo_keys(product)
                if slot in order:
                    order.remove(slot)
                    order.insert(0 if kind == 'product' else 1, slot)
                product.photo_order = order
                db.session.commit()
        flash('ویترین به‌روز شد.')
        return redirect(url_for('admin.showcase'))
    return render_template('admin/showcase.html', slots=slots)


@admin.route('/details/<int:pid>', methods=['GET', 'POST'])
def edit_details(pid):
    from app.services.editorial import STORE_FIELDS, details, write_details
    product = db.get_or_404(Product, pid) if pid else None
    fields = ITEM_FIELDS if pid else STORE_FIELDS
    if request.method == 'POST':
        if product:
            try:
                product.specifications = item_info(product) | specifications()
            except ValueError:
                abort(400)
            db.session.commit()
        else:
            values = {key: request.form.get(key, '').strip() for key in fields}
            if any(len(value) > 250 for value in values.values()):
                abort(400)
            write_details(pid, values)
        flash('اطلاعات ذخیره شد.')
        return redirect(request.path)
    return render_template('admin/details.html', item=product, fields=fields, values=item_info(product) if product else details(pid))


@admin.post('/products/<int:product_id>/photos/<slot>/delete')
def delete_photo(product_id, slot):
    from app.services.editorial import directory
    product = db.get_or_404(Product, product_id)
    allowed = {f'product-{product_id}', f'back-{product_id}'}
    allowed.update(path.stem for path in gallery_files(product_id))
    if slot not in allowed:
        abort(404)
    (directory() / f'{slot}.webp').unlink(missing_ok=True)
    if slot in product.photo_order:
        product.photo_order = [key for key in product.photo_order if key != slot]
        db.session.commit()
    flash('عکس حذف شد.', 'success')
    return redirect(url_for('admin.edit_product', product_id=product_id))


@admin.route('/categories/<int:cid>/listing', methods=['GET', 'POST'])
def listing(cid):
    from app.models import Category
    category = db.get_or_404(Category, cid)
    fields = {'title': 'عنوان سئو', 'description': 'توضیح سئو', 'guide': 'راهنمای خرید'}
    for i in range(1, 4):
        for key, label in [('question', 'پرسش'), ('answer', 'پاسخ'), ('banner', 'متن بنر'),
                           ('link', 'مسیر لینک'), ('image', 'مسیر تصویر')]:
            fields[f'{key}{i}'] = f'{label} {i}'
    if request.method == 'POST':
        data = {k: request.form.get(k, '').strip() for k in fields}
        for key, value in data.items():
            if len(value) > (5000 if key == 'guide' else 500):
                abort(400)
            if value and key.startswith(('link', 'image')):
                if not value.startswith('/') or value.startswith('//') or '\\' in value or any(ord(c)<32 for c in value):
                    abort(400)
        for i in range(1, 4):
            if bool(data[f'question{i}']) != bool(data[f'answer{i}']):
                abort(400)
        from uuid import uuid4
        from PIL import Image
        from app.services.editorial import directory, save_image

        with ExitStack() as rollback:
            for i in range(1, 4):
                upload = request.files.get(f'photo{i}')
                if not upload:
                    continue
                if upload.stream.seek(0, 2) > 8 * 1024 * 1024:
                    abort(400, description='هر عکس باید حداکثر ۸ مگابایت باشد.')
                upload.stream.seek(0)
                slot = f'listing-{cid}-{uuid4().hex}'
                try:
                    save_image(slot, upload.stream)
                except (OSError, ValueError, Image.DecompressionBombError):
                    abort(400, description='تصویر معتبر تا ۲۰ مگاپیکسل انتخاب کنید.')
                rollback.callback((directory() / f'{slot}.webp').unlink, missing_ok=True)
                data[f'image{i}'] = url_for('shop.media_file', slot=slot)
            category.listing = data
            db.session.commit()
            rollback.pop_all()
        flash('محتوای دسته ذخیره شد.')
        return redirect(url_for('admin.categories'))
    return render_template('admin/listing.html', category=category, fields=fields)


@admin.app_template_global()
def specification_fields(specs):
    from app.services.options import form_fields
    return form_fields(specs, request.form)


@admin.route('/options', methods=['GET', 'POST'])
def options():
    from sqlalchemy.orm.exc import StaleDataError
    from app.services.options import edit_choices, vocabulary

    lists = vocabulary()
    key = request.values.get('field', 'season')
    if key not in lists:
        abort(400)
    row = lists[key]
    if request.method == 'POST':
        if request.form.get('revision', type=int) != row.revision:
            abort(409, description='فهرست تغییر کرده است. صفحه را تازه کنید.')
        try:
            edit_choices(row, request.form.get('action'), request.form.get('old'),
                         request.form.get('value', '').strip())
            db.session.commit()
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), 'error')
            return render_template('admin/options.html', fields=ITEM_FIELDS, row=row), 400
        except (IntegrityError, StaleDataError):
            db.session.rollback()
            abort(409)
        flash('فهرست ذخیره شد.', 'success')
        return redirect(url_for('admin.options', field=key))
    return render_template('admin/options.html', fields=ITEM_FIELDS, row=row)
