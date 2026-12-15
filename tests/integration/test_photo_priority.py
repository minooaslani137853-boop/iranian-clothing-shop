from app.extensions import db
from app.models import Product, User
from app.services.editorial import gallery_files
from tests.integration.test_gallery_storage import image


def test_reorder_validation_and_showcase_slots(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    client = app.test_client()
    admin = User(email='gallery@test.org', password_hash='unused', is_admin=True)
    db.session.add(admin)
    db.session.commit()
    client.get('/products')
    with client.session_transaction() as session:
        session['user_id'] = admin.id
        csrf = session['csrf_token']

    data = dict(name='کت', price_toman='500', stock='3', is_active='1', csrf_token=csrf)
    new = '/admin/products/new'
    assert client.post(new, data=dict(data, photos=[image(), image()],
                                      photos_order=['new:1', 'new:0'])).status_code == 302
    product = Product.query.one()
    pid = product.id
    initial = [path.stem for path in gallery_files(pid)]
    assert product.photo_order == initial[::-1]
    edit = f'/admin/products/{pid}/edit'
    for invalid in [[initial[0]] * 2, ['product-777', *initial], ['new:0', 'new:2']]:
        assert client.post(edit, data=dict(data, photos=[image()], photos_order=invalid)).status_code == 400
        assert [path.stem for path in gallery_files(pid)] == initial
        assert product.photo_order == initial[::-1]

    for kind in ('back', 'product'):
        slot = f'{kind}-{pid}'
        assert client.post('/admin/showcase', data=dict(csrf_token=csrf, slot=slot, photo=image())).status_code == 302
    assert product.photo_order[0] == f'product-{pid}'
    order = [initial[0], f'back-{pid}', initial[1], f'product-{pid}']
    assert client.post(edit, data=dict(data, photos_order=order)).status_code == 302
    assert product.photo_order == order
    assert client.post('/admin/showcase', data=dict(csrf_token=csrf, slot=f'product-{pid}', photo=image())).status_code == 302
    assert product.photo_order == [order[-1], *order[:-1]]
