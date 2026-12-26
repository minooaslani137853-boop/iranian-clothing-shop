import json
from shutil import copyfile
from urllib.parse import urlparse
import pytest

from app.extensions import db
from app.models import Product
from app.services.style import OpenAIProvider
from tests.integration.test_orders import post
from tests.integration.test_stylist24 import wardrobe

pytestmark = pytest.mark.integration


def test_same_color_photos_and_cache(app, wardrobe, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    sibling = db.session.get(Product, 2)
    sibling.stock = 0
    db.session.commit()
    for pid in (2, 3):
        copyfile('app/static/images/catalog/7-1.webp', tmp_path / f'gallery-{pid}-first.webp')
    def item():
        return post(wardrobe, '/style', dict(question='هودی سایز M')).json['items'][0]
    choice = item()
    assert choice['id'] == 1 and choice['photo'].startswith('/media/gallery-2-first.webp?v=')
    assert choice['photo'] in wardrobe.get('/style').get_data(as_text=True)
    asset = wardrobe.get(choice['photo'])
    assert asset.cache_control.max_age == 86400 and 'Set-Cookie' not in asset.headers
    assert wardrobe.get(urlparse(choice['photo']).path).cache_control.no_store
    assert wardrobe.get('/style').cache_control.no_store
    assert wardrobe.get('/media/missing.webp?v=1').cache_control.no_store
    sibling.color = 'قرمز'
    db.session.commit()
    assert item()['photo'].startswith('/outline.svg')
    copyfile('app/static/images/catalog/7-1.webp', tmp_path / 'product-1.webp')
    assert item()['photo'].startswith('/media/product-1.webp?v=')
