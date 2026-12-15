"""Administrator-only product, inventory and fulfillment management."""
from functools import wraps
from pathlib import PurePosixPath

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.services.editorial import append_gallery, gallery_files
from app.models import CustomerOrder, Product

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


@admin.get('/products')
def products():
    return render_template('admin/products.html', products=db.session.scalars(db.select(Product).order_by(Product.id.desc())).all())


def product_values():
    values = {key: request.form.get(key, '').strip() for key in ('name', 'description', 'category', 'size', 'color', 'image_path')}
    if not values['name'] or len(values['name']) > 200:
        raise ValueError('نام محصول الزامی و حداکثر ۲۰۰ نویسه است.')
    if len(values['description']) > 5000 or any(len(values[k]) > 100 for k in ('category', 'size', 'color')):
        raise ValueError('توضیحات حداکثر ۵۰۰۰ و مشخصات حداکثر ۱۰۰ نویسه باشند.')
    path = values['image_path']
    if path and (len(path) > 300 or not path.startswith('images/') or '..' in PurePosixPath(path).parts or '\\' in path or '?' in path or '#' in path or PurePosixPath(path).suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.avif'}):
        raise ValueError('مسیر تصویر باید فایل محلی مانند images/product.webp باشد.')
    for field in ('price_toman', 'stock'):
        value = request.form.get(field, '').strip()
        if not value.isdecimal() or len(value) > 19 or not 0 <= int(value) <= MAX_INTEGER:
            raise ValueError('قیمت و موجودی باید عدد صحیح نامنفی باشند.')
        values[field] = int(value)
    values['is_active'] = request.form.get('is_active') == '1'
    return values


@admin.route('/products/new', methods=['GET', 'POST'])
def create_product():
    return edit_product_form(None)


@admin.route('/products/<int:product_id>/edit', methods=['GET', 'POST'])
def edit_product(product_id):
    return edit_product_form(db.get_or_404(Product, product_id))


def edit_product_form(product):
    error = None
    if request.method == 'POST':
        original = product
        try:
            values = product_values()
            if product is None:
                product = Product()
                db.session.add(product)
            for key, value in values.items():
                setattr(product, key, value)
            from app.services.catalog import register_existing
            register_existing()
            uploads = [f for f in request.files.getlist('photos') if f.filename]
            with append_gallery(product.id, uploads):
                db.session.commit()
        except ValueError as exc:
            db.session.rollback()
            product = original
            error = str(exc)
        else:
            flash('محصول با موفقیت ذخیره شد.', 'success')
            return redirect(url_for('admin.products'))
    from app.services.catalog import ordered
    choices = ordered()
    return render_template('admin/product_form.html', choices=choices, product=product, error=error), 400 if error else 200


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


@admin.route('/categories', methods=['GET', 'POST'])
def categories():
    import re
    from app.models import Category
    from app.services.catalog import ordered, ICONS, WEAR
    rows = ordered()
    by_id = {row.id: row for row in rows}
    if request.method == 'GET':
        counts = dict(db.session.query(Product.category, db.func.count(Product.id)).group_by(Product.category).all())
        return render_template('admin/categories.html', rows=rows, counts=counts, icons=ICONS, default_sizes=WEAR)
    form = request.form
    action = form.get('action')
    row = by_id.get(form.get('id', type=int))
    if not row and action != 'create':
        abort(404)
    if action == 'delete':
        if Product.query.filter_by(category=row.name).first() or any(c.parent_id == row.id for c in rows):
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
        parent = by_id.get(form.get('parent', type=int))
        if (not 1 <= len(name) <= 100 or icon not in ICONS or not re.fullmatch('#[a-fA-F0-9]{6}', color)
                or not 1 <= len(sizes) <= 100 or not all(s.strip() for s in sizes.split(','))
                or (form.get('parent') and (not parent or parent.parent_id or parent == row
                    or (row and any(c.parent_id == row.id for c in rows))))):
            abort(400)
        if action == 'create':
            row = Category(position=max((c.position for c in rows), default=-1)+1)
            db.session.add(row)
        elif row.name != name:
            Product.query.filter_by(category=row.name).update({Product.category: name})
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
        flash('ویترین به‌روز شد.')
        return redirect(url_for('admin.showcase'))
    return render_template('admin/showcase.html', slots=slots)


@admin.route('/details/<int:pid>', methods=['GET', 'POST'])
def edit_details(pid):
    from app.services.editorial import STORE_FIELDS, ITEM_FIELDS, details, write_details
    product = db.get_or_404(Product, pid) if pid else None
    fields = ITEM_FIELDS if pid else STORE_FIELDS
    if request.method == 'POST':
        values = {key: request.form.get(key, '').strip() for key in fields}
        if any(len(value) > 250 for value in values.values()):
            abort(400)
        write_details(pid, values)
        flash('اطلاعات ذخیره شد.')
        return redirect(request.path)
    return render_template('admin/details.html', item=product, fields=fields, values=details(pid))


@admin.post('/products/<int:product_id>/photos/<slot>/delete')
def delete_photo(product_id, slot):
    from app.services.editorial import directory
    db.get_or_404(Product, product_id)
    allowed = {f'product-{product_id}', f'back-{product_id}'}
    allowed.update(path.stem for path in gallery_files(product_id))
    if slot not in allowed:
        abort(404)
    (directory() / f'{slot}.webp').unlink(missing_ok=True)
    flash('عکس حذف شد.', 'success')
    return redirect(url_for('admin.edit_product', product_id=product_id))
