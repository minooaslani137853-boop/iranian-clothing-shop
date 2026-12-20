"""Opt-in local signals. Do not retain prompts, measurements or customer details."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from flask import g, session

from app.extensions import db
from app.models import StyleHistory, Product, CustomerOrder, OrderItem, random_key
from app.services.options import parts

WEIGHTS = {'category': 1, 'view': 2, 'favorite': 4, 'cart': 5, 'purchase': 8}
PAID = ('mock_paid', 'paid', 'processing', 'shipped', 'delivered')


def owner():
    return f'user:{g.user.id}' if g.user else session.get('style_guest')


def history():
    key = owner()
    return db.session.get(StyleHistory, key) if key else None


def enable():
    if history():
        return
    if not g.user:
        session['style_guest'] = 'guest:' + random_key()
    row = StyleHistory(owner=owner(), events=[])
    db.session.add(row)
    # Import only previously settled purchases belonging to this account/cart.
    scope = (CustomerOrder.user_id == g.user.id if g.user else
             db.and_(CustomerOrder.user_id.is_(None), CustomerOrder.cart_id == session.get('cart_id','')))
    ids = db.session.scalars(db.select(OrderItem.product_id).join(CustomerOrder)
                             .where(scope, CustomerOrder.status.in_(PAID))
                             .order_by(OrderItem.id.desc()).limit(40)).all()
    row.events = [['purchase', i] for i in reversed(ids)]
    session.pop('style_declined', None)
    db.session.commit()


def forget():
    key = owner()
    if key:
        db.session.execute(db.delete(StyleHistory).where(StyleHistory.owner == key))
        db.session.commit()
    session.pop('style_guest', None)
    session['style_declined'] = True


def leave_guest():
    if not g.user and session.get('style_guest'):
        forget()


def record(kind, *values, commit=True):
    row = history()
    if row is None:
        return
    events = row.events
    if kind == 'unfavorite':
        events = [event for event in events if event != ['favorite', values[0]]]
    else:
        events = events + [[kind, value] for value in values]
    row.events = events[-100:]
    if commit:
        db.session.commit()


def prune_guests():
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    db.session.execute(db.delete(StyleHistory).where(
        StyleHistory.owner.like('guest:%'), StyleHistory.updated < cutoff))
    db.session.commit()


def attributes(p):
    for key, value in [('category', p.category), ('color', p.color), ('price', p.final_price // 500000)]:
        if value != '':
            yield key, value
    for label in parts('labels', p.specifications.get('labels', '')):
        yield 'label', label


def interests(events, products):
    scores = Counter()
    for kind, value in events:
        if kind == 'category':
            scores['category', value] += WEIGHTS[kind]
        elif value in products:
            for attr in attributes(products[value]):
                scores[attr] += WEIGHTS[kind]
    return scores


def personal_shelf(products):
    if not g.user:
        return []
    row = history()
    if not row or not row.events:
        return []
    catalog = {p.id:p for p in products}
    scores = interests(row.events, catalog)
    bought = {catalog[i].model_key for kind,i in row.events if kind == 'purchase' and i in catalog}

    def affinity(p):
        return sum(scores[a] for a in attributes(p) if a[0] != 'price')

    picks = {}
    for p in sorted(products, key=affinity, reverse=True):
        if p.stock > 0 and p.model_key not in bought and affinity(p):
            picks.setdefault(p.model_key, p)
            if len(picks) == 4:
                break
    return list(picks.values())
