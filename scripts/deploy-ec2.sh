
#!/usr/bin/env bash
set -Eeuo pipefail

IMAGE="${1:?Image name required}"
TAG="${2:?Image tag required}"

APP="auriseg-web-app"
BACKUP="auriseg-web-app-previous"
PORT="5000"

# Accept only a full Git commit SHA.
if [[ ! "$TAG" =~ ^[a-f0-9]{40}$ ]]; then
    echo "ERROR: Invalid Git commit SHA."
    exit 1
fi

# Prevent simultaneous deployments.
exec 9>/var/lock/auriseg-ec2-deploy.lock
if ! flock -n 9; then
    echo "ERROR: Another deployment is running."
    exit 1
fi

# Never overwrite an existing backup.
if docker inspect "$BACKUP" >/dev/null 2>&1; then
    echo "ERROR: Previous backup container exists."
    echo "Inspect it before starting another deployment."
    exit 1
fi

echo "Pulling image: $IMAGE:$TAG"
docker pull "$IMAGE:$TAG"

had_old=false

if docker inspect "$APP" >/dev/null 2>&1; then
    had_old=true
fi

rollback() {
    local original_status=$?

    trap - ERR
    set +e

    echo "ERROR: Deployment failed. Starting rollback."

    if docker inspect "$BACKUP" >/dev/null 2>&1; then
        docker rm -f "$APP" >/dev/null 2>&1 || true
        docker rename "$BACKUP" "$APP"
        docker start "$APP"
    elif [[ "$had_old" == true ]]; then
        # Old container may not have been renamed yet.
        docker start "$APP" >/dev/null 2>&1 || true
    else
        docker rm -f "$APP" >/dev/null 2>&1 || true
    fi

    if [[ "$had_old" == true ]]; then
        if curl -fsS "http://127.0.0.1:${PORT}/health"; then
            echo
            echo "ROLLBACK SUCCESSFUL: Previous application restored."
        else
            echo "WARNING: Previous application needs manual inspection."
        fi
    fi

    exit "$original_status"
}

trap rollback ERR

# Stop and preserve the existing application.
if [[ "$had_old" == true ]]; then
    echo "Stopping previous application..."
    docker stop "$APP"
    docker rename "$APP" "$BACKUP"
fi

# Start the new version. Only one app container runs at a time.
echo "Starting new application..."

docker run -d \
    --name "$APP" \
    --restart unless-stopped \
    --memory 256m \
    --cpus 1 \
    --log-opt max-size=10m \
    --log-opt max-file=3 \
    -p "127.0.0.1:${PORT}:5000" \
    -e APP_VERSION="$TAG" \
    -e ENVIRONMENT=production \
    -e SIMULATE_FAILURE=false \
    "$IMAGE:$TAG"

# Verify application health.
healthy=false

for attempt in $(seq 1 20); do
    if curl -fsS "http://127.0.0.1:${PORT}/health"; then
        healthy=true
        break
    fi

    sleep 3
done

if [[ "$healthy" != true ]]; then
    echo "ERROR: New application failed health checks."
    docker logs "$APP" || true
    false
fi

# New version is healthy. Rollback is no longer needed.
trap - ERR

# Remove previous container only after successful verification.
if [[ "$had_old" == true ]]; then
    if docker rm "$BACKUP"; then
        echo "Previous container removed."
    else
        echo "WARNING: Previous container remains as backup."
    fi
fi

echo
echo "SUCCESS: Deployment completed."
echo "Image: $IMAGE:$TAG"
echo "Health status:"
curl -fsS "http://127.0.0.1:${PORT}/health"
echo
