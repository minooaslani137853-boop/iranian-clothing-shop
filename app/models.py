"""Relational entities; all monetary values are integer toman."""
from datetime import datetime, timezone
from secrets import token_urlsafe

from sqlalchemy import CheckConstraint

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def random_key():
    return token_urlsafe(32)


product_category = db.Table(
    'product_category',
    db.Column('product_id', db.ForeignKey('product.id', ondelete='CASCADE'), primary_key=True),
    db.Column('category_id', db.ForeignKey('category.id', ondelete='RESTRICT'), primary_key=True),
    db.Index('by_extra_category', 'category_id'),
)

category_department = db.Table(
    'category_department',
    db.Column('category_id', db.ForeignKey('category.id', ondelete='CASCADE'), primary_key=True),
    db.Column('department_id', db.ForeignKey('category.id', ondelete='RESTRICT'), primary_key=True),
    db.CheckConstraint('category_id != department_id', name='different_department'),
)


class Product(db.Model):
    extra_categories = db.relationship('Category', secondary=product_category)
    __tablename__ = 'product'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False, default='')
    specifications = db.Column(db.JSON, nullable=False, default=dict, server_default='{}')
    discount_percent = db.Column(db.Integer, nullable=False, default=0, server_default='0')

    @property
    def final_price(self):
        # Discount is rounded down to whole tomans, like the store coupon.
        return self.price_toman - self.price_toman * (self.discount_percent or 0) // 100

    photo_order = db.Column(db.JSON, nullable=False, default=list, server_default='[]')
    image_path = db.Column(db.Text, nullable=False, default='')
    price_toman = db.Column(db.Integer, nullable=False)
    category = db.Column(db.Text, nullable=False, default='')
    gender = db.Column(db.Text, nullable=False, default='', server_default='')

    @property
    def model_key(self):
        return self.category, self.name, self.gender

    @property
    def variant_label(self):
        return ' · '.join(filter(None, (self.color, self.size)))

    size = db.Column(db.Text, nullable=False, default='')
    color = db.Column(db.Text, nullable=False, default='')
    stock = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean(create_constraint=True, name='valid_active'), nullable=False, default=True)
    __table_args__ = (
        CheckConstraint("typeof(price_toman) = 'integer' AND price_toman >= 0", name='valid_price'),
        CheckConstraint("typeof(stock) = 'integer' AND stock >= 0", name='valid_stock'),
    )


class Cart(db.Model):
    __tablename__ = 'cart'
    id = db.Column(db.Text, primary_key=True, default=random_key)
    created_at = db.Column(db.Text, nullable=False, default=utc_now)
    items = db.relationship('CartItem', back_populates='cart', cascade='all, delete-orphan', passive_deletes=True)
    orders = db.relationship('CustomerOrder', back_populates='cart', passive_deletes='all')


class CartItem(db.Model):
    __tablename__ = 'cart_item'
    needs_size = db.Column(db.Boolean, nullable=False, default=False, server_default='0')
    cart_id = db.Column(db.Text, db.ForeignKey('cart.id', ondelete='CASCADE'), primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id', ondelete='RESTRICT'), primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    cart = db.relationship('Cart', back_populates='items')
    product = db.relationship('Product')
    __table_args__ = (CheckConstraint("typeof(quantity) = 'integer' AND quantity > 0", name='positive_quantity'),)


class CustomerOrder(db.Model):
    __tablename__ = 'customer_order'
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Text, db.ForeignKey('cart.id', ondelete='RESTRICT'), nullable=False)
    checkout_key = db.Column(db.Text, nullable=False, unique=True, default=random_key)
    tracking_code = db.Column(db.Text, nullable=False, unique=True, default=random_key)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='RESTRICT'), nullable=True)
    payment_provider = db.Column(db.Text, nullable=False, default='mock')
    payment_reference = db.Column(db.Text, nullable=True)
    recipient_name = db.Column(db.Text, nullable=False)
    phone = db.Column(db.Text, nullable=False)
    address = db.Column(db.Text, nullable=False)
    status = db.Column(db.Text, nullable=False, default='placed')
    total_toman = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.Text, nullable=False, default=utc_now)
    cart = db.relationship('Cart', back_populates='orders')
    items = db.relationship('OrderItem', back_populates='order', cascade='all, delete-orphan', passive_deletes=True)
    __table_args__ = (CheckConstraint("typeof(total_toman) = 'integer' AND total_toman >= 0", name='valid_total'),)


