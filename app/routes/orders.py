"""Session-owned carts and atomic mock checkout."""
from app.services.catalog import visible, hidden
from app.services.offer import public_offer
from app.services.interests import record, saved_for, sync_saved
from app.services.limits import limit
import re
import secrets

from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Cart, CartItem, CustomerOrder, OrderItem, Product, StyleHistory, User
from app.services.payments import PaymentError, PaymentRequest, PendingPayment, ZarinpalGateway

orders = Blueprint('orders', __name__)
MAX_INTEGER = 9223372036854775807


def get_cart():
    cart = db.session.get(Cart, session.get('cart_id', ''))
    if cart is None:
        cart = Cart()
        db.session.add(cart)
        db.session.commit()
        session['cart_id'] = cart.id
    return cart


def snapshot(cart):
    return [[item.product_id, item.quantity, item.product.final_price, item.product.color, item.product.size] for item in sorted(cart.items, key=lambda i: i.product_id)]


def total(cart):
    subtotal = sum(item.quantity * item.product.final_price for item in cart.items)
    return subtotal - subtotal // 10 if session.get('discount') and current_app.config.get('DISCOUNT_CODE') and (not current_app.config.get('PUBLIC_OFFER_UNTIL') or public_offer()) else subtotal


def error(message, status=400):
    return render_template('error.html', message=message), status


def quantity_value():
    value = request.form.get('quantity', '').strip()
    if not value.isdecimal():
        raise ValueError
    result = int(value)
    if not 1 <= result <= MAX_INTEGER:
        raise ValueError
    return result


@orders.get('/cart')
def cart_page():
    cart = get_cart()
    return render_template('cart.html', cart=cart, total=total(cart))


@orders.post('/cart/items')
def add_item():
    try:
        quantity = quantity_value()
        product_id = int(request.form.get('product_id', ''))
        if not 0 < product_id <= MAX_INTEGER:
            raise ValueError
    except ValueError:
        return error('محصول یا تعداد نامعتبر است.')
    cart = get_cart()
    product = db.session.get(Product, product_id)
    item = db.session.get(CartItem, (cart.id, product_id))
    count = quantity + (item.quantity if item else 0)
    if not product or not visible(product) or count > product.stock:
        return error('محصول فعال نیست یا موجودی کافی نیست.')
    size = request.form.get('size')
    if size is None:
        # Old clients can identify a single-size product by its ID alone.
        multiple = Product.query.filter_by(name=product.name, category=product.category,
                                           gender=product.gender,
                                           is_active=True).filter(Product.size != product.size).first()
        if multiple:
            return error('لطفاً سایز را انتخاب کنید')
    elif size != product.size:
        return error('سایز انتخابی معتبر نیست.')
    if request.form.get('color', product.color) != product.color:
        return error('رنگ انتخابی معتبر نیست.')
    if item:
        if item.needs_size:
            return error('ردیف قدیمی را از سبد حذف و سایز را دوباره انتخاب کنید.')
        item.quantity = count
    else:
        db.session.add(CartItem(cart=cart, product=product, quantity=count))
    record('cart', product.id, commit=False)
    db.session.commit()
    session.pop('checkout', None)
    return redirect(url_for('orders.cart_page'))


@orders.post('/cart/items/<int:product_id>/update')
def update_item(product_id):
    cart = get_cart()
    item = next((i for i in cart.items if i.product_id == product_id), None)
    if item is None:
        abort(404)
    try:
        quantity = quantity_value()
    except ValueError:
        return error('تعداد باید عدد صحیح مثبت باشد.')
    if not visible(item.product) or quantity > item.product.stock:
        return error('موجودی کافی نیست.')
    item.quantity = quantity
    db.session.commit()
    session.pop('checkout', None)
    return redirect(url_for('orders.cart_page'))


@orders.post('/cart/items/<int:product_id>/delete')
def delete_item(product_id):
    cart = get_cart()
    item = next((i for i in cart.items if i.product_id == product_id), None)
    if item is None:
        abort(404)
    db.session.delete(item)
    db.session.commit()
    session.pop('checkout', None)
    return redirect(url_for('orders.cart_page'))


