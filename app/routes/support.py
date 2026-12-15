import secrets
from flask import Blueprint, abort, g, jsonify, render_template, request, session
from app.extensions import db
from app.models import Conversation, Message
from app.routes.admin import admin_required

support = Blueprint('support', __name__)


@support.get('/admin/support')
@admin_required
def inbox():
    return render_template('support.html')


@support.get('/admin/threads')
@admin_required
def threads():
    return jsonify([dict(id=t.id, closed=t.closed, unread=t.unread)
                    for t in Conversation.query.order_by(Conversation.unread.desc(), Conversation.id.desc())])


@support.route('/admin/threads/<int:tid>', methods=['GET', 'POST'])
@admin_required
def respond(tid):
    return exchange(db.get_or_404(Conversation, tid), True)


@support.route('/support', methods=['GET', 'POST'])
def customer():
    owner = f'user:{g.user.id}' if g.user else session.get('guest')
    thread = Conversation.query.filter_by(owner=owner).first() if owner else None
    if not thread:
        if request.method == 'GET':
            return jsonify(messages=[], closed=False)
        if not owner:
            owner = session['guest'] = secrets.token_urlsafe(32)
        thread = Conversation(owner=owner)
        db.session.add(thread)
    return exchange(thread, False)


def exchange(thread, staff):
    if request.method == 'POST':
        action = request.form.get('action')
        if staff and action in ('close', 'open'):
            thread.closed = action == 'close'
        else:
            if thread.closed:
                abort(409)
            body = request.form.get('body', '').strip()
            if not 1 <= len(body) <= 1000:
                abort(400)
            thread.messages.append(Message(staff=staff, body=body))
        thread.unread = not staff
        db.session.commit()
    return jsonify(closed=thread.closed, messages=[
        dict(staff=m.staff, body=m.body, sent=m.sent.isoformat()) for m in thread.messages])
