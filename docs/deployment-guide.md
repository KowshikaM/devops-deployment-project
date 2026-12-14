# Deployment and operations guide

## 1. Prerequisites

- Ubuntu Server 24.04 LTS EC2 instance.
- GitHub repository with `main` and `development` branches.
- GitHub Container Registry (GHCR).
- Docker Engine, Docker Compose plugin, Nginx, curl and UFW.
- A GitHub classic personal access token with `read:packages` permission for the EC2 host to pull a private GHCR package.

Run the bootstrap script from the repository root on the EC2 instance:

```bash
sudo bash scripts/bootstrap-ubuntu.sh
```

Log out and back in after bootstrap so the deploy user receives Docker group membership. Verify:

```bash
docker --version
docker compose version
nginx -v
sudo ufw status
```

## 2. AWS network rules

- TCP 80: public website.
- TCP 22: SSH administration and GitHub-hosted deployment runner.
- Do not open TCP 3000 or 9090 publicly.
- Restrict SSH to trusted source IP ranges whenever practical. GitHub-hosted runner IPs are not fixed; if using this SSH-based CD workflow, account for that limitation rather than assuming a personal-IP-only rule will allow GitHub Actions to connect.
- Use an SSH key; do not enable password authentication.
- Never commit `.pem`, `.env`, tokens or passwords.

For a production deployment, prefer a deployment mechanism such as AWS Systems Manager or a controlled runner/network path that avoids exposing SSH broadly.

## 3. GitHub Actions secrets

Add these repository secrets under **Settings â†’ Secrets and variables â†’ Actions**:

| Secret | Value |
|---|---|
| `EC2_HOST` | EC2 public IPv4 address or DNS name |
| `EC2_USER` | `ubuntu` for the standard Ubuntu AMI |
| `EC2_SSH_KEY` | Full contents of the private SSH key |
| `GHCR_USERNAME` | GitHub account username that owns the package |
| `GHCR_READ_TOKEN` | GitHub classic PAT with `read:packages` permission |

The CI workflow uses the repository-scoped `GITHUB_TOKEN` to publish the package. The EC2 host receives the read-only package token as an environment variable and uses it to pull the image; the token is not passed as a command-line argument. Give it only the required package-read access and rotate it if exposed.

## 4. GHCR package access

After the first successful CI run on `main`, open the repository's package in GitHub Packages and confirm the package access policy. If it is private, the configured `GHCR_READ_TOKEN` must be authorized to read it. Do not make a private application image public just to avoid configuring credentials.

## 5. Branch strategy

- `development`: development and integration.
- `main`: production branch.
- Push feature work to `development`, open a pull request into `main`, and merge only after CI passes.
- Enable branch protection/rulesets in GitHub settings. Require a pull request and the `build-test-scan` status check. The workflow files do not automatically enable repository settings.

## 6. First deployment

1. Create the EC2 instance and configure its security group.
2. Clone the repository on EC2.
3. Run `scripts/bootstrap-ubuntu.sh`.
4. Push the project to GitHub and merge a tested commit into `main`.
5. Add the GitHub Actions secrets above.
6. Confirm the CI workflow passes and publishes the SHA-tagged image.
7. Confirm the CD workflow completes.
8. Browse to `http://EC2_PUBLIC_IP/`.

The deployment script creates `/opt/auriseg-app/docker/.env` with restrictive permissions and generates a random Grafana password on first deployment. Retrieve it over SSH with:

```bash
sudo grep '^GRAFANA_ADMIN_PASSWORD=' /opt/auriseg-app/docker/.env
```

Do not paste this password into source control or screenshots.

## 7. Access Grafana safely

Create an SSH tunnel from your local computer:

```bash
ssh -i path/to/key.pem -L 3000:127.0.0.1:3000 ubuntu@EC2_PUBLIC_IP
```

Then open `http://127.0.0.1:3000` locally. Sign in using username `admin` and the generated password stored in the server `.env` file. Prometheus is not exposed publicly.

## 8. Verification and troubleshooting

```bash
# Application and monitoring containers
docker ps
docker compose --env-file /opt/auriseg-app/docker/.env \
  -f /opt/auriseg-app/docker/docker-compose.yml ps

# Application logs
docker logs auriseg-web-app --tail 100

# Prometheus logs
docker logs auriseg-prometheus --tail 100

# Nginx logs and config validation
sudo tail -n 100 /var/log/nginx/auriseg_error.log
sudo nginx -t

# Health checks
curl -i http://127.0.0.1:5000/health
curl -i http://127.0.0.1/health

# Host resource usage
free -h
df -h
top
```

If CI fails at Trivy, inspect the reported package, secret or configuration finding and remediate it. Do not change the security gate to report-only simply to obtain a green build.

## 9. Rollback demonstration

Perform this only on the demonstration server when a previous successful release exists.

1. Confirm the current release is healthy.
2. Over SSH, enable the controlled failure flag in the server environment:

```bash
sudo sed -i 's/^SIMULATE_FAILURE=.*/SIMULATE_FAILURE=true/' /opt/auriseg-app/docker/.env
```

3. Push a harmless application change and merge it through the normal CI process.
4. CD deploys the new SHA, but `/health` returns HTTP 503. The deployment script should attempt rollback to the previous SHA and reset the simulation flag to `false`.
5. Verify the old version is healthy again:

```bash
curl -i http://127.0.0.1/health
cat /opt/auriseg-app/.last_working_tag
```

If the first deployment fails, there is no earlier version to restore. Investigate logs and fix the initial deployment manually.

## 10. Important limitations

- The initial Nginx configuration serves HTTP. HTTPS requires a domain name and a TLS certificate; do not claim HTTPS is configured until it has been implemented and tested.
- This is a single EC2 instance, not a highly available deployment.
- Compose restart and rollback may briefly interrupt requests.
- A small EC2 instance has limited memory. Monitor `free -h`, Docker memory use and Grafana/Prometheus performance. If the host becomes memory constrained, reduce monitoring retention or choose a suitably sized instance after checking cost.
- The SSH-based CD method requires inbound SSH connectivity from GitHub-hosted runners. For stronger production security, migrate to Systems Manager or another controlled deployment path.
