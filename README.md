# Automated Website Deployment and Infrastructure Monitoring Platform

An end-to-end DevOps project that automates application testing, security scanning, Docker image creation, registry publishing and deployment to an AWS EC2 Ubuntu server. It also includes a separate local monitoring environment using Prometheus, Grafana and cAdvisor.

**Project:** Auriseg DevOps Engineer Case Study

**GitHub Repository:** https://github.com/KowshikaM/devops-deployment-project

**Live Application:** http://3.107.35.94

**Health Check:** http://3.107.35.94/health

---

## 1. Project Overview

The main objective of this project is to reduce manual work in application deployment.

When a developer pushes code to GitHub, GitHub Actions automatically validates the application, runs tests, performs security scans and builds a Docker image. The tested image is published to GitHub Container Registry (GHCR).

After successful CI execution on the main branch, the deployment workflow uses the corresponding image version and deploys it to an AWS EC2 Ubuntu server.

The deployment includes Nginx reverse proxy configuration, application health checks and recovery handling.

A separate monitoring environment runs locally in WSL Ubuntu using Docker Compose, Prometheus, Grafana and cAdvisor.

## 2. Project Architecture

### Cloud deployment flow


```mermaid
flowchart TD
    A["Developer"] --> B["GitHub Repository"]
    B --> C["GitHub Actions CI"]
    C --> D["Linting and Unit Tests"]
    D --> E["Trivy Security Scanning"]
    E --> F["Docker Image Build"]
    F --> G["GitHub Container Registry (GHCR)"]
    G --> H["GitHub Actions CD"]
    H --> I["Self-hosted WSL Ubuntu Runner"]
    I --> J["SSH Connection"]
    J --> K["AWS EC2 Ubuntu Server"]
    K --> L["Docker Application Container"]
    L --> M["Nginx Reverse Proxy"]
    M --> N["Public Website"]

    style A fill:#fff,stroke:#000,color:#000
    style N fill:#fff,stroke:#000,color:#000
</mermaid>
```


### Local monitoring flow


```mermaid
flowchart TD
    A["WSL Ubuntu"] --> B["Docker Compose"]
    B --> C["Local Application and Monitoring Stack"]
    C --> D["cAdvisor"]
    D --> E["Prometheus"]
    E --> F["Grafana Dashboard"]

    style A fill:#fff,stroke:#000,color:#000
    style F fill:#fff,stroke:#000,color:#000
</mermaid>
```



## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Git and GitHub | Source code management |
| GitHub Actions | CI/CD automation |
| Python | Application development |
| Flake8 and Pytest | Code quality and testing |
| Docker | Application containerization |
| Docker Compose | Local service management |
| GHCR | Docker image registry |
| Trivy | Security scanning |
| AWS EC2 | Cloud hosting |
| Ubuntu | Linux environment |
| Nginx | Reverse proxy |
| Bash | Automation scripts |
| Prometheus | Metrics collection |
| Grafana | Monitoring dashboards |
| cAdvisor | Container metrics |

## 4. Repository Structure

```text
devops-deployment-project/
├── application/
│   ├── app.py
│   ├── requirements.txt
│   ├── dev-requirements.txt
│   └── test_app.py
├── .github/
│   └── workflows/
│       ├── ci.yml
│       ├── cd.yml
│       └── deploy-ec2.yml
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .env.example
├── nginx/
│   └── nginx.conf
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── dashboards/
│       └── provisioning/
├── scripts/
│   ├── bootstrap-ubuntu.sh
│   ├── deploy.sh
│   ├── deploy-ec2.sh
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


## 5. Prerequisites

Install the following before running the project:

- Git
- Python 3.11 or later
- Docker Engine or Docker Desktop
- Docker Compose plugin
- GitHub account

For AWS deployment, you additionally need:

- An active AWS account.
- An Ubuntu EC2 instance.
- SSH access to the EC2 server.
- A GitHub repository with Actions enabled.
- An available self-hosted GitHub Actions runner.
- The required GitHub repository secrets.

---

# PART A – LOCAL SETUP AND VALIDATION

## 6. Clone the Repository

Open Ubuntu in WSL or a terminal with Git installed.

Run:

```bash
git clone https://github.com/KowshikaM/devops-deployment-project.git

cd devops-deployment-project
```

Check the repository contents:

```bash
ls -la
```

You should see directories such as `application`, `docker`, `monitoring`, `scripts`, `docs` and `.github`.

## 7. Set Up the Python Environment

Create a virtual environment:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Upgrade pip and install the development dependencies:

```bash
python -m pip install --upgrade pip