@orders.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart = get_cart()
    if request.method == 'GET':
        if any(i.needs_size for i in cart.items):
            return error('ردیف قدیمی را از سبد حذف و سایز را دوباره انتخاب کنید.')
        if not cart.items:
            return error('سبد خرید خالی است.')
        session['checkout'] = {'key': secrets.token_urlsafe(32), 'snapshot': snapshot(cart), 'amount': total(cart)}
        return render_template('checkout.html', cart=cart, total=total(cart), checkout_key=session['checkout']['key'])
    pending = session.get('checkout')
    if not pending or request.form.get('checkout_key') != pending['key']:
        return error('برای تأیید مبلغ، صفحه تکمیل خرید را دوباره باز کنید.', 409)

    def invalid_checkout(message):
        return render_template('checkout.html', cart=cart, total=total(cart),
                               checkout_key=pending['key'], checkout_error=message), 400

    name = request.form.get('recipient_name', '').strip()
    address = request.form.get('address', '').strip()
    phone = request.form.get('phone', '').strip().translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))
    if not 1 <= len(name) <= 100 or not 1 <= len(address) <= 1000 or not re.fullmatch(r'09[0-9]{9}', phone):
        return invalid_checkout('نام، نشانی و تلفن همراه معتبر وارد کنید.')
    cart_id = cart.id
    user_id = g.user.id if g.user else None
    email = password_hash = None
    if not g.user:
        limit('auth', 12, 300)
        email = request.form.get('email', '').strip().casefold()
        password = request.form.get('password', '')

        if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            return invalid_checkout('ایمیل معتبر وارد کن.')
        if not 8 <= len(password) <= 128:
            return invalid_checkout('رمز حساب باید بین ۸ تا ۱۲۸ نویسه باشه.')
        # Hash or check outside the SQLite write lock. Recheck identity under the lock.
        account = User.query.filter_by(email=email).one_or_none()
        if account:
            if not account.check_password(password):
                return invalid_checkout('ایمیل یا رمز حساب درست نیست. اگر قبلاً ثبت‌نام کردی، رمز همون حساب رو وارد کن.')
            user_id = account.id
        else:
            account = User(email=email)
            account.set_password(password)
        password_hash = account.password_hash
    # Discard read transaction and acquire the SQLite write lock before re-reading.
    db.session.rollback()
    try:
        db.session.execute(text('BEGIN IMMEDIATE'))
        existing = db.session.scalar(db.select(CustomerOrder).where(CustomerOrder.checkout_key == pending['key'], CustomerOrder.cart_id == cart_id))
        if existing:
            reference = existing.tracking_code
            db.session.rollback()
            return redirect(url_for('orders.confirmation', tracking_code=reference))
        cart = db.session.get(Cart, cart_id)
        if not cart.items or snapshot(cart) != pending['snapshot']:
            db.session.rollback()
            return error('سبد یا قیمت تغییر کرده است؛ مبلغ تازه را دوباره تأیید کنید.', 409)
        blocked = hidden()
        if any(i.needs_size or i.product.category in blocked or not i.product.is_active or i.quantity > i.product.stock for i in cart.items):
            db.session.rollback()
            return error('موجودی کافی نیست؛ سبد را اصلاح کنید.', 409)
        amount = total(cart)
        if amount != pending.get('amount', amount):
            db.session.rollback()
            return error('مبلغ تغییر کرد. دوباره تأیید کنید.', 409)
        if amount > MAX_INTEGER:
            db.session.rollback()
            return error('مبلغ سفارش بیش از حد مجاز است.')
        if not g.user:
            current = User.query.filter_by(email=email).one_or_none()
            if user_id is None and current is None:
                current = User(email=email, password_hash=password_hash)
                db.session.add(current)
                db.session.flush()
                user_id = current.id
            elif not current or current.id != user_id or current.password_hash != password_hash:
                db.session.rollback()
                return error('حساب تغییر کرده است. دوباره وارد شو و پرداخت را ادامه بده.', 409)
            if session.get('style_guest'):
                db.session.execute(db.delete(StyleHistory).where(StyleHistory.owner == session['style_guest']))
        saved = list(dict.fromkeys(saved_for(user_id) + session.get('saved', [])))[-100:]
        sync_saved(user_id, saved, checkout=True)
        receipt = current_app.extensions['payment_gateway'].pay(PaymentRequest(amount, pending['key']))
        if receipt.amount_toman != amount or not receipt.reference or not receipt.provider:
            raise PaymentError('Receipt mismatch')
        purchase = CustomerOrder(cart=cart, user_id=user_id, checkout_key=pending['key'], recipient_name=name, phone=phone, address=address, total_toman=amount, status='pending' if isinstance(receipt, PendingPayment) else 'mock_paid', payment_provider=receipt.provider, payment_reference=receipt.reference)
        for item in list(cart.items):
            purchase.items.append(OrderItem(product=item.product, variant_label=item.product.variant_label, product_name=item.product.name, unit_price_toman=item.product.final_price, quantity=item.quantity))
            item.product.stock -= item.quantity
            db.session.delete(item)
        db.session.add(purchase)
        if g.user and purchase.status == 'mock_paid':
            record('purchase', *(item.product.id for item in purchase.items), commit=False)
        db.session.commit()
        if not g.user:
            session.clear()
            session.update(user_id=user_id, cart_id=cart_id, checkout=pending, saved=saved)
        session.pop('discount', None)
        if isinstance(receipt, PendingPayment):
            return redirect('https://www.zarinpal.com/pg/StartPay/' + receipt.authority)
        return redirect(url_for('orders.confirmation', tracking_code=purchase.tracking_code))
    except PaymentError:
        db.session.rollback()
        return error('پرداخت ناموفق بود؛ دوباره تلاش کنید.', 502)
    except SQLAlchemyError:
        db.session.rollback()
        return error('ثبت سفارش ممکن نشد؛ دوباره تلاش کنید.', 503)


