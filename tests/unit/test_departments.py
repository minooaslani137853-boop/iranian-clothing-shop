import re
import pytest
from app.services.catalog import ICONS
from app.services.departments import DEFAULTS, ROOTS, GROUPS
from app.services.sizes import split_sizes

pytestmark = pytest.mark.unit


def test_standard_menu_catalog():
    names = [name for _, keys in GROUPS for name in keys]
    assert len(names) == len(DEFAULTS) == len(set(names)) == 20
    assert set(names) == set(DEFAULTS)
    for name,(color,sizes,roots) in DEFAULTS.items():
        assert roots and set(roots) <= set(ROOTS)
        assert re.fullmatch('#[0-9A-Fa-f]{6}',color)
        assert ICONS[name] != ICONS['عمومی']
        assert sizes.split(',') == split_sizes(sizes)


@pytest.mark.parametrize('name,size', [('شلوار جین','30'),('کفش','46'),('هودی و سوییشرت','XL'),
                                      ('جوراب','فری‌سایز'),('کمربند','110'),('شال و روسری','90×90')])
def test_category_defaults(name,size):
    assert size in split_sizes(DEFAULTS[name][1])
