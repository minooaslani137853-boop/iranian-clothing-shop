from io import BytesIO

from PIL import Image

from app.extensions import db
from app.models import Product, User
from app.services.editorial import gallery_files


def image():
    stream = BytesIO()
    Image.new('RGB', (24, 32), 'green').save(stream, 'PNG')
    stream.seek(0)
    return stream, 'same.png'


def test_gallery_validation_and_ownership(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    client = app.test_client()
    user = User(email='gallery@example.org', is_admin=True, password_hash='unused')
    db.session.add(user)
    db.session.commit()
    client.get('/products')
    with client.session_transaction() as session:
        session['user_id'] = user.id
        csrf = session['csrf_token']
    data = dict(name='کت', price_toman='500', stock='3', is_active='1', csrf_token=csrf)
    url = '/admin/products/new'
    assert client.post(url, data=dict(data, photos=[image(), (BytesIO(b'bad'), 'bad.jpg')])).status_code == 400
    assert Product.query.count() == 0 and not list(tmp_path.iterdir())
    assert client.post(url, data=dict(data, photos=[image(), image()])).status_code == 302
    pid = Product.query.one().id
    initial = gallery_files(pid)
    assert len(initial) == 2
    assert client.post('/admin/showcase', data=dict(slot=f'product-{pid}', csrf_token=csrf, photo=[image(), image()])).status_code == 302
    assert len(gallery_files(pid)) == 4 and gallery_files(pid)[:2] == initial
    assert client.post(url, data=data).status_code == 302
    other = Product.query.filter(Product.id != pid).one()
    assert client.post(f'/admin/products/{other.id}/photos/{initial[0].stem}/delete', data=dict(csrf_token=csrf)).status_code == 404
    assert initial[0].exists()
    assert client.post(f'/admin/products/{pid}/delete', data=dict(csrf_token=csrf)).status_code == 302
    assert not gallery_files(pid)
