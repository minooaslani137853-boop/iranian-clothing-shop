import re
import secrets
from io import BytesIO
from pathlib import Path

from flask import Blueprint, abort, current_app, g, jsonify, render_template, request, send_from_directory, session, url_for
from PIL import Image, ImageOps

from app.extensions import db
from app.models import Conversation, Message
from app.routes.admin import admin_required

support = Blueprint('support', __name__)

# A reserved record prefix keeps existing text messages and databases compatible.
# The token only names a private file. The download checks the thread on every read.
ATTACHMENT = re.compile(r'^\x1ephoto:([a-f0-9]{32})\n')


def owner_key():
    return f'user:{g.user.id}' if g.user else session.get('guest')


def photo_dir():
    return Path(current_app.config.get('SUPPORT_ROOT', Path(current_app.instance_path) / 'support'))


def encode_photo(upload):
    data = upload.read(4 * 1024 * 1024 + 1)
    if len(data) > 4 * 1024 * 1024:
        abort(413)
    try:
        with Image.open(BytesIO(data), formats=('JPEG', 'PNG', 'WEBP')) as source:
            if source.width * source.height > 12000000 or getattr(source, 'is_animated', False):
                abort(413)
            source.thumbnail((1400, 1400))
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.info.clear()
            output = BytesIO()
            image.save(output, 'WEBP', quality=84)
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        abort(415)


@support.get('/support/photos/<int:mid>')
def photo(mid):
    message = db.get_or_404(Message, mid)
    thread = db.get_or_404(Conversation, message.conversation_id)
    match = ATTACHMENT.match(message.body)
    if not match or not ((g.user and g.user.is_admin) or thread.owner == owner_key()):
        abort(404)
    return send_from_directory(photo_dir(), match[1] + '.webp', mimetype='image/webp')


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
    owner = owner_key()
    thread = Conversation.query.filter_by(owner=owner).first() if owner else None
    if not thread:
        if request.method == 'GET':
            return jsonify(messages=[], closed=False)
        if not owner:
            owner = session['guest'] = secrets.token_urlsafe(32)
        thread = Conversation(owner=owner)
    return exchange(thread, False)


def as_message(message):
    match = ATTACHMENT.match(message.body)
    result = dict(id=message.id, staff=message.staff, body=message.body, sent=message.sent.isoformat())
    if match:
        result.update(body=message.body[match.end():], photo=url_for('support.photo', mid=message.id))
    return result


def exchange(thread, staff):
    if request.method == 'POST':
        action = request.form.get('action')
        path = None
        if staff and action in ('close', 'open'):
            thread.closed = action == 'close'
        else:
            if thread.closed:
                abort(409)
            body = request.form.get('body', '').strip()
            upload = request.files.get('photo')
            if len(body) > 1000 or '\x1e' in body or (not body and not upload):
                abort(400)
            if upload:
                data = encode_photo(upload)
                token = secrets.token_hex(16)
                path = photo_dir() / (token + '.webp')
                body = f'\x1ephoto:{token}\n{body}'
            thread.messages.append(Message(staff=staff, body=body))
        thread.unread = not staff
        db.session.add(thread)
        try:
            if path:
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.write_bytes(data)
            db.session.commit()
        except Exception:
            db.session.rollback()
            if path:
                path.unlink(missing_ok=True)
            raise
    return jsonify(closed=thread.closed, messages=[as_message(m) for m in thread.messages])
