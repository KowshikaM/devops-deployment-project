# Automated Website Deployment and Infrastructure Monitoring Platform

A practical end-to-end DevOps case-study implementation using GitHub Actions, Docker, Docker Compose, GitHub Container Registry (GHCR), Ubuntu, Nginx, Trivy, Prometheus and Grafana.

## What this project demonstrates

- CI on pushes and pull requests: linting, unit tests, filesystem/dependency scanning and Docker image scanning.
- Immutable Docker image tags based on the full Git commit SHA.
- Publishing the tested Docker image to GitHub Container Registry on successful pushes to `main`.
- Automated CD workflow designed to deploy the exact tested SHA to an Ubuntu EC2 server using SSH.
- Nginx reverse proxy, application health checks and recovery to the previous healthy image.
- Infrastructure and container monitoring through Prometheus, Node Exporter and cAdvisor, visualized in Grafana.
- Container log rotation and operational troubleshooting commands.
- Docker image hardening, non-root container execution and vulnerability scanning.

## Repository structure

```text
devops-deployment-project/
â”œâ”€â”€ application/
â”‚   â”œâ”€â”€ app.py
â”‚   â”œâ”€â”€ requirements.txt
â”‚   â”œâ”€â”€ dev-requirements.txt
â”‚   â””â”€â”€ test_app.py
â”œâ”€â”€ .github/workflows/
â”‚   â”œâ”€â”€ ci.yml
â”‚   â””â”€â”€ cd.yml
â”œâ”€â”€ docker/
â”‚   â”œâ”€â”€ Dockerfile
â”‚   â”œâ”€â”€ docker-compose.yml
â”‚   â””â”€â”€ .env.example
â”œâ”€â”€ nginx/
â”‚   â””â”€â”€ nginx.conf
â”œâ”€â”€ monitoring/
â”‚   â”œâ”€â”€ prometheus.yml
â”‚   â””â”€â”€ grafana/
â”‚       â”œâ”€â”€ dashboards/
â”‚       â”‚   â””â”€â”€ auriseg-overview.json
â”‚       â””â”€â”€ provisioning/
â”œâ”€â”€ scripts/
â”‚   â”œâ”€â”€ bootstrap-ubuntu.sh
â”‚   â”œâ”€â”€ deploy.sh
â”‚   â”œâ”€â”€ rollback.sh
â”‚   â”œâ”€â”€ health-check.sh
â”‚   â””â”€â”€ verify-local.sh
â”œâ”€â”€ docs/
â”‚   â”œâ”€â”€ architecture.md
â”‚   â””â”€â”€ deployment-guide.md
â”œâ”€â”€ .dockerignore
â”œâ”€â”€ .gitignore
â””â”€â”€ README.md
```

## Prerequisites

- Git and GitHub account.
- Python 3.11 or later.
- Docker Engine or Docker Desktop.
- Docker Compose plugin.
- GitHub Actions enabled for the repository.

For cloud deployment, an activated AWS account and an Ubuntu EC2 instance are additionally required.

## Run local validation

### Linux

Run the verification script from the repository root:

```bash
bash scripts/verify-local.sh
```

### Windows PowerShell

Create and activate a Python virtual environment:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

