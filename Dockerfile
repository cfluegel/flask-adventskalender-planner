FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FLASK_APP=run.py \
    FLASK_ENV=production \
    FLASK_DEBUG=0 \
    FLASK_CONFIG=config.ProductionConfig \
    SQLITE_DB_PATH=/app/instance/app.db \
    SQLITE_BACKUP_DIR=/app/backups \
    GUNICORN_CMD_ARGS=--bind=0.0.0.0:8000\ --workers=3\ --threads=2\ --timeout=60

WORKDIR /app

RUN apt-get update \
    && apt-get install --no-install-recommends -y cron \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir gunicorn \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p instance backups \
    && chmod +x /app/scripts/*.sh

VOLUME ["/app/instance", "/app/backups"]

EXPOSE 8000

ENTRYPOINT ["/app/scripts/docker-entrypoint.sh"]
CMD ["gunicorn", "run:app"]
