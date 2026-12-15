from io import BytesIO

from PIL import Image

from app.extensions import db
from app.models import Product, User


def test_studio_rollback_and_gender_isolation(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    client = app.test_client()
    admin = User(email='studio@test.org', password_hash='unused', is_admin=True)
    db.session.add(admin)
    db.session.commit()
    client.get('/products')
    with client.session_transaction() as session:
        session['user_id'] = admin.id
        token = session['csrf_token']
    url = '/admin/products/new'
    row = dict(name='مدل جدید', size='S', color='آبی', gender='زنانه', stock='3',
               category='__custom__', custom_category='بارانی', price_toman='450000',
               csrf_token=token, is_active='1')
    extra = dict(variant='1', v1_color='مشکی', v1_stock='1', v1_size='S', v1_price_toman='500000')
    primary = BytesIO()
    Image.new('RGB', (32, 32), 'blue').save(primary, 'PNG')
    primary.seek(0)
    files = dict(photos=(primary, 'first.png'), v1_photos=(BytesIO(b'invalid'), 'second.png'))
    assert client.post(url, data={**row, **extra, **files}).status_code == 400
    assert Product.query.count() == 0
    assert not list(tmp_path.glob('*.webp'))
    assert client.post(url, data={**row, **extra, 'v1_color': 'آبی'}).status_code == 400
    assert client.post(url, data={**row, 'gender': 'invalid'}).status_code == 400
    assert client.post(url, data=row).status_code == 302
    product = Product.query.one()
    edit = f'/admin/products/{product.id}/edit'
    assert client.post(edit, data={**row, **extra}).status_code == 302
    assert client.post(edit, data={**row, **extra}).status_code == 400
    assert client.post(url, data={**row, 'gender': 'مردانه', 'color': 'نارنجی'}).status_code == 302
    assert Product.query.count() == 3
    assert product.category == 'بارانی'
    page = client.get(f'/products/{product.id}').get_data(as_text=True)
    assert 'data-tone="مشکی"' in page and 'data-tone="نارنجی"' not in page
    page = client.get('/products', query_string={'gender':'مردانه'}).get_data(as_text=True)
    assert 'data-tone="نارنجی"' in page and 'data-tone="مشکی"' not in page
