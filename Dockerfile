FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SHOP_ENV=production
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -M shop && mkdir instance && chown shop instance
COPY app app
USER shop
EXPOSE 8000
CMD ["sh","-c","flask --app app upgrade-db && exec gunicorn --bind 0.0.0.0:8000 --threads 4 'app:create_app()'"]
