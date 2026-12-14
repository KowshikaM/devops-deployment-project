# System architecture

## Request and delivery flow

```mermaid
flowchart TD
    A[Developer pushes to dev] --> B[Pull request to main]
    B --> C[GitHub Actions CI]
    C --> D[Flake8 and Pytest]
    D --> E[Trivy filesystem scan]
    E --> F[Docker image build]
    F --> G[Trivy image scan]
    G --> H[Push SHA-tagged image to GHCR]
    H --> I[Successful CI workflow on main]
    I --> J[GitHub Actions CD]
    J --> K[SCP config and SSH deployment]
    K --> L[Ubuntu EC2]
    L --> M[Host Nginx]
    M --> N[Flask/Gunicorn container]
    N --> O[Health check]
    O -->|failure| P[Rollback to previous SHA]
    N --> Q[Prometheus metrics]
    R[Node Exporter and cAdvisor] --> S[Prometheus]
    Q --> S
    S --> T[Grafana dashboard]
```

## Component responsibilities

- **Git and GitHub:** source control, `dev` and protected `main` branches, pull requests.
- **GitHub Actions:** CI validation and CD orchestration.
- **Trivy:** repository/dependency/configuration and container-image vulnerability scanning.
- **GHCR:** stores immutable images tagged with the full Git commit SHA.
- **Ubuntu EC2:** Linux deployment host.
- **Docker Compose:** runs the application and monitoring services.
- **Host Nginx:** public HTTP reverse proxy to the application's loopback-only host port.
- **Prometheus:** scrapes application, host and container metrics.
- **Node Exporter:** host CPU, memory and filesystem metrics.
- **cAdvisor:** container resource metrics.
- **Grafana:** provisions a Prometheus datasource and an infrastructure dashboard.

## Network boundaries

- Public application traffic enters on TCP 80 and is proxied by host Nginx.
- The application is published only on `127.0.0.1:5000`.
- Grafana is published only on `127.0.0.1:3000`; access it through an SSH tunnel.
- Prometheus, Node Exporter and cAdvisor have no public host port mappings.
- `/metrics` is available to Prometheus on the private Docker network and is blocked by public Nginx.

## Deployment and recovery

CI builds and scans the image, then publishes the exact commit SHA to GHCR only for pushes to `main`. CD runs only after that CI workflow succeeds for a trusted `main` branch commit. The server pulls that exact SHA, starts the Compose stack, and checks both the container health endpoint and the Nginx public route. If the new release fails and a previous release exists, the deployment script attempts to restore it.

This is a single-instance Compose deployment. A restart or rollback can cause a short interruption; it is not a zero-downtime or highly available architecture.
