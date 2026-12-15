from io import BytesIO

from PIL import Image
from app.extensions import db
from app.models import Product, User


def test_public_details_and_secondary_image(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    client = app.test_client()
    p = Product(name='کت', price_toman=500, stock=1)
    user = User(email='staff@example.org', is_admin=True, password_hash='unused')
    db.session.add_all([p, user])
    db.session.commit()
    url = f'/admin/details/{p.id}'
    assert client.get(url).status_code == 302
    with client.session_transaction() as session:
        session['user_id'] = user.id
        csrf = session['csrf_token']
    assert client.post(url, data={'model': 'X-12'}).status_code == 400
    assert client.post(url, data=dict(model='X-12', csrf_token=csrf)).status_code == 302
    assert client.post('/admin/details/0', data={'branch-2': 'نشانی نمونه', 'csrf_token': csrf}).status_code == 302
    payload = BytesIO()
    Image.new('RGB', (20, 20), 'black').save(payload, 'PNG')
    payload.seek(0)
    data = dict(slot=f'back-{p.id}', photo=(payload,'back.png'), csrf_token=csrf)
    assert client.post('/admin/showcase', data=data).status_code == 302
    html = app.test_client().get(f'/products/{p.id}').get_data(as_text=True)
    assert 'X-12' in html and 'نشانی نمونه' in html and f'/media/back-{p.id}.webp' in html
