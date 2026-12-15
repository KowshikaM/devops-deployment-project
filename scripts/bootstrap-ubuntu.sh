#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "$EUID" -ne 0 ]]; then
  echo "Run this script with sudo: sudo bash scripts/bootstrap-ubuntu.sh" >&2
  exit 1
fi

DEPLOY_USER="${SUDO_USER:-ubuntu}"
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y docker.io docker-compose-v2 nginx curl openssl ufw
systemctl enable --now docker nginx

if id "$DEPLOY_USER" >/dev/null 2>&1; then
  usermod -aG docker "$DEPLOY_USER"
fi

# Host Nginx is the only public web entry point. Grafana is loopback-only;
# Prometheus has no published host port.
ufw allow OpenSSH
ufw allow 80/tcp
ufw --force enable

install -d -o "$DEPLOY_USER" -g "$DEPLOY_USER" -m 0750 /opt/auriseg-app
echo "Bootstrap complete. Log out and back in so ${DEPLOY_USER} receives Docker group membership."
echo "AWS Security Group should allow TCP 80 and SSH 22 only; restrict SSH source where practical."
