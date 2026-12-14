#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r application/dev-requirements.txt
flake8 application --max-line-length=120
PYTHONPATH=application pytest -q application/test_app.py
docker compose --env-file docker/.env.example -f docker/docker-compose.yml config --quiet
docker build -f docker/Dockerfile -t auriseg-devops-local:test .
echo "Local checks completed."
