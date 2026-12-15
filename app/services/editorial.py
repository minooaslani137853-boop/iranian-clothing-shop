"""Store re-encoded storefront media outside the application tree."""
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps


def category_slot(name):
    return 'category-' + sha256(name.encode()).hexdigest()


def directory():
    return Path(current_app.config.get('MEDIA_ROOT') or Path(current_app.instance_path) / 'media')


def save_image(slot, stream):
    folder = directory()
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / f'{uuid4().hex}.tmp'
    try:
        with Image.open(stream, formats=('JPEG', 'PNG', 'WEBP')) as source:
            if source.width * source.height > 20000000:
                raise ValueError
            image = ImageOps.exif_transpose(source)
            image.thumbnail((2400, 2400))
            image.save(temporary, 'WEBP', quality=88)
        temporary.replace(folder / f'{slot}.webp')
    finally:
        temporary.unlink(missing_ok=True)


def photo(path):
    if (path and path.startswith('images/') and '..' not in path and
            not path.startswith(('images/catalog/', 'images/cover.webp'))):
        return 'static/' + path
    return None


STORE_FIELDS = {'phone': 'تلفن', 'email': 'ایمیل'}
STORE_FIELDS.update({f'branch-{i}': f'نام و نشانی شعبه {i}' for i in range(1, 7)})
ITEM_FIELDS = {'model': 'کد مدل', 'season': 'فصل', 'fit': 'مناسب برای',
               'material': 'نوع و جنس پارچه', 'wash': 'شست‌وشو', 'iron': 'اتو',
               'dry': 'خشک کردن', 'bleach': 'سفیدکننده', 'guide': 'راهنمای سایز'}


def details_path(pid):
    return directory() / f'details-{pid}.json'


def details(pid=0):
    import json
    try:
        return json.loads(details_path(pid).read_text())
    except FileNotFoundError:
        return {}


def write_details(pid, values):
    import json
    directory().mkdir(parents=True, exist_ok=True)
    path = details_path(pid)
    temporary = directory() / f'{uuid4().hex}.tmp'
    temporary.write_text(json.dumps(values, ensure_ascii=False))
    temporary.replace(path)


def color_posts(products):
    """Retain the first position of a color, preferring a purchasable size."""
    posts = {}
    for item in products:
        key = (item.category, item.name, item.color)
        if key not in posts or (not posts[key].stock and item.stock):
            posts[key] = item
    return list(posts.values())


def color_target(items, selected):
    if selected.color == items[0].color:
        return selected
    available = [item for item in items if item.stock]
    return next((item for item in available if item.size == selected.size),
                (available or items)[0])
