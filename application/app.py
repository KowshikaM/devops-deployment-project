
import os
import time
import secrets
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template_string, g
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)

PrometheusMetrics(app, path="/metrics", export_defaults=True)

APP_VERSION = os.getenv("APP_VERSION", "local")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
SIMULATE_FAILURE = (
    os.getenv("SIMULATE_FAILURE", "false").strip().lower() == "true"
)

START_TIME = time.monotonic()

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DeployFlow | DevOps Dashboard</title>

<style>
:root {
    --bg: #090e1a;
    --panel: #111a2b;
    --panel2: #151f33;
    --border: #26344c;
    --text: #edf3ff;
    --muted: #8fa1bb;
    --blue: #5798ff;
    --cyan: #42d6e8;
    --green: #35d69a;
    --purple: #a78bfa;
    --red: #fb7185;
}

* { box-sizing: border-box; }

body {
    margin: 0;
    background:
        radial-gradient(ellipse at 15% 0%, #15294a 0%, transparent 38%),
        var(--bg);
    color: var(--text);
    font-family: Inter, Segoe UI, Arial, sans-serif;
}

button { font: inherit; }

.layout {
    display: flex;
    min-height: 100vh;
}

.sidebar {
    width: 245px;
    background: #0c1423;
    border-right: 1px solid var(--border);
    padding: 28px 18px;
    flex-shrink: 0;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 21px;
    font-weight: 800;
    margin-bottom: 42px;
}

.brand-icon {
    width: 38px;
    height: 38px;
    display: grid;
    place-items: center;
    background: linear-gradient(135deg, #438aff, #8765ed);
    border-radius: 11px;
    font-size: 20px;
}

.nav-label {
    color: #71839d;
    font-size: 11px;
    letter-spacing: 1.5px;
    margin: 25px 10px 12px;
}

.nav-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    margin: 5px 0;
    border-radius: 9px;
    color: var(--muted);
    font-size: 14px;
}

.nav-item.active {
    color: white;
    background: #1c3152;
    border: 1px solid #294b78;
}

.sidebar-bottom {
    margin-top: 65px;
    padding: 14px;
    border: 1px solid var(--border);
    border-radius: 12px;
    font-size: 12px;
    color: var(--muted);
    line-height: 1.8;
}

.main {
    flex: 1;
    min-width: 0;
    padding: 30px 4%;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    flex-wrap: wrap;
    margin-bottom: 35px;
}

.eyebrow {
    color: var(--blue);
    font-size: 11px;
    letter-spacing: 2px;
    font-weight: 700;
}

h1 {
    font-size: clamp(25px, 4vw, 32px);
    margin: 9px 0;
}

.subtitle {
    color: var(--muted);
    font-size: 14px;
}

.top-actions {
    display: flex;
    gap: 10px;
    align-items: center;
}

.button {
    border: 1px solid var(--border);
    background: var(--panel2);
    color: white;
    border-radius: 9px;
    padding: 11px 16px;
    cursor: pointer;
    transition: .2s;
}

.button:hover {
    border-color: var(--blue);
    transform: translateY(-1px);
}

.button.primary {
    background: #2868d7;
    border-color: #438aff;
}

.button:disabled {
    opacity: .6;
    cursor: wait;
}

.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: #12352e;
    color: var(--green);
    padding: 8px 13px;
    border-radius: 30px;
    font-size: 12px;
    font-weight: 700;
}

.dot {
    width: 8px;
    height: 8px;
    background: currentColor;
    border-radius: 50%;
    box-shadow: 0 0 12px currentColor;
}

.grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
}

.card {
    background: linear-gradient(145deg, var(--panel), #101827);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 21px;
    min-width: 0;
}

.card-label {
    color: var(--muted);
    font-size: 13px;
}

.metric {
    font-size: 27px;
    font-weight: 750;
    margin: 17px 0 7px;
    overflow-wrap: anywhere;
}

.card-note {
    color: var(--muted);
    font-size: 12px;
}

.green { color: var(--green); }
.blue { color: var(--blue); }
.purple { color: var(--purple); }
.cyan { color: var(--cyan); }

.section {
    margin-top: 27px;
}

.section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 15px;
}

