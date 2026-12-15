#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${APP_DIR}/docker/.env"
LAST_GOOD_FILE="${APP_DIR}/.last_working_tag"
COMPOSE_FILE="${APP_DIR}/docker/docker-compose.yml"

if [[ ! -f "$ENV_FILE" || ! -f "$LAST_GOOD_FILE" ]]; then
  echo "No previous working image is recorded. Automatic rollback is unavailable." >&2
  exit 1
fi

current_tag="$(grep -E '^IMAGE_TAG=' "$ENV_FILE" | head -n1 | cut -d= -f2- || true)"
previous_tag="$(cat "$LAST_GOOD_FILE")"

if [[ -z "$previous_tag" || "$previous_tag" == "$current_tag" ]]; then
  echo "No different previous image tag is available for rollback." >&2
  exit 1
fi

echo "Rolling back from ${current_tag:-unknown} to ${previous_tag}."
tmp_file="$(mktemp)"
awk -v tag="$previous_tag" '
  BEGIN { replaced=0 }
  /^IMAGE_TAG=/ { print "IMAGE_TAG=" tag; replaced=1; next }
  { print }
  END { if (!replaced) print "IMAGE_TAG=" tag }
' "$ENV_FILE" > "$tmp_file"
chmod 600 "$tmp_file"
mv "$tmp_file" "$ENV_FILE"

# A controlled failure flag must never remain enabled during recovery.
if grep -q '^SIMULATE_FAILURE=' "$ENV_FILE"; then
  sed -i 's/^SIMULATE_FAILURE=.*/SIMULATE_FAILURE=false/' "$ENV_FILE"
else
  echo "SIMULATE_FAILURE=false" >> "$ENV_FILE"
fi

cd "$APP_DIR"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" pull web-app
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" up -d web-app

if bash "$APP_DIR/scripts/health-check.sh" "http://127.0.0.1:5000/health" &&
   bash "$APP_DIR/scripts/health-check.sh" "http://127.0.0.1/health"; then
  printf '%s' "$previous_tag" > "$LAST_GOOD_FILE"
  echo "Rollback successful. ${previous_tag} is running."
else
  echo "CRITICAL: rollback image did not pass health checks." >&2
  exit 1
fi
