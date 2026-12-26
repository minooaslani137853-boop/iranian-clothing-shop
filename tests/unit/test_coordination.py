import pytest

from app.models import Product
from app.services.coordination import DATA, affinity, occurrences, profile
from app.services.outfits import compose

pytestmark = pytest.mark.unit


def piece(pid, category, color, name=None, gender='زنانه', stock=2, **specs):
    return Product(id=pid, category=category, name=name or category, color=color, size='M',
                   stock=stock, is_active=True, gender=gender, specifications=specs,
                   discount_percent=10, price_toman=100000)


def test_reference_and_pictured_outfit():
    tee = piece(54, 'تیشرت', 'قهوه‌ای', 'تیشرت راه‌راه')
    light = piece(1, 'شلوار', 'آبی روشن')
    navy = piece(2, 'شلوار', 'سرمه‌ای')
    bag = piece(3, 'کیف', 'آبی')
    stock = [tee, light, navy, bag, piece(4, 'کلاه', 'صورتی'), piece(5, 'کلاه', 'آبی'),
             piece(6, 'شلوار', 'آبی روشن'), piece(7, 'کتانی', 'سفید'),
             piece(8, 'شلوار', 'سرمه‌ای', 'شلوار چهارخانه')]
    looks = compose(stock, {}, {}, tee)
    assert len(looks) == 2 and looks[0]['reason'] != looks[1]['reason']
    assert [row['pieces'][1] for row in looks] == [light, navy]
    assert looks[0]['pieces'][2].category == 'کتانی'
    assert sum(bag in row['pieces'] for row in looks) <= 1
    for row in looks:
        assert row['pieces'][0] is tee and all(p.category != 'کلاه' for p in row['pieces'])
        assert 'source' not in row and 'Polyvore' not in row['reason']
        assert row['total'] == 90000 * len(row['pieces'])
    assert compose(stock, {}, {}, tee) == looks
    assert DATA['total'] == 17316 and occurrences(profile(tee), profile(light)) == 1042
    assert affinity(profile(tee), profile(light)) > 0
    assert all(0 < n <= min(DATA['counts'][key] for key in pair.split('|'))
               for pair, n in DATA['pairs'].items())


def test_no_padding_and_no_wrong_alternatives():
    top = piece(1, 'بلوز', 'کرم', season='تابستان')
    wrong = [piece(n, 'شلوار', 'سفید', name=f'مدل {n}', gender='مردانه') for n in range(2, 9)]
    pants = piece(10, 'شلوار', 'سبز لجنی', season='بهار، تابستان')
    ranked = [top, *wrong, pants, piece(11, 'بوت', 'مشکی', season='زمستان'),
              piece(12, 'کیف', 'صورتی'), piece(13, 'کلاه', 'کرم', stock=0)]
    assert compose(ranked, {}, {}, top)[0]['pieces'] == [top, pants]
    assert not compose(ranked, {}, {}, ranked[-1])
    pants.stock = 0
    assert not compose(ranked, {}, {}, top)


def test_whole_palette_office_and_anchor():
    shirt = piece(1, 'پیراهن', 'سفید', 'پیراهن اداری')
    pants = piece(2, 'شلوار', 'سرمه ای')
    office = piece(3, 'کیف', 'مشکی', 'کیف لپ‌تاپ')
    beach = piece(4, 'کیف', 'سرمه‌ای', 'کیف ساحلی')
    ranked = [beach, shirt, pants, office]
    assert compose(ranked, {}, {}, office)[0]['pieces'] == [shirt, pants, office]
    assert not compose(ranked, {}, {}, beach)
    assert affinity(profile(shirt), profile(pants)) == 0
    assert not compose([piece(5, 'تیشرت', 'قهوه ای'), pants, piece(6, 'کلاه', 'صورتی')],
                       {}, {}, piece(6, 'کلاه', 'صورتی'))


def test_fit_preference_and_style_clashes():
    hoodie = piece(1, 'هودی', 'آبی', fit='اورسایز')
    loose = piece(2, 'شلوار', 'مشکی', 'شلوار بگ')
    straight = piece(3, 'شلوار', 'مشکی', 'شلوار راسته')
    clutch = piece(4, 'کیف', 'مشکی', 'کیف مجلسی')
    looks = compose([hoodie, loose, straight, clutch], {}, {}, hoodie)
    assert looks[0]['pieces'] == [hoodie, straight]
    assert all(clutch not in row['pieces'] for row in looks)