Install development dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r application/dev-requirements.txt
```

Run code quality checks and tests:

```powershell
$env:PYTHONPATH = "application"
flake8 application --max-line-length=120
pytest -v application/test_app.py
```

Build the Docker image:

```powershell
docker build -f docker/Dockerfile -t auriseg-devops-local:test .
```

Validate Docker Compose configuration using the example environment file:

```powershell
docker compose --env-file docker/.env.example -f docker/docker-compose.yml config --quiet
```

The `.env.example` file contains placeholder values for local configuration validation. It must not be used as a production credentials file.

Note: `scripts/verify-local.sh` is a Linux Bash script. On Windows, use the PowerShell commands above unless a working Linux environment is available.

## Git branching and release flow

The project follows a two-branch development and production workflow.

1. Maintain separate `development` and `main` branches.
2. Push feature work to `development`.
3. Open a pull request from `development` to `main`.
4. GitHub Actions CI must pass before merging.
5. A successful push to `main` builds and scans the Docker image, then publishes it to GHCR with the full Git commit SHA.
6. CD runs after the corresponding CI workflow succeeds on `main` and is designed to deploy that exact SHA.

Enable branch protection or repository rulesets manually in GitHub settings. Require pull requests and the appropriate CI status check before merging.

## GitHub Actions secrets

Configure the following repository secrets under:

**GitHub Repository â†’ Settings â†’ Secrets and variables â†’ Actions**

| Secret | Description |
|---|---|
| `EC2_HOST` | EC2 public IPv4 address or DNS name |
| `EC2_USER` | Ubuntu server username, normally `ubuntu` |
| `EC2_SSH_KEY` | Private SSH key contents |
| `GHCR_USERNAME` | GitHub username that owns the package |
| `GHCR_READ_TOKEN` | GitHub classic personal access token with `read:packages` permission |

CI uses the repository-scoped `GITHUB_TOKEN` with package-write permission to publish images.

The EC2 server uses the read-only GHCR token to authenticate and pull the application image.

Never commit private keys, tokens or passwords to the repository.

## Service access

The intended cloud deployment provides the following access:

- **Website:** `http://EC2_PUBLIC_IP/`
- **Grafana:** Access through an SSH tunnel to `127.0.0.1:3000`.
- **Prometheus:** Available only within the private Docker network.
- **Application metrics:** Available internally to Prometheus; blocked through the public Nginx endpoint.

Grafana and Prometheus are not intended to be publicly accessible.

## Security considerations

- Do not commit private keys, `.env` files, registry tokens or passwords.
- Run the application container as a non-root user.
- Use Docker image vulnerability scanning through Trivy.
- Restrict inbound SSH access to trusted sources wherever practical.
- Use SSH key authentication rather than password authentication.
- Keep Grafana and Prometheus private.
- Apply Docker log rotation to control disk usage.
- Trivy HIGH and CRITICAL findings block CI according to the configured policy; unfixed findings are ignored by the current scan configuration.
- HTTPS is not configured by default. A domain name and TLS certificate are required before enabling and claiming HTTPS support.

## Demonstration checklist

### Completed and locally verified

- [x] Create GitHub repository with separate `development` and `main` branches.
- [x] Configure GitHub Actions CI.
- [x] Run linting and unit tests.
- [x] Perform Trivy filesystem and Docker image scans.
- [x] Build and harden the Docker application image.
- [x] Publish the SHA-tagged image to GHCR.
- [x] Configure production branch protection.
- [x] Run the application locally in Docker and verify its health endpoint.

### Pending cloud deployment verification

- [ ] Provision and configure an Ubuntu EC2 instance.
- [ ] Configure GitHub Actions deployment secrets.
- [ ] Verify automated CD deployment to EC2.
- [ ] Open the deployed website using the EC2 public IP.
- [ ] Access Grafana through an SSH tunnel.
- [ ] Verify host and container metrics in Grafana.
- [ ] Demonstrate automatic rollback after a controlled failed deployment.
- [ ] Verify application and Nginx logs on the server.

Only mark cloud deployment items complete after successfully testing them.

## Architecture and detailed setup

- [System Architecture](docs/architecture.md)
- [Deployment and Troubleshooting Guide](docs/deployment-guide.md)

## Current deployment status

The GitHub CI pipeline, Docker image build, security scanning and GHCR publishing have been implemented and verified.

The EC2 deployment, remote monitoring and end-to-end CD workflow require an activated AWS account and a configured Linux server. These steps remain pending until they are successfully deployed and tested.
### Enable cloud deployment when the server is ready

The CD workflow is intentionally disabled by default. After provisioning the Ubuntu server and configuring all required repository secrets, add this repository Actions variable:

- `DEPLOYMENT_ENABLED` = `true`

Until this variable is enabled, successful CI runs will not initiate an EC2 deployment.
