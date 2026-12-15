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
            not path.startswith(('images/catalog/', 'images/cover.webp')) and
            (Path(current_app.static_folder) / path).is_file()):
        return 'static/' + path
    return None
