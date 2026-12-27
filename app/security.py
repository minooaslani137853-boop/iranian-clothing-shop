import logging
import os
from flask import request
from werkzeug.middleware.proxy_fix import ProxyFix
from app.services.limits import limit


def install(app):
    if app.config.get('PRODUCTION'):
        if len(app.config.get('SECRET_KEY') or '') < 32:
            raise RuntimeError('Set a random SECRET_KEY of at least 32 characters')
        if os.getenv('TRUST_ONE_PROXY') == '1':
            app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
        app.logger.setLevel(logging.INFO)

    @app.before_request
    def throttle():
        if request.method == 'POST':
            if request.endpoint in ('shop.login', 'shop.register'):
                limit('auth', 12, 300)
            if request.endpoint in ('support.customer', 'support.respond') and request.mimetype == 'multipart/form-data':
                # Set before the CSRF form is parsed. Other routes retain their usual limit.
                request.max_content_length = 4 * 1024 * 1024 + 65536
            if request.endpoint == 'support.customer':
                limit('support', 30)

    @app.after_request
    def protect(response):
        h = response.headers
        h['X-Content-Type-Options'] = 'nosniff'
        h['Referrer-Policy'] = 'no-referrer'
        h['X-Frame-Options'] = 'DENY'
        h['Content-Security-Policy'] = "default-src 'self'; img-src 'self' data: blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        if (request.endpoint == 'shop.media_file' and request.args.get('v', '').isdecimal()
                and response.status_code in (200, 304)):
            # The URL changes with the WebP's mtime. Never cache account pages or errors.
            h['Cache-Control'] = 'private, max-age=86400'
        elif request.endpoint != 'static':
            h['Cache-Control'] = 'no-store'
        if app.config.get('PRODUCTION'):
            h['Strict-Transport-Security'] = 'max-age=31536000'
            app.logger.info('%s %s %d', request.method, request.endpoint, response.status_code)
        return response
