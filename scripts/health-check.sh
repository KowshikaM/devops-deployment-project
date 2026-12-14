#!/usr/bin/env bash
set -Eeuo pipefail

HEALTH_URL="${1:-http://127.0.0.1/health}"
MAX_RETRIES="${MAX_RETRIES:-10}"
SLEEP_SECONDS="${SLEEP_SECONDS:-3}"

echo "Checking application health at: ${HEALTH_URL}"
for attempt in $(seq 1 "$MAX_RETRIES"); do
  status="$(curl --silent --show-error --output /dev/null \
    --write-out '%{http_code}' --max-time 5 "$HEALTH_URL" 2>/dev/null || true)"
  if [[ "$status" == "200" ]]; then
    echo "Health check passed (HTTP 200), attempt ${attempt}/${MAX_RETRIES}."
    exit 0
  fi
  echo "Attempt ${attempt}/${MAX_RETRIES}: HTTP ${status:-no response}."
  if [[ "$attempt" -lt "$MAX_RETRIES" ]]; then
    sleep "$SLEEP_SECONDS"
  fi
done

echo "ERROR: health check failed for ${HEALTH_URL}" >&2
exit 1
