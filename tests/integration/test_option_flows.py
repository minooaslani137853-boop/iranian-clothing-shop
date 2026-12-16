import pytest

from app.extensions import db
from app.models import Product, SpecificationList, User
from app.services.editorial import write_details
from app.services.options import DEFAULTS
from tests.integration.test_orders import post

pytestmark = pytest.mark.integration


@pytest.fixture
def manager(app, tmp_path):
    app.config['MEDIA_ROOT'] = tmp_path
    db.session.add_all([User(email='staff@example.net',password_hash='unused',is_admin=True),
                        Product(name='کت بهاره',price_toman=100,stock=3,
                                specifications={'season':'بهار، پاییز','fit':'ریلکس'})])
    db.session.commit()
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = 1
    return client


def test_upgrade_from_file_and_sql(app, manager):
    write_details(1,dict(material='۱۰۰٪ نخ', sleeve='مدل سفارشی', season='زمستان'))
    row = db.session.get(Product,1)
    row.size = 'S,M'
    row.specifications = dict(season='بهار و پاییز', model='P-06', wash='شست‌وشوی دستی')
    db.session.commit()
    SpecificationList.__table__.drop(db.engine)
    for _ in range(2):
        result = app.test_cli_runner().invoke(args=['upgrade-db'])
        assert result.exit_code == 0, result.exception
        db.session.remove()
        assert SpecificationList.query.count() == len(DEFAULTS)
        info = db.session.get(Product,1).specifications
        assert info['season'] == 'بهار، پاییز' and info['material'] == 'نخ ۱۰۰٪'
        assert info['_original_specs']['wash'] == 'شست‌وشوی دستی'
        assert info['model'] == 'P-06' and info['wash'] == 'شستشو با دست'
        assert info['sleeve'] == 'مدل سفارشی'
        assert Product.query.count() == 2
        assert Product.query.filter_by(size='M').one().specifications == info
    html = manager.get('/admin/details/1').get_data(as_text=True)
    assert 'value="مدل سفارشی"' in html and 'value="__other__" selected' in html


def test_option_lifecycle_and_stale_edit(app,manager):
    url = '/admin/options'
    assert app.test_client().get(url).status_code == 302
    assert manager.post(url,data={'field':'season'}).status_code == 400
    def change(action,revision,old='',value=''):
        return post(manager,url,dict(field='season',action=action,revision=revision,old=old,value=value))
    assert change('add',0,value='بهار').status_code == 400
    assert change('add',0,value='بین فصل').status_code == 302
    assert change('delete',0,'بهار').status_code == 409
    assert change('up',1,'بین فصل').status_code == 302
    assert db.session.get(SpecificationList,'season').choices[-2] == 'بین فصل'
    assert change('rename',2,'پاییز','پاییزه').status_code == 302
    assert db.session.get(Product,1).specifications['season'] == 'بهار، پاییزه'
    assert change('delete',3,'پاییزه').status_code == 302
    assert 'پاییزه' not in db.session.get(SpecificationList,'season').choices
    assert 'value="پاییزه"' in manager.get('/admin/details/1').get_data(as_text=True)
    assert post(manager,'/admin/details/1',{'pick_season':'پاییزه'}).status_code == 400


@pytest.mark.parametrize('data', [
    dict(percent='55'), dict(pick_invalid='test'),
    dict(pick_fit='ناشناخته'), dict(pick_fit=['ریلکس','کراپ']),
    dict(pick_labels=['ست','جعلی']), dict(pick_material='ترکیبی',percent='۱۰۰'),
    dict(pick_material='ترکیبی'), dict(pick_material='پشم',percent='۲۳'),
    dict(pick_wash='__other__'), dict(pick_iron='اتو بخار',iron='اضافی'),
    dict(pick_dry='__other__',dry='x'*251), dict(pick_season=['بهار','بهار']),
])
def test_invalid_spec_is_atomic(manager,data):
    assert post(manager,'/admin/details/1',data).status_code == 400
    assert db.session.get(Product,1).specifications == {'season':'بهار، پاییز','fit':'ریلکس'}


def test_save_filter_and_render(app,manager):
    payload = dict(pick_season=['بهار','زمستان'],pick_fit='کراپ',pick_material='ترکیبی',
                   percent='۶۵',pick_labels=['ست','هدیه'],pick_wash='ماشین ۴۰ درجه',
                   pick_iron='اتو متوسط (۱۵۰ درجه)',pick_bleach='فقط بدون کلر',
                   pick_dry='خشک‌کن ممنوع',pick_collar='__other__',collar='شکاری')
    assert post(manager,'/admin/details/1',payload).status_code == 302
    client = app.test_client()
    html = client.get('/products/1').get_data(as_text=True)
    assert html.count('data-care=') == 4 and 'ماشین ۴۰ درجه' in html and 'شکاری' in html
    assert 'ترکیبی (65٪)' in html and 'ست، هدیه' in html
    for season in ['زمستان','بهار','پاییز']:
        result = client.get('/products',query_string=dict(season=season,fit='کراپ',material='ترکیبی'))
        assert ('data-product="1"' in result.get_data(as_text=True)) == (season!='پاییز')
