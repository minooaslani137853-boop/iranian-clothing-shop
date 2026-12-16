import pytest
from app.services.options import DEFAULTS, mapped, split_blend

pytestmark = pytest.mark.unit


@pytest.mark.parametrize('field,raw,expected', [
    ('season','بهار و پاییز/زمستان','بهار، پاییز، زمستان'),
    ('collar','يقه هفت','هفت'),
    ('material','100% نخ','نخ ۱۰۰٪'),
    ('wash','ماشین لباسشویی 30 درجه','ماشین ۳۰ درجه'),
    ('fit','آزاد','ریلکس'),
    ('material','پنبه با الیاف طبیعی','پنبه با الیاف طبیعی'),
    ('model_size','xl','XL'),
])
def test_known_equivalents(field, raw, expected):
    assert mapped(field,raw,DEFAULTS[field]) == expected


def test_blend_uses_current_name():
    assert split_blend('مخلوط (70٪)', 'مخلوط') == ('مخلوط','70')
    assert split_blend('مخلوط (70٪)', '') == ('مخلوط (70٪)','')
