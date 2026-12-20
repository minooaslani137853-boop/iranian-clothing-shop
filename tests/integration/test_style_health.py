def test_configuration_only(app):
    client = app.test_client()
    assert client.get('/health/ai').json == {'status': 'غیرفعال'}
    for key in ('ZHARF_API_KEY', 'AI_API_KEY'):
        app.config[key] = 'test-secret'
        assert client.get('/health/ai').json == {'status': 'فعال'}
        html = client.get('/style').get_data(as_text=True)
        assert 'test-secret' not in html and 'با هوش مصنوعی' in html
        assert 'حالت نمایشی' not in html
        app.config[key] = None
