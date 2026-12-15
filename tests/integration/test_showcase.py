from io import BytesIO

from app.extensions import db
from app.models import User


def test_reject_uploads(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    client = app.test_client()
    user = User(email='user@example.org', password_hash='unused')
    db.session.add(user)
    db.session.commit()
    client.get('/products')
    with client.session_transaction() as session:
        session['user_id'] = user.id
        token = session['csrf_token']
    assert client.get('/admin/showcase').status_code == 403
    user.is_admin = True
    db.session.commit()
    for slot in ('hero-1', '../outside'):
        data = dict(csrf_token=token, slot=slot, photo=(BytesIO(b'<svg/>'), 'test.jpg'))
        assert client.post('/admin/showcase', data=data).status_code == 400
    assert not list(tmp_path.glob('*.webp'))