h2 {
    font-size: 17px;
    margin: 0;
}

.section-note {
    color: var(--muted);
    font-size: 12px;
}

.pipeline {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 10px;
}

.stage {
    position: relative;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 19px 10px;
    text-align: center;
}

.stage-icon {
    font-size: 24px;
    margin-bottom: 12px;
}

.stage-name {
    font-size: 12px;
    font-weight: 700;
}

.stage-desc {
    color: var(--muted);
    font-size: 10px;
    margin-top: 7px;
}

.stage-arrow {
    color: var(--blue);
    position: absolute;
    right: -12px;
    top: 45%;
    z-index: 1;
    font-size: 16px;
}

.two-columns {
    display: grid;
    grid-template-columns: 1.25fr 1fr;
    gap: 17px;
}

.info-row {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 15px 0;
    border-bottom: 1px solid var(--border);
    font-size: 13px;
}

.info-row:last-child { border: 0; }

.info-row span:first-child { color: var(--muted); }

.value { text-align: right; overflow-wrap: anywhere; }

.architecture {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 9px;
    padding: 13px 0;
}

.arch-box {
    width: min(100%, 270px);
    padding: 12px;
    text-align: center;
    border: 1px solid #35547d;
    border-radius: 9px;
    background: #172944;
    font-size: 13px;
}

.arch-arrow { color: var(--blue); }

.arch-small {
    font-size: 11px;
    color: var(--muted);
}

.health-result {
    margin-top: 14px;
    padding: 12px;
    background: #101c2d;
    border: 1px solid var(--border);
    border-radius: 9px;
    color: var(--muted);
    font-size: 12px;
    min-height: 42px;
}

.footer {
    text-align: center;
    color: #61728b;
    font-size: 11px;
    margin: 35px 0 10px;
}

@media(max-width: 1050px) {
    .grid { grid-template-columns: repeat(2, 1fr); }
    .pipeline { grid-template-columns: repeat(3, 1fr); }
    .stage-arrow { display: none; }
}

@media(max-width: 720px) {
    .sidebar { display: none; }
    .main { padding: 22px 17px; }
    .two-columns { grid-template-columns: 1fr; }
}

@media(max-width: 420px) {
    .grid { grid-template-columns: 1fr 1fr; gap: 9px; }
    .card { padding: 14px; }
    .metric { font-size: 21px; }
    .pipeline { grid-template-columns: repeat(2, 1fr); }
}
</style>
</head>

<body>
<div class="layout">

<aside class="sidebar">
    <div class="brand">
        <div class="brand-icon">⇧</div>
        <span>DeployFlow</span>
    </div>

    <div class="nav-label">WORKSPACE</div>
    <div class="nav-item active">▦ &nbsp; Overview</div>
    <div class="nav-item">⇄ &nbsp; CI/CD Pipeline</div>
    <div class="nav-item">◉ &nbsp; Monitoring</div>
    <div class="nav-item">▤ &nbsp; Deployment History</div>

    <div class="nav-label">INFRASTRUCTURE</div>
    <div class="nav-item">▣ &nbsp; Containers</div>
    <div class="nav-item">⌘ &nbsp; Server Health</div>

    <div class="sidebar-bottom">
        <strong style="color:white">Auriseg DevOps Case Study</strong><br>
        Automated Deployment<br>
        Docker · Flask · Prometheus<br>
        <span class="green">● Application interface active</span>
    </div>
</aside>