class OrderItem(db.Model):
    __tablename__ = 'order_item'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('customer_order.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id', ondelete='RESTRICT'), nullable=False)
    variant_label = db.Column(db.Text, nullable=False, default='', server_default='')
    product_name = db.Column(db.Text, nullable=False)
    unit_price_toman = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    order = db.relationship('CustomerOrder', back_populates='items')
    product = db.relationship('Product')
    __table_args__ = (
        CheckConstraint("typeof(unit_price_toman) = 'integer' AND unit_price_toman >= 0", name='valid_price'),
        CheckConstraint("typeof(quantity) = 'integer' AND quantity > 0", name='positive_quantity'),
    )

    @property
    def line_total_toman(self):
        return self.unit_price_toman * self.quantity


class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    is_admin = db.Column(db.Boolean(create_constraint=True, name='valid_admin'), nullable=False, default=False)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.Text, nullable=False, default=utc_now)

    def set_password(self, password):
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)


class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.ForeignKey('product.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.ForeignKey('user.id'), nullable=False)
    stars = db.Column(db.Integer, nullable=False)
    body = db.Column(db.Text, nullable=False)
    __table_args__ = (db.UniqueConstraint('product_id', 'user_id'),)


class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner = db.Column(db.Text, unique=True, nullable=False)
    closed = db.Column(db.Boolean, default=False)
    unread = db.Column(db.Boolean, default=True)
    messages = db.relationship('Message', order_by='Message.id')


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.ForeignKey('conversation.id'), nullable=False)
    staff = db.Column(db.Boolean, nullable=False)
    body = db.Column(db.Text, nullable=False)
    sent = db.Column(db.DateTime, server_default=db.func.now())


class Subscriber(db.Model):
    email = db.Column(db.String(254), primary_key=True)
    joined = db.Column(db.Text, default=utc_now, nullable=False)


class Category(db.Model):
    catalog_key = db.Column(db.Text)
    departments = db.relationship(
        'Category', secondary=category_department,
        primaryjoin=lambda: Category.id == category_department.c.category_id,
        secondaryjoin=lambda: Category.id == category_department.c.department_id,
        lazy='selectin', join_depth=1, order_by='Category.position')

    @property
    def parent_ids(self):
        return {d.id for d in self.departments} | ({self.parent_id} if self.parent_id else set())

    listing = db.Column(db.JSON, nullable=False, default=dict, server_default="{}")
    size_chart = db.Column(db.JSON, nullable=False, default=dict, server_default='{}')
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    parent_id = db.Column(db.ForeignKey('category.id'))
    icon = db.Column(db.Text, default='عمومی', nullable=False)
    color = db.Column(db.Text, default='#984238', nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    position = db.Column(db.Integer, default=0, nullable=False)
    family = db.Column(db.Integer, unique=True)
    sizes = db.Column(db.Text, default='M,L,S,XL,XXL', nullable=False)


class SeedEntry(db.Model):
    key = db.Column(db.Text, primary_key=True)
    product_id = db.Column(db.ForeignKey('product.id', ondelete='CASCADE'), nullable=False, unique=True)


class SpecificationList(db.Model):
    """One ordered list per field. An empty list is an intentional admin choice."""
    field = db.Column(db.String(32), primary_key=True)
    choices = db.Column(db.JSON, nullable=False)
    blend = db.Column(db.Text, nullable=False, default='')
    revision = db.Column(db.Integer, nullable=False, default=1)
    __mapper_args__ = {'version_id_col': revision}


class StyleHistory(db.Model):
    """Existence of this record represents explicit consent."""
    owner = db.Column(db.Text, primary_key=True)
    events = db.Column(db.JSON, nullable=False, default=list)
    updated = db.Column(db.Text, nullable=False, default=utc_now, onupdate=utc_now)