pip install -r application/dev-requirements.txt
```

This installs the dependencies required for local code validation and testing.

## 8. Run Code Quality Checks and Unit Tests

Set the Python module path:

```bash
export PYTHONPATH=application
```

Run Flake8:

```bash
flake8 application --max-line-length=120
```

Run the application tests:

```bash
pytest -v application/test_app.py
```

These checks validate the application code and help identify issues before building and deploying the application.

## 9. Build the Docker Image

From the repository root, execute:

```bash
docker build -f docker/Dockerfile -t auriseg-devops-local:test .
```

Verify that the image was created:

```bash
docker images
```

The image contains the application and its runtime dependencies in a containerized environment.

## 10. Start the Local Docker Compose Environment

The Docker Compose configuration is used to run the local application and supporting services.

First, create a local environment file:

```bash
cp docker/.env.example docker/.env
```

Review the configuration and replace placeholder values with suitable local values:

```bash
nano docker/.env
```

Do not use placeholder credentials in a production environment.

Validate the Compose configuration:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml config
```

Start the services:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml up -d --build
```

Check the running containers:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml ps
```

View service logs:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml logs -f
```

Open the application using the local address and port configured in the Compose file.

To stop the local environment:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml down
```

The local environment is useful for validating application behaviour and testing the monitoring stack before cloud deployment.

---

# PART B – GITHUB CI/CD AND AWS DEPLOYMENT

## 11. Git Branching Workflow

The project uses two main branches:

- `development` – for ongoing development.
- `main` – for production-ready changes.

The normal development procedure is:

1. Make code changes in the development branch.
2. Commit and push the changes to GitHub.
3. Create a pull request from `development` to `main`.
4. Allow GitHub Actions CI to validate the changes.
5. Merge after the required checks pass.
6. A successful CI run on `main` publishes the Docker image and triggers the configured deployment workflow.

## 12. Continuous Integration

The CI workflow is configured using GitHub Actions.

When a push or pull request triggers the workflow, it performs the following operations:

1. Checks out the repository.
2. Sets up the required Python environment.
3. Installs application dependencies.
4. Runs Flake8 code quality checks.
5. Executes unit tests using Pytest.
6. Performs Trivy filesystem and dependency security scanning.
7. Builds the Docker image.
8. Scans the Docker image using Trivy.
9. Publishes the tested image to GHCR on successful pushes to `main`.

### Docker image tagging

The image is tagged using the full Git commit SHA.

This allows the deployment workflow to identify the exact application version that passed CI.

For example:

```text
ghcr.io/kowshikam/devops-deployment-project:<commit-sha>
```

The `latest` tag may also be maintained for convenience, but the deployment process uses the specific commit SHA to identify the tested image.

## 13. GitHub Container Registry

GHCR stores the Docker images produced by the CI workflow.

To view the published image:

1. Open the GitHub repository.
2. Navigate to the Packages section of the GitHub account.
3. Open the project Docker package.
4. View the available image versions and commit SHA tags.

The CI workflow uses GitHub's repository token with the required package permissions to publish images.

The EC2 server must be able to pull the image. If the package is private, configure the required read-only registry authentication on the server.

## 14. Configure AWS EC2

The application is hosted on an Ubuntu EC2 instance.

The server preparation includes:

1. Launch an Ubuntu EC2 instance.
2. Configure its security group.
3. Allow HTTP traffic on port 80.
4. Restrict SSH access on port 22 to trusted sources.
5. Connect to the server using SSH.
6. Install and configure Docker.
7. Configure the application deployment directory.
8. Configure Nginx as the reverse proxy.
9. Verify that the server can access the required GHCR image.

Connect to the server using your EC2 SSH key:

```bash
ssh -i your-key.pem ubuntu@EC2_PUBLIC_IP
```

Replace `your-key.pem` and `EC2_PUBLIC_IP` with your actual local key filename and server address.

Do not commit the private key to GitHub.

## 15. Configure GitHub Deployment Secrets

Open:

GitHub Repository → Settings → Secrets and variables → Actions → Repository secrets.

Configure the secrets required by the AWS deployment workflow:

| Secret | Purpose |
|---|---|
| `EC2_HOST` | EC2 public IP address |
| `EC2_USER` | EC2 SSH username |
| `EC2_SSH_PRIVATE_KEY` | SSH private key contents |
| `EC2_KNOWN_HOSTS` | Verified EC2 SSH host key entry |

The names must match the references used in the committed deployment workflow.

Never place private keys, access tokens or passwords directly in workflow files or the README.

## 16. Configure the Self-hosted GitHub Actions Runner

The deployment workflow uses a self-hosted runner running in WSL Ubuntu.

The runner allows GitHub Actions to execute the deployment job and establish an SSH connection to the EC2 server.

To configure a new runner:

1. Open the GitHub repository.
2. Navigate to Settings → Actions → Runners.
3. Select New self-hosted runner.
4. Select Linux and the appropriate architecture.
5. Follow GitHub's displayed installation and registration instructions in WSL Ubuntu.
6. Start the runner and verify that its status is Online.

Keep the WSL runner available while deployment jobs are expected to execute. If the runner is offline, jobs requiring it will wait.

