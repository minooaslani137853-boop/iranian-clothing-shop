FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SHOP_ENV=production
WORKDIR /srv
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/run/secrets/ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -M shop && mkdir instance && chown shop instance
COPY app app
RUN chmod -R a+rX app
USER shop
EXPOSE 8000
CMD ["sh","-c","flask --app app upgrade-db && exec gunicorn --bind 0.0.0.0:8000 --threads 4 'app:create_app()'"]
