from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from app.extensions import db
from app.models import Conversation, Message, User
from tests.integration.test_upgrades import post

pytestmark = pytest.mark.integration
PHOTO = Path('app/static/images/catalog/10-15.webp')


def test_support_photo_is_private_and_two_way(app, tmp_path):
    app.config.update(SUPPORT_ROOT=tmp_path / 'support', MAX_CONTENT_LENGTH=65536)
    guest, other, staff = app.test_client(), app.test_client(), app.test_client()
    post(staff, '/register', email='support@example.org', password='testing-only')
    User.query.one().is_admin = True
    db.session.commit()
    assert guest.post('/support', data={'photo': (BytesIO(PHOTO.read_bytes()), 'image.webp')}).status_code == 400
    result = post(guest, '/support', body='سایز؟', photo=(BytesIO(PHOTO.read_bytes()), 'image.webp'))
    assert result.status_code == 200
    message = result.json['messages'][0]
    assert message['body'] == 'سایز؟' and not message['staff']
    path = message['photo']
    assert other.get(path).status_code == 404
    assert staff.get(path).status_code == 200
    response = guest.get(path)
    assert 'no-store' in response.headers['Cache-Control']
    assert Image.open(BytesIO(response.data)).format == 'WEBP'
    assert len(list((tmp_path / 'support').iterdir())) == 1
    reply = post(staff, '/admin/threads/1', photo=(BytesIO(PHOTO.read_bytes()), 'image.webp'))
    photo = reply.json['messages'][-1]
    assert photo['staff'] and photo['body'] == ''
    assert guest.get(photo['photo']).status_code == 200
    assert other.get(photo['photo']).status_code == 404
    post(staff, '/admin/threads/1', action='close')
    assert post(guest, '/support', photo=(BytesIO(PHOTO.read_bytes()), 'image.webp')).status_code == 409
    assert Message.query.count() == 2


def test_reject_invalid_attachments(app, tmp_path):
    app.config['SUPPORT_ROOT'] = tmp_path / 'support'
    c = app.test_client()
    assert post(c, '/support', photo=(BytesIO(b'not an image'), 'fake.jpg')).status_code == 415
    assert post(c, '/support', photo=(BytesIO(b'x' * (4 * 1024 * 1024 + 1)), 'big.png')).status_code == 413
    assert not (tmp_path / 'support').exists()
    assert not Conversation.query.count()