## 17. Continuous Deployment to AWS EC2

After the corresponding CI workflow succeeds on `main`, the AWS deployment workflow uses the exact commit SHA from that CI run.

The deployment process is:

1. GitHub Actions identifies the successful CI run and its commit SHA.
2. The self-hosted runner executes the deployment job.
3. The runner connects to EC2 through SSH.
4. The deployment script pulls the matching Docker image from GHCR.
5. The existing application container is preserved.
6. The new application container is started.
7. The health endpoint is checked.
8. If the deployment is healthy, the previous container backup is removed.
9. If the deployment fails, the recovery handler attempts to restore the previous application container.

The EC2 deployment uses Docker directly. Docker Compose is used for the separate local WSL environment.

### Verify the deployment

After the workflow finishes:

1. Open GitHub → Actions.
2. Select the AWS deployment workflow.
3. Check that all deployment steps completed successfully.
4. Open the public application.
5. Verify that the health endpoint responds successfully.

Live application:

http://3.107.35.94

Health endpoint:

http://3.107.35.94/health

---

# PART C – MONITORING AND VERIFICATION

## 18. Local Infrastructure and Container Monitoring

The project includes a monitoring stack running in WSL Ubuntu using Docker Compose.

The monitoring components are:

**cAdvisor**

Collects container-level resource metrics such as CPU and memory usage.

**Prometheus**

Collects and stores metrics exposed by the configured monitoring targets.

**Grafana**

Displays the collected metrics through the configured dashboard.

### Start the monitoring environment

From the repository root, ensure Docker is running and start the configured Compose services:

```bash
docker compose \
  --env-file docker/.env \
  -f docker/docker-compose.yml up -d
```

Check the containers:

```bash
docker ps
```

### Open the monitoring interfaces

- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090

Use the Grafana credentials configured in your local environment.

Open the Auriseg overview dashboard to inspect the available metrics.

Check the Prometheus targets page to confirm that configured monitoring targets are being scraped.

**Monitoring limitation:** These dashboards represent the local WSL monitoring environment. They should not be interpreted as live remote monitoring of the AWS EC2 host.

## 19. Health Checks and Troubleshooting

### Check the public application

```bash
curl -i http://3.107.35.94/
```

### Check the application health endpoint

```bash
curl -i http://3.107.35.94/health
```

### Check running containers on EC2

Connect to the EC2 server and execute:

```bash
sudo docker ps
```

### View application logs

```bash
sudo docker logs --tail 100 auriseg-web-app
```

### Check Nginx status

```bash
sudo systemctl status nginx
```

### Check Nginx configuration

```bash
sudo nginx -t
```

### View Nginx logs

```bash
sudo tail -n 100 /var/log/nginx/access.log
sudo tail -n 100 /var/log/nginx/error.log
```

These commands help identify application, container and reverse proxy issues during deployment.

## 20. Rollback and Recovery

The AWS deployment script includes recovery handling.

It preserves the previous application container before starting the new version. The new container must pass its health check before the previous backup is removed.

If the new version fails, the script attempts to restore the previous application container.

For troubleshooting, inspect the deployment workflow logs and the EC2 application logs.

Perform rollback testing in a controlled environment. Do not intentionally break the live production application just to demonstrate recovery.

## 21. Security Considerations

- Use GitHub Secrets for deployment credentials.
- Never commit private SSH keys, tokens or passwords.
- Use SSH key authentication.
- Restrict SSH access to trusted IP addresses.
- Run the application container as a non-root user.
- Scan source files and Docker images with Trivy.
- Use commit SHA tags to identify application versions.
- Apply container resource limits and log rotation.
- Keep monitoring interfaces private.
- HTTPS is not currently configured for the public EC2 application; the live endpoint uses HTTP.

## 22. Challenges and Implementation Experience

During implementation, AWS account activation and cloud resource availability caused delays.

To continue development, I initially used WSL Ubuntu and Cloudflare Tunnel to make the local application accessible for demonstration.

After AWS access became available, I extended the project to an EC2 Ubuntu server and implemented automated deployment through GitHub Actions.

This provided practical experience with both local Linux-based deployment and cloud-hosted application deployment.

## 23. Project Outcome

The project brings together source code management, automated testing, security scanning, Docker image management, cloud deployment, reverse proxy configuration, health checks, recovery handling and monitoring.

The application is publicly accessible through AWS EC2, while the monitoring stack operates separately in WSL Ubuntu.

**Live Application:** http://3.107.35.94

**Health Check:** http://3.107.35.94/health

**GitHub Repository:** https://github.com/KowshikaM/devops-deployment-project

## 24. Future Improvements

- Configure HTTPS using a domain and TLS certificate.
- Extend monitoring to collect remote EC2 host metrics.
- Add centralized logging.
- Perform additional controlled deployment and rollback tests.

---

**Developed as part of the Auriseg DevOps Engineer Case Study.**
