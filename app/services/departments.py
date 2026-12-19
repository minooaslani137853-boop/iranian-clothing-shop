"""Install the standard categories without replacing legacy names or product IDs."""
from app.extensions import db
from app.models import Category
from app.services.catalog import FREE, WEAR, ordered

ROOTS = ('زنانه', 'مردانه')
WOMEN = ROOTS[:1]
CLOTHES = WEAR + ',XS,XXXL'
TROUSERS = '40,38,42,44,46,36,48,50'
# The key survives later admin renames. Only missing definitions are installed.
DEFAULTS = {
    'تاپ': ('#B45E74', CLOTHES, WOMEN),
    'تی‌شرت': ('#456E85', CLOTHES, ROOTS),
    'پیراهن': ('#556881', CLOTHES, ROOTS),
    'بلوز': ('#985377', CLOTHES, WOMEN),
    'هودی و سوییشرت': ('#446C62', CLOTHES, ROOTS),
    'ژاکت و کت': ('#725644', CLOTHES, ROOTS),
    'پالتو': ('#62566D', CLOTHES, ROOTS),
    'شلوار': ('#43566D', TROUSERS, ROOTS),
    'شلوار جین': ('#36588C', '30,28,29,31,32,33,34,36,38,40,42,44,46', ROOTS),
    'دامن': ('#A54E66', '38,36,40,42,44,46,48', WOMEN),
    'مانتو': ('#825873', '38,36,40,42,44,46,48,50,' + FREE, WOMEN),
    'لباس ورزشی': ('#246B74', CLOTHES, ROOTS),
    'لباس راحتی': ('#86708F', CLOTHES, ROOTS),
    'کفش': ('#815439', '39,36,37,38,40,41,42,43,44,45,46', ROOTS),
    'کیف': ('#935B3D', 'متوسط,کوچک,بزرگ', ROOTS),
    'کلاه': ('#745066', FREE, ROOTS),
    'شال و روسری': ('#A14F48', '90×90,110×110,120×120,140×140', WOMEN),
    'کمربند': ('#714731', '95,85,90,100,105,110,115,120', ROOTS),
    'جوراب': ('#507565', FREE, ROOTS),
    'اکسسوری': ('#97703D', FREE, ROOTS),
}
ALIASES = {'تی‌شرت': ('تیشرت','تی شرت'), 'هودی و سوییشرت': ('هودی','سوییشرت','سویشرت','سوییت‌شرت'),
           'ژاکت و کت': ('ژاکت','کت'), 'شلوار جین': ('جین',)}
GROUPS = (
    ('بالاپوش', ('تاپ','تی‌شرت','پیراهن','بلوز','هودی و سوییشرت')),
    ('روپوش', ('ژاکت و کت','پالتو','مانتو','لباس ورزشی','لباس راحتی')),
    ('پایین‌پوش', ('شلوار','شلوار جین','دامن','کفش')),
    ('تکمیل ست', ('کیف','کلاه','شال و روسری','کمربند','جوراب','اکسسوری')),
)


def install_categories():
    rows = ordered()
    by_name = {c.name:c for c in rows}
    by_key = {c.catalog_key:c for c in rows if c.catalog_key}
    position = max((c.position for c in rows), default=-1) + 1
    definitions = {ROOTS[0]: ('#984238', CLOTHES, ()), ROOTS[1]: ('#455C64', CLOTHES, ()), **DEFAULTS}
    for key, (color, sizes, parents) in definitions.items():
        if key in by_key:
            continue
        row = by_name.get(key)
        if not row:
            row = Category(name=key, icon=key, color=color, sizes=sizes, position=position)
            db.session.add(row)
            position += 1
        else:
            if row.icon == 'عمومی':
                row.icon = key
            if row.sizes == WEAR and sizes != CLOTHES:
                row.sizes = sizes
            if row.color == '#984238':
                row.color = color
        row.catalog_key = key
        by_key[key] = row
        # Keep the original parent relationship, including custom groupings.
        if parents:
            row.departments = [by_key[name] for name in parents]
    db.session.flush()


def menu(rows):
    result = []
    for root in rows:
        if root.catalog_key not in ROOTS:
            continue
        children = [c for c in rows if root.id in c.parent_ids]
        columns = [(label, [c for c in children if c.catalog_key in keys]) for label, keys in GROUPS]
        columns[-1][1].extend(c for c in children if c.catalog_key not in DEFAULTS)
        result.append((root,columns))
    return result


def expanded_names(categories, names):
    allowed = set(names)
    for name in names:
        if name in categories:
            allowed.update(ALIASES.get(categories[name].catalog_key, ()))
    return allowed


def belongs(p, names):
    return p.category in names or any(c.name in names for c in p.extra_categories)