<main class="main">

    <header class="topbar">
        <div>
            <div class="eyebrow">DEVOPS CONTROL CENTER</div>
            <h1>Deployment Overview</h1>
            <div class="subtitle">
                Monitor your application and deployment environment.
            </div>
        </div>

        <div class="top-actions">
            <div class="status-pill" id="topStatus">
                <span class="dot"></span>
                <span id="statusText">Checking...</span>
            </div>
            <button class="button primary" id="refreshBtn"
                    onclick="refreshStatus()">↻ Refresh</button>
        </div>
    </header>

    <section class="grid">

        <div class="card">
            <div class="card-label">Application Status</div>
            <div class="metric green" id="appStatus">Checking</div>
            <div class="card-note">Live health endpoint</div>
        </div>

        <div class="card">
            <div class="card-label">Application Version</div>
            <div class="metric blue" id="version">{{ version }}</div>
            <div class="card-note">Currently running build</div>
        </div>

        <div class="card">
            <div class="card-label">Environment</div>
            <div class="metric purple">{{ environment }}</div>
            <div class="card-note">Configured runtime environment</div>
        </div>

        <div class="card">
            <div class="card-label">Application Uptime</div>
            <div class="metric cyan" id="uptime">Loading</div>
            <div class="card-note">Since this process started</div>
        </div>

    </section>

    <section class="section">
        <div class="section-heading">
            <h2>CI/CD Pipeline</h2>
            <span class="section-note">Deployment workflow overview</span>
        </div>

        <div class="pipeline">
            <div class="stage">
                <div class="stage-icon">⌘</div>
                <div class="stage-name">Git Push</div>
                <div class="stage-desc">Source code</div>
                <span class="stage-arrow">→</span>
            </div>

            <div class="stage">
                <div class="stage-icon">⚙</div>
                <div class="stage-name">Build</div>
                <div class="stage-desc">Application build</div>
                <span class="stage-arrow">→</span>
            </div>

            <div class="stage">
                <div class="stage-icon">✓</div>
                <div class="stage-name">Test</div>
                <div class="stage-desc">Automated tests</div>
                <span class="stage-arrow">→</span>
            </div>

            <div class="stage">
                <div class="stage-icon">⌕</div>
                <div class="stage-name">Security Scan</div>
                <div class="stage-desc">Trivy scanning</div>
                <span class="stage-arrow">→</span>
            </div>

            <div class="stage">
                <div class="stage-icon">▣</div>
                <div class="stage-name">Docker</div>
                <div class="stage-desc">Container image</div>
                <span class="stage-arrow">→</span>
            </div>

            <div class="stage">
                <div class="stage-icon">⇧</div>
                <div class="stage-name">Deploy</div>
                <div class="stage-desc">Linux server</div>
            </div>
        </div>
    </section>

    <section class="section two-columns">

        <div class="card">
            <div class="section-heading">
                <h2>Application Details</h2>
                <span class="section-note">Runtime information</span>
            </div>

            <div class="info-row">
                <span>Application</span>
                <span class="value">DeployFlow</span>
            </div>

            <div class="info-row">
                <span>Framework</span>
                <span class="value">Python / Flask</span>
            </div>

            <div class="info-row">
                <span>Container platform</span>
                <span class="value">Docker</span>
            </div>

            <div class="info-row">
                <span>Metrics endpoint</span>
                <span class="value">/metrics</span>
            </div>

            <div class="info-row">
                <span>Health endpoint</span>
                <span class="value">/health</span>
            </div>

            <div class="info-row">
                <span>Last checked</span>
                <span class="value" id="lastChecked">Not checked yet</span>
            </div>

            <button class="button" style="width:100%;margin-top:17px"
                    onclick="runHealthCheck()">
                Run Health Check →
            </button>

            <div class="health-result" id="healthResult">
                Click the button to check application health.
            </div>
        </div>

        <div class="card">
            <div class="section-heading">
                <h2>Deployment Architecture</h2>
                <span class="section-note">Application flow</span>
            </div>

            <div class="architecture">
                <div class="arch-box">⌘ &nbsp; GitHub Repository</div>
                <div class="arch-arrow">↓</div>
                <div class="arch-box">⚙ &nbsp; GitHub Actions CI/CD</div>
                <div class="arch-arrow">↓</div>
                <div class="arch-box">▣ &nbsp; Docker Container</div>
                <div class="arch-arrow">↓</div>
                <div class="arch-box">⇄ &nbsp; Nginx Reverse Proxy</div>
                <div class="arch-arrow">↓</div>
                <div class="arch-box">◉ &nbsp; Flask Web Application</div>
                <div class="arch-small">
                    Monitoring: Prometheus + Grafana
                </div>
            </div>
        </div>

    </section>

    <footer class="footer">
        DeployFlow · Automated Website Deployment and Infrastructure Monitoring
        <br><br>
        Built with Flask, Docker, GitHub Actions, Nginx and Prometheus
    </footer>

