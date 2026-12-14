# System architecture

## Request and delivery flow

```mermaid
flowchart TD
    A[Developer pushes to development] --> B[CI on development]
    A --> C[Open pull request to main]
    C --> D[CI on pull request]
    B --> E[Linting and unit tests]
    D --> E
    E --> F[Trivy filesystem scan]
    F --> G[Docker image build]
    G --> H[Trivy image scan]
    H --> I{Successful push to main?}
    I -->|No| J[Validation results]
    I -->|Yes| K[Publish SHA-tagged image to GHCR]
    K --> L[GitHub Actions CD]
    L --> M[SCP configuration and SSH deployment]
    M --> N[Ubuntu EC2]
    N --> O[Host Nginx]
    O --> P[Flask/Gunicorn container]
    P --> Q[Health checks]
    Q -->|Failure| R[Rollback to previous healthy SHA]
    P --> S[Prometheus metrics]
    T[Node Exporter and cAdvisor] --> U[Prometheus]
    S --> U
    U --> V[Grafana dashboard]
```

## Component responsibilities

- **Git and GitHub:** source control, `development` and protected `main` branches, pull requests.
- **GitHub Actions:** CI validation and CD orchestration.
- **Trivy:** repository, dependency, configuration and container-image vulnerability scanning.
- **GHCR:** stores Docker images tagged with the full Git commit SHA.
- **Ubuntu EC2:** intended Linux deployment host.
- **Docker Compose:** runs the application and monitoring services.
- **Host Nginx:** public HTTP reverse proxy to the application's loopback-only host port.
- **Prometheus:** scrapes application, host and container metrics.
- **Node Exporter:** host CPU, memory and filesystem metrics.
- **cAdvisor:** container resource metrics.
- **Grafana:** provisions a Prometheus datasource and infrastructure dashboard.

## Network boundaries

- Public application traffic enters on TCP 80 and is proxied by host Nginx.
- The application is published only on `127.0.0.1:5000`.
- Grafana is published only on `127.0.0.1:3000`; access it through an SSH tunnel.
- Prometheus, Node Exporter and cAdvisor have no public host port mappings.
- `/metrics` is available to Prometheus on the private Docker network and blocked by public Nginx.

## Deployment and recovery

CI validates development pushes and pull requests. A successful push to `main` builds and scans the image, then publishes the exact commit SHA to GHCR. CD is configured to run after successful CI on `main`, but deployment is disabled until the repository variable `DEPLOYMENT_ENABLED` is explicitly set to `true`.

When enabled and configured, the server pulls that exact SHA, starts the Compose stack and checks both the application health endpoint and Nginx route. If a new release fails and a previous healthy release exists, the deployment script attempts to restore it.

This is a single-instance Compose deployment. A restart or rollback can cause a short interruption; it is not a zero-downtime or highly available architecture.
