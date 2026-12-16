"""Store re-encoded storefront media outside the application tree."""
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from time import time_ns
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps


def category_slot(name):
    return 'category-' + sha256(name.encode()).hexdigest()


def directory():
    return Path(current_app.config.get('MEDIA_ROOT') or Path(current_app.instance_path) / 'media')


def save_image(slot, stream, folder=None):
    folder = folder or directory()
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
ITEM_FIELDS = {'collar': 'مدل یقه', 'sleeve': 'آستین', 'labels': 'برچسب‌ها با ویرگول، مانند ۱۰۰٪ نخ، پرفروش', 'model': 'کد مدل', 'season': 'فصل', 'fit': 'فیت لباس',
               'model_size': 'سایز تن مدل', 'features': 'ویژگی‌ها، هر مورد در یک خط',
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
        key = (*item.model_key, item.color)
        if key not in posts or (not posts[key].stock and item.stock):
            posts[key] = item
    return list(posts.values())


def color_target(items, selected):
    if selected.color == items[0].color:
        return selected
    available = [item for item in items if item.stock]
    return next((item for item in available if item.size == selected.size),
                (available or items)[0])


def gallery_files(pid):
    return sorted(directory().glob(f'gallery-{pid}-*.webp'))


@contextmanager
def append_gallery(pid, uploads):
    """Validate the entire batch before publishing. Undo additions on commit failure."""
    if not uploads:
        yield []
        return
    root = directory()
    root.mkdir(parents=True, exist_ok=True)
    prefix = f'gallery-{pid}-{time_ns()}-{uuid4().hex}'
    published = []
    with TemporaryDirectory(dir=root) as staging:
        for index, upload in enumerate(uploads):
            upload.stream.seek(0, 2)
            if upload.stream.tell() > 8 * 1024 * 1024:
                raise ValueError('هر عکس باید حداکثر ۸ مگابایت باشد.')
            upload.stream.seek(0)
            try:
                save_image(f'{prefix}-{index:04}', upload.stream, Path(staging))
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                raise ValueError(f'عکس شماره {index + 1} معتبر نیست یا بیش از ۲۰ مگاپیکسل است.') from exc
        try:
            for path in sorted(Path(staging).glob('*.webp')):
                target = root / path.name
                path.replace(target)
                published.append(target)
            yield [path.stem for path in published]
        except Exception:
            for path in published:
                path.unlink(missing_ok=True)
            raise


def gallery_entries(product, uploads):
    # Stable keys survive cache-busting URL changes. Ignore removed sources and
    # append newly discovered images in their original order.
    entries = {}
    if f'product-{product.id}' not in uploads and (local := photo(product.image_path)):
        entries['local'] = '/' + local
    entries.update(uploads)
    folder = Path(current_app.static_folder) / 'images' / str(product.id)
    for path in sorted(folder.glob('*')):
        if path.suffix.lower() in ('.jpg', '.jpeg', '.webp', '.png'):
            url = f'/static/images/{product.id}/{path.name}'
            if url not in entries.values():
                entries['file:' + path.name] = url
    ordered = {key: entries[key] for key in product.photo_order if key in entries}
    return ordered | entries


def current_photo_keys(product):
    root = directory()
    uploads = {path.stem: path for path in gallery_files(product.id)}
    for key in (f'product-{product.id}', f'back-{product.id}'):
        if (root / f'{key}.webp').is_file():
            uploads[key] = root / f'{key}.webp'
    return list(gallery_entries(product, uploads))


def set_photo_order(product, tokens, added):
    if not tokens:
        return
    allowed = set(current_photo_keys(product))
    new_keys = {f'new:{i}': key for i, key in enumerate(added)}
    requested = [new_keys.get(token, token) for token in tokens]
    if len(set(requested)) != len(requested) or set(requested) != allowed:
        raise ValueError('فهرست عکس‌ها تغییر کرده است. صفحه را تازه کنید و ترتیب را دوباره بررسی کنید.')
    product.photo_order = requested
