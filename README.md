# Automated Website Deployment and Infrastructure Monitoring Platform

A practical end-to-end DevOps case-study implementation using GitHub Actions, Docker, Docker Compose, GHCR, Ubuntu, Nginx, Trivy, Prometheus and Grafana.

## What this project demonstrates

- CI on pushes and pull requests: linting, unit tests, filesystem/dependency scanning and Docker image scanning.
- Immutable Docker image tags based on the full Git commit SHA.
- Publishing the tested image to GitHub Container Registry on successful pushes to `main`.
- CD after successful CI on `main`, using SSH to deploy the exact tested SHA to Ubuntu EC2.
- Nginx reverse proxy, health checks and recovery to the previous working image.
- Host and container monitoring through Prometheus, Node Exporter and cAdvisor, visualized in Grafana.
- Container log rotation and operational troubleshooting commands.

## Repository structure

```text
devops-deployment-project/
├── application/
│   ├── app.py
│   ├── requirements.txt
│   ├── dev-requirements.txt
│   └── test_app.py
├── .github/workflows/
│   ├── ci.yml
│   └── cd.yml
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .env.example
├── nginx/nginx.conf
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── dashboards/auriseg-overview.json
│       └── provisioning/
├── scripts/
│   ├── bootstrap-ubuntu.sh
│   ├── deploy.sh
│   ├── rollback.sh
│   ├── health-check.sh
│   └── verify-local.sh
├── docs/
│   ├── architecture.md
│   └── deployment-guide.md
├── .dockerignore
├── .gitignore
└── README.md
```

## Run local validation

Requirements: Python 3.11+ and Docker Engine/Desktop with the Compose plugin.

Linux/macOS:

```bash
bash scripts/verify-local.sh
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r application/dev-requirements.txt
$env:PYTHONPATH = "application"
flake8 application --max-line-length=120
pytest -v application/test_app.py
docker build -f docker/Dockerfile -t auriseg-devops-local:test .
```

The local verification script validates Compose syntax using the example environment file. The example file contains placeholders and is not intended for a production deployment.

## Git branching and release flow

1. Create `main` and `dev`.
2. Push feature work to `dev`.
3. Open a pull request from `dev` to `main`.
4. CI must pass before merging.
5. A push to `main` builds and scans the image, then publishes it to GHCR with the full commit SHA.
6. CD runs only after the corresponding CI workflow succeeds on `main` and deploys that exact SHA.

Enable branch protection/rulesets manually in GitHub settings. Require pull requests and the `build-test-scan` status check.

## GitHub Actions secrets

Configure the following repository secrets for CD:

- `EC2_HOST`
- `EC2_USER` (normally `ubuntu`)
- `EC2_SSH_KEY` (private key contents)
- `GHCR_USERNAME`
- `GHCR_READ_TOKEN` (classic PAT with `read:packages` permission; passed to the remote deploy process as an environment variable)

CI uses `GITHUB_TOKEN` with package-write permission. The EC2 server uses the read-only token to pull a private image. See `docs/deployment-guide.md` for setup and network guidance.

## Service access

- Website: `http://EC2_PUBLIC_IP/`
- Grafana: use an SSH tunnel to `127.0.0.1:3000`; it is not publicly exposed.
- Prometheus: private to the Docker network; it is not publicly exposed.

## Security notes

- Do not commit private keys, `.env` files, registry tokens or passwords.
- SSH uses key authentication. Restrict inbound SSH to trusted sources where practical. The SSH-based GitHub-hosted CD runner needs network access to port 22; see the deployment guide for this limitation and stronger alternatives.
- Prometheus and Grafana are not exposed on public interfaces.
- Trivy HIGH/CRITICAL findings block CI when detected (unfixed findings are ignored by the configured policy).
- HTTPS is not configured by default. A domain and TLS certificate are needed before claiming HTTPS support.

## Demonstration checklist

- [ ] Push a code change to `dev` and open a pull request.
- [ ] Show CI linting, tests and Trivy scan results.
- [ ] Merge to `main`; show the SHA-tagged image in GHCR.
- [ ] Show CD deployment and open the website using the EC2 public IP.
- [ ] Open Grafana through an SSH tunnel and show host/container metrics.
- [ ] Demonstrate a controlled failed deployment and automatic rollback, only after a previous healthy release exists.
- [ ] Show application and Nginx logs and explain the health-check process.

## Architecture and detailed setup

- [Architecture](docs/architecture.md)
- [Deployment and troubleshooting guide](docs/deployment-guide.md)
