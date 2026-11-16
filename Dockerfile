FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies commonly needed for wheels/builds (Pillow, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libjpeg62-turbo-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-mysql.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt
# If you need MySQL support inside the image, also run:
# RUN pip install --no-cache-dir -r requirements-mysql.txt

COPY . .

# Static files are typically collected at deploy/runtime with the correct env vars.
# Uncomment if you want to bake them into the image and provide build-time env vars:
# RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "ksr_cdc_erp.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