def owned_orders():
    if g.user:
        return db.select(CustomerOrder).where(CustomerOrder.user_id == g.user.id)
    return db.select(CustomerOrder).where(CustomerOrder.cart_id == session.get('cart_id', ''), CustomerOrder.user_id.is_(None))


@orders.get('/orders')
def history():
    purchases = db.session.scalars(owned_orders().order_by(CustomerOrder.id.desc())).all()
    return render_template('orders.html', purchases=purchases)


@orders.get('/orders/<tracking_code>')
def confirmation(tracking_code):
    purchase = db.session.scalar(owned_orders().where(CustomerOrder.tracking_code == tracking_code))
    if purchase is None:
        abort(404)
    return render_template('confirmation.html', purchase=purchase)


@orders.post('/discount')
def discount():
    code = request.form.get('code', '').strip()
    if code and (code != current_app.config.get('DISCOUNT_CODE') or (current_app.config.get('PUBLIC_OFFER_UNTIL') and not public_offer())):
        return error('کد تخفیف معتبر نیست.')
    session['discount'] = bool(code)
    session.pop('checkout', None)
    return redirect(url_for('orders.cart_page'))


@orders.get('/payment/return')
def bank_return():
    gateway = current_app.extensions['payment_gateway']
    authority = request.args.get('Authority', '')
    if not isinstance(gateway, ZarinpalGateway) or not re.fullmatch('[A-Za-z0-9]{36}', authority):
        abort(400)
    purchase = CustomerOrder.query.filter_by(payment_provider='zarinpal', payment_reference=authority).first_or_404()
    if purchase.status != 'pending':
        return redirect(url_for('orders.history'))
    if request.args.get('Status') != 'OK':
        return error('پرداخت تأیید نشد. برای بررسی رزرو با پشتیبانی تماس بگیرید.', 409)
    amount, oid = purchase.total_toman, purchase.id
    db.session.rollback()
    try:
        receipt = gateway.verify(amount, authority)
    except PaymentError:
        return error('تأیید بانکی انجام نشد. با پشتیبانی تماس بگیرید.', 502)
    changed = db.session.execute(db.update(CustomerOrder).where(
        CustomerOrder.id == oid, CustomerOrder.status == 'pending',
        CustomerOrder.payment_reference == authority,
        CustomerOrder.total_toman == amount).values(status='paid', payment_reference=receipt.reference))
    if changed.rowcount and db.session.scalar(owned_orders().where(CustomerOrder.id == oid)):
        record('purchase', *(item.product_id for item in purchase.items), commit=False)
    db.session.commit()
    return redirect(url_for('orders.history'))


@orders.post('/cart/outfit')
def add_outfit():
    """Validate all variants against one locked stock snapshot before any changes."""
    try:
        ids = [int(value) for value in request.form.getlist('item')]
    except ValueError:
        abort(400)
    if not (2 <= len(ids) <= 4 and len(set(ids)) == len(ids) and all(0 < i <= MAX_INTEGER for i in ids)):
        abort(400)
    cart_id = get_cart().id
    db.session.rollback()
    db.session.execute(text('BEGIN IMMEDIATE'))
    cart = db.session.get(Cart, cart_id)
    products = Product.query.filter(Product.id.in_(ids), Product.is_active,
                                    Product.category.not_in(hidden())).all()
    existing = {item.product_id: item for item in cart.items}
    if len(products) != len(ids) or any(
        p.stock < 1 or (p.id in existing and
                        (existing[p.id].needs_size or existing[p.id].quantity >= p.stock))
        for p in products
    ):
        db.session.rollback()
        return error('موجودی ست تغییر کرده است. هیچ کالایی اضافه نشد.', 409)
    for p in products:
        if p.id in existing:
            existing[p.id].quantity += 1
        else:
            db.session.add(CartItem(cart=cart, product=p, quantity=1))
    record('cart', *ids, commit=False)
    db.session.commit()
    session.pop('checkout', None)
    return redirect(url_for('orders.cart_page'))
