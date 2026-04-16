# SRE Incident Dashboard

A production-style **Site Reliability Engineering (SRE) Incident Management System** built with Python (Flask) and vanilla JS. Demonstrates real-world SRE concepts including incident lifecycle management, Prometheus-style alerting, automated runbook generation, and key SRE metrics (MTTR, MTTD, MTTA, error budget).

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?style=flat-square&logo=flask)
![SRE](https://img.shields.io/badge/SRE-Incident%20Management-red?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-gray?style=flat-square)

---

## Features

### Incident Lifecycle Management
- Create, acknowledge, investigate, and resolve incidents
- Severity classification: SEV1 (Critical) → SEV3 (Medium)
- Full audit trail with timestamps at each lifecycle stage

### Prometheus-Style Alert Rules
- 6 pre-loaded alert rules mirroring real Prometheus PromQL expressions
- Alerting on: error rate, API latency, pod crash loops, DB pool exhaustion, memory pressure, disk I/O saturation
- Simulate alert firing → auto-creates incidents (mimics Alertmanager webhook)

### Automated Runbook Generation
- Alert-specific runbooks auto-generated per incident
- Covers: symptoms, immediate actions, investigation steps, escalation paths, resolution checklists
- Rendered with Markdown formatting in the UI

### SRE Metrics Dashboard
- **MTTR** — Mean Time To Resolve
- **MTTD** — Mean Time To Detect
- **MTTA** — Mean Time To Acknowledge
- **Error Budget** — Real-time remaining budget against a 99.9% SLO (43.8 min/month)
- Incident volume sparkline chart (severity-coded)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Flask 3.0 |
| Storage | JSON flat file (production: swap for PostgreSQL) |
| Frontend | Vanilla JS, HTML5, CSS3 |
| Fonts | IBM Plex Mono + IBM Plex Sans |
| Alerting model | Prometheus / Alertmanager (mocked) |
| Observability concepts | AppDynamics, Prometheus, ELK (referenced in runbooks) |

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/sre-incident-dashboard.git
cd sre-incident-dashboard

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py

# 5. Open in browser
open http://localhost:5000
```

---

## Project Structure

```
sre-incident-dashboard/
├── app.py                  # Flask backend — routes, metrics, alert rules, runbook engine
├── requirements.txt
├── data/
│   └── incidents.json      # Persistent incident store (auto-created on first run)
├── templates/
│   └── dashboard.html      # Single-page dashboard UI
└── README.md
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/incidents` | List all incidents |
| `POST` | `/api/incidents` | Create a new incident |
| `POST` | `/api/incidents/:id/acknowledge` | Acknowledge an open incident |
| `POST` | `/api/incidents/:id/resolve` | Resolve an incident with root cause |
| `GET` | `/api/incidents/:id/runbook` | Generate runbook for an incident |
| `GET` | `/api/metrics` | MTTR, MTTD, MTTA, error budget |
| `GET` | `/api/alert-rules` | List Prometheus alert rule definitions |
| `POST` | `/api/simulate-alert` | Fire a mock Prometheus alert |

### Example: Create an incident

```bash
curl -X POST http://localhost:5000/api/incidents \
  -H "Content-Type: application/json" \
  -d '{
    "title": "API error rate spike on /v2/patients",
    "severity": "SEV1",
    "service": "api-gateway",
    "description": "5xx rate exceeded 5% threshold. ~200 errors/min observed."
  }'
```

### Example: Simulate a Prometheus alert firing

```bash
curl -X POST http://localhost:5000/api/simulate-alert \
  -H "Content-Type: application/json" \
  -d '{"rule_name": "HighErrorRate"}'
```

---

## SRE Concepts Demonstrated

### Incident Severity Classification
```
SEV1 — Critical: Full service outage or data loss risk. All hands.
SEV2 — High:     Significant degradation affecting many users.
SEV3 — Medium:   Partial degradation, workaround available.
```

### Alert Rule Format (Prometheus PromQL)
```yaml
- alert: HighErrorRate
  expr: >
    sum(rate(http_requests_total{status=~"5.."}[5m]))
    / sum(rate(http_requests_total[5m])) > 0.05
  for: 2m
  labels:
    severity: SEV1
  annotations:
    description: "Error rate exceeded 5% for 2 minutes"
    runbook: "runbooks/high-error-rate.md"
```

### Error Budget Calculation
```
SLO target:       99.9% uptime
Allowed downtime: 0.1% × 30 days × 24h × 60min = 43.8 min/month
Consumed:         Sum of SEV1/SEV2 incident durations this month
Remaining:        43.8 - consumed (shown as % and minutes)
```

---

## Production Extensions

This project is intentionally scoped as a portfolio demonstrator. Real production extensions would include:

- **PostgreSQL** backend instead of JSON file storage
- **Real Prometheus + Alertmanager** webhook integration
- **PagerDuty / OpsGenie** on-call routing
- **Kubernetes** event stream integration (`kubectl events`)
- **Slack bot** for incident notifications and status updates
- **Post-mortem templates** with Confluence or Notion export
- **SLO tracking** per service with burn rate alerts
- **Role-based access control** (Incident Commander vs. observer)

---

## Why I Built This

This project demonstrates core **SRE and Process Engineering competencies**:

- **Incident Command**: lifecycle from detection → acknowledgement → investigation → resolution
- **Blameless Post-Mortems**: root cause capture tied to each resolved incident
- **Change Risk Awareness**: alert rules encode what conditions trigger incidents
- **Toil Reduction**: automated runbook generation removes manual lookup overhead
- **Observability**: MTTR/MTTD/MTTA metrics provide data-driven reliability insights
- **Chaos Preparedness**: simulated alert firing tests the incident response workflow

---

## License

MIT — free to use, modify, and extend.
