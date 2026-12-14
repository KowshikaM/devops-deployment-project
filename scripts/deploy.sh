#!/usr/bin/env bash
set -Eeuo pipefail

NEW_TAG="${1:-}"
IMAGE_NAME="${2:-}"
GHCR_USER="${GHCR_USERNAME:-}"
GHCR_TOKEN="${GHCR_READ_TOKEN:-}"

APP_DIR="/opt/auriseg-app"
DOCKER_DIR="${APP_DIR}/docker"
ENV_FILE="${DOCKER_DIR}/.env"
COMPOSE_FILE="${DOCKER_DIR}/docker-compose.yml"
LAST_GOOD_FILE="${APP_DIR}/.last_working_tag"
NGINX_SOURCE="${APP_DIR}/nginx/nginx.conf"
NGINX_TARGET="/etc/nginx/sites-available/auriseg-app"

if [[ ! "$NEW_TAG" =~ ^[a-f0-9]{40}$ ]]; then
  echo "Usage: deploy.sh <40-character-git-sha> <ghcr-image> (GHCR_USERNAME and GHCR_READ_TOKEN must be set in the environment)" >&2
  exit 2
fi
if [[ -z "$IMAGE_NAME" || -z "$GHCR_USER" || -z "$GHCR_TOKEN" ]]; then
  echo "Image name, GHCR username and GHCR read token are required." >&2
  exit 2
fi
if [[ ! -f "$COMPOSE_FILE" || ! -f "$NGINX_SOURCE" ]]; then
  echo "Deployment files are missing under ${APP_DIR}." >&2
  exit 1
fi

mkdir -p "$DOCKER_DIR"
chmod 750 "$APP_DIR" "$DOCKER_DIR"

if ! printf '%s' "$GHCR_TOKEN" | docker login ghcr.io -u "$GHCR_USER" --password-stdin; then
  echo "GHCR authentication failed. Check GHCR_USERNAME and GHCR_READ_TOKEN." >&2
  exit 1
fi

read_env() {
  local key="$1"
  if [[ -f "$ENV_FILE" ]]; then
    grep -E "^${key}=" "$ENV_FILE" | head -n1 | cut -d= -f2- || true
  fi
}

CURRENT_TAG="$(read_env IMAGE_TAG)"
GRAFANA_PASSWORD="$(read_env GRAFANA_ADMIN_PASSWORD)"
SIMULATE_FAILURE_VALUE="$(read_env SIMULATE_FAILURE)"
if [[ -z "$GRAFANA_PASSWORD" ]]; then
  GRAFANA_PASSWORD="$(openssl rand -hex 24)"
fi
if [[ -z "$SIMULATE_FAILURE_VALUE" ]]; then
  SIMULATE_FAILURE_VALUE="false"
fi

# Keep the currently deployed version as the recovery target before changing anything.
if [[ -n "$CURRENT_TAG" && "$CURRENT_TAG" != "$NEW_TAG" ]]; then
  printf '%s' "$CURRENT_TAG" > "$LAST_GOOD_FILE"
fi

tmp_env="$(mktemp)"
cat > "$tmp_env" <<EOF
IMAGE_NAME=${IMAGE_NAME}
IMAGE_TAG=${NEW_TAG}
ENVIRONMENT=production
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
SIMULATE_FAILURE=${SIMULATE_FAILURE_VALUE}
EOF
chmod 600 "$tmp_env"
mv "$tmp_env" "$ENV_FILE"

# Install host Nginx reverse-proxy configuration and validate before reloading.
sudo cp "$NGINX_SOURCE" "$NGINX_TARGET"
sudo ln -sfn "$NGINX_TARGET" /etc/nginx/sites-enabled/auriseg-app
sudo rm -f /etc/nginx/sites-enabled/default
if ! sudo nginx -t; then
  echo "Nginx configuration validation failed; deployment stopped." >&2
  if [[ -n "$CURRENT_TAG" ]]; then
    bash "${APP_DIR}/scripts/rollback.sh"
  fi
  exit 1
fi
sudo systemctl reload nginx

cd "$APP_DIR"
if ! docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" pull web-app; then
  echo "Unable to pull the requested image." >&2
  if [[ -n "$CURRENT_TAG" ]]; then bash "${APP_DIR}/scripts/rollback.sh"; fi
  exit 1
fi

if ! docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" up -d --remove-orphans; then
  echo "Docker Compose failed to start the new stack." >&2
  if [[ -n "$CURRENT_TAG" ]]; then bash "${APP_DIR}/scripts/rollback.sh"; fi
  exit 1
fi

if bash "${APP_DIR}/scripts/health-check.sh" "http://127.0.0.1:5000/health" &&
   bash "${APP_DIR}/scripts/health-check.sh" "http://127.0.0.1/health"; then
  if [[ -n "$CURRENT_TAG" && "$CURRENT_TAG" != "$NEW_TAG" ]]; then
    printf '%s' "$CURRENT_TAG" > "$LAST_GOOD_FILE"
  fi
  docker image prune -f
  echo "Deployment successful: ${IMAGE_NAME}:${NEW_TAG}"
  echo "Grafana is bound to localhost:3000; use an SSH tunnel to access it."
else
  echo "New deployment failed its health checks; attempting automatic rollback." >&2
  if [[ -n "$CURRENT_TAG" ]]; then
    bash "${APP_DIR}/scripts/rollback.sh"
  else
    echo "No previous release exists. This first deployment needs manual investigation." >&2
  fi
  exit 1
fi
