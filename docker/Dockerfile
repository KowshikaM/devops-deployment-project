
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Update Debian security packages and remove package-manager cache
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root application user
RUN groupadd --system appuser \
    && useradd --system --gid appuser --create-home appuser

# Copy application dependencies
COPY application/requirements.txt ./requirements.txt

# Upgrade vulnerable Python packaging tools
RUN python -m pip install --no-cache-dir --upgrade \
    pip setuptools wheel \
    && python -m pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY application/app.py ./app.py

# Run as non-root user
USER appuser

EXPOSE 5000

HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3)" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