</main>
</div>

<script nonce="{{ nonce }}">
const statusElement = document.getElementById("appStatus");
const topStatus = document.getElementById("topStatus");
const statusText = document.getElementById("statusText");
const healthResult = document.getElementById("healthResult");

function formatUptime(seconds) {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);

    if (days > 0) return `${days}d ${hours}h`;
    if (hours > 0) return `${hours}h ${minutes}m`;
    if (minutes > 0) return `${minutes}m ${secs}s`;
    return `${secs}s`;
}

async function refreshStatus() {
    const button = document.getElementById("refreshBtn");
    button.disabled = true;
    button.textContent = "Checking...";

    try {
        const response = await fetch("/api/status", {cache: "no-store"});
        const data = await response.json();

        const healthy = response.ok && data.status === "healthy";

        statusElement.textContent = healthy ? "Healthy" : "Unhealthy";
        statusElement.className = healthy ? "metric green" : "metric";
        statusElement.style.color = healthy ? "var(--green)" : "var(--red)";

        statusText.textContent = healthy ? "Application Online" : "Application Issue";
        topStatus.style.color = healthy ? "var(--green)" : "var(--red)";
        topStatus.style.background = healthy ? "#12352e" : "#451f2a";

        document.getElementById("version").textContent = data.version || "Unknown";
        document.getElementById("uptime").textContent =
            formatUptime(data.uptime_seconds || 0);

        document.getElementById("lastChecked").textContent =
            new Date().toLocaleTimeString();

        healthResult.textContent = healthy
            ? "✓ Application health check passed. The service is responding."
            : "✕ Health check failed. Check the application logs.";

        healthResult.style.color = healthy ? "var(--green)" : "var(--red)";

    } catch (error) {
        statusElement.textContent = "Unavailable";
        statusElement.style.color = "var(--red)";
        statusText.textContent = "Connection Error";
        healthResult.textContent = "Unable to contact the application.";
        healthResult.style.color = "var(--red)";
    } finally {
        button.disabled = false;
        button.textContent = "↻ Refresh";
    }
}

async function runHealthCheck() {
    healthResult.textContent = "Running health check...";
    await refreshStatus();
}

refreshStatus();
setInterval(refreshStatus, 10000);
</script>

</body>
</html>
"""


@app.before_request
def create_csp_nonce():
    g.csp_nonce = secrets.token_urlsafe(16)


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault(
        "Referrer-Policy", "strict-origin-when-cross-origin"
    )
    response.headers.setdefault(
        "Content-Security-Policy",
        f"default-src 'self'; "
        f"script-src 'nonce-{g.csp_nonce}'; "
        f"style-src 'self' 'unsafe-inline'; "
        f"connect-src 'self'; "
        f"object-src 'none'; "
        f"base-uri 'self'; "
        f"frame-ancestors 'none'"
    )
    return response


@app.get("/")
def index():
    return render_template_string(
        PAGE,
        version=APP_VERSION,
        environment=ENVIRONMENT,
        nonce=g.csp_nonce
    )


@app.get("/api/status")
def api_status():
    healthy = not SIMULATE_FAILURE

    data = {
        "status": "healthy" if healthy else "unhealthy",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "uptime_seconds": round(time.monotonic() - START_TIME),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    return jsonify(data), 200 if healthy else 503


@app.get("/health")
def health():
    if SIMULATE_FAILURE:
        return jsonify({
            "status": "unhealthy",
            "reason": "Controlled rollback demonstration"
        }), 503

    return jsonify({
        "status": "healthy",
        "version": APP_VERSION
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
