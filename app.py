"""
SRE Incident Dashboard
A production-style incident management system with Prometheus-style alerting,
runbook generation, and SRE metrics (MTTR, MTTD, error budget).
"""

from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta
import json, uuid, random, os

app = Flask(__name__)
DATA_FILE = "data/incidents.json"

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def load_incidents():
    if not os.path.exists(DATA_FILE):
        return seed_incidents()
    with open(DATA_FILE) as f:
        return json.load(f)

def save_incidents(incidents):
    with open(DATA_FILE, "w") as f:
        json.dump(incidents, f, indent=2, default=str)

def seed_incidents():
    """Seed realistic mock incidents so the dashboard isn't empty on first run."""
    now = datetime.utcnow()
    incidents = [
        {
            "id": str(uuid.uuid4())[:8],
            "title": "Database connection pool exhaustion",
            "severity": "SEV1",
            "service": "auth-service",
            "alert_name": "DBConnectionPoolExhausted",
            "status": "resolved",
            "detected_at": (now - timedelta(hours=48, minutes=12)).isoformat(),
            "acknowledged_at": (now - timedelta(hours=48, minutes=5)).isoformat(),
            "resolved_at": (now - timedelta(hours=47, minutes=18)).isoformat(),
            "description": "Auth service DB pool hit 100% utilization causing login failures.",
            "root_cause": "Missing connection timeout config on the new replica set.",
            "runbook_generated": True,
        },
        {
            "id": str(uuid.uuid4())[:8],
            "title": "API latency spike > 2s (p99)",
            "severity": "SEV2",
            "service": "api-gateway",
            "alert_name": "HighAPILatency",
            "status": "resolved",
            "detected_at": (now - timedelta(hours=30)).isoformat(),
            "acknowledged_at": (now - timedelta(hours=29, minutes=50)).isoformat(),
            "resolved_at": (now - timedelta(hours=29, minutes=10)).isoformat(),
            "description": "p99 latency exceeded 2000ms threshold on /v2/patients endpoint.",
            "root_cause": "Unindexed query introduced in deploy v2.14.1.",
            "runbook_generated": True,
        },
        {
            "id": str(uuid.uuid4())[:8],
            "title": "Pod crash-looping in prod namespace",
            "severity": "SEV2",
            "service": "notification-service",
            "alert_name": "KubePodCrashLooping",
            "status": "resolved",
            "detected_at": (now - timedelta(hours=20)).isoformat(),
            "acknowledged_at": (now - timedelta(hours=19, minutes=55)).isoformat(),
            "resolved_at": (now - timedelta(hours=19, minutes=30)).isoformat(),
            "description": "notification-service pods entering CrashLoopBackOff after config map update.",
            "root_cause": "Invalid JSON in notification-config ConfigMap deployed at 14:02 UTC.",
            "runbook_generated": True,
        },
        {
            "id": str(uuid.uuid4())[:8],
            "title": "Memory usage > 90% on worker nodes",
            "severity": "SEV3",
            "service": "report-worker",
            "alert_name": "NodeMemoryHigh",
            "status": "resolved",
            "detected_at": (now - timedelta(hours=10)).isoformat(),
            "acknowledged_at": (now - timedelta(hours=9, minutes=45)).isoformat(),
            "resolved_at": (now - timedelta(hours=9, minutes=20)).isoformat(),
            "description": "Worker nodes exceeding 90% memory utilization during nightly report batch.",
            "root_cause": "Report batch job not releasing memory between facility iterations.",
            "runbook_generated": True,
        },
        {
            "id": str(uuid.uuid4())[:8],
            "title": "Error rate spike on billing endpoint",
            "severity": "SEV1",
            "service": "billing-service",
            "alert_name": "HighErrorRate",
            "status": "investigating",
            "detected_at": (now - timedelta(minutes=45)).isoformat(),
            "acknowledged_at": (now - timedelta(minutes=38)).isoformat(),
            "resolved_at": None,
            "description": "5xx error rate on /api/billing exceeded 5% threshold. ~230 failed requests/min.",
            "root_cause": "",
            "runbook_generated": True,
        },
        {
            "id": str(uuid.uuid4())[:8],
            "title": "Disk I/O saturation on primary DB",
            "severity": "SEV2",
            "service": "database",
            "alert_name": "DiskIOSaturation",
            "status": "open",
            "detected_at": (now - timedelta(minutes=8)).isoformat(),
            "acknowledged_at": None,
            "resolved_at": None,
            "description": "Primary PostgreSQL instance showing I/O wait > 80%. Queries degrading.",
            "root_cause": "",
            "runbook_generated": False,
        },
    ]
    os.makedirs("data", exist_ok=True)
    save_incidents(incidents)
    return incidents


# ---------------------------------------------------------------------------
# Prometheus-style alert rules (mock)
# ---------------------------------------------------------------------------

ALERT_RULES = [
    {
        "name": "HighErrorRate",
        "expr": "sum(rate(http_requests_total{status=~'5..'}[5m])) / sum(rate(http_requests_total[5m])) > 0.05",
        "severity": "SEV1",
        "for": "2m",
        "description": "Error rate exceeded 5% for 2 minutes.",
        "labels": {"team": "platform", "runbook": "runbooks/high-error-rate.md"},
    },
    {
        "name": "HighAPILatency",
        "expr": "histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m])) > 2",
        "severity": "SEV2",
        "for": "5m",
        "description": "p99 API latency > 2s for 5 minutes.",
        "labels": {"team": "platform", "runbook": "runbooks/high-latency.md"},
    },
    {
        "name": "KubePodCrashLooping",
        "expr": "rate(kube_pod_container_status_restarts_total[15m]) > 0",
        "severity": "SEV2",
        "for": "1m",
        "description": "Pod has been restarting more than once in 15 minutes.",
        "labels": {"team": "infra", "runbook": "runbooks/pod-crash-loop.md"},
    },
    {
        "name": "DBConnectionPoolExhausted",
        "expr": "db_connection_pool_available / db_connection_pool_size < 0.1",
        "severity": "SEV1",
        "for": "1m",
        "description": "Less than 10% of DB connections available.",
        "labels": {"team": "backend", "runbook": "runbooks/db-pool.md"},
    },
    {
        "name": "NodeMemoryHigh",
        "expr": "(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes > 0.90",
        "severity": "SEV3",
        "for": "10m",
        "description": "Node memory utilisation > 90% for 10 minutes.",
        "labels": {"team": "infra", "runbook": "runbooks/node-memory.md"},
    },
    {
        "name": "DiskIOSaturation",
        "expr": "rate(node_disk_io_time_seconds_total[5m]) > 0.8",
        "severity": "SEV2",
        "for": "5m",
        "description": "Disk I/O utilisation > 80% for 5 minutes.",
        "labels": {"team": "infra", "runbook": "runbooks/disk-io.md"},
    },
]


# ---------------------------------------------------------------------------
# Runbook templates
# ---------------------------------------------------------------------------

RUNBOOK_TEMPLATES = {
    "HighErrorRate": """# Runbook: High Error Rate

**Alert:** HighErrorRate  
**Severity:** SEV1  
**Owner:** Platform Team

## Symptoms
- HTTP 5xx error rate > 5% over a 2-minute window
- Users may experience failed requests or degraded service

## Immediate Actions (First 5 minutes)
1. Check service health: `kubectl get pods -n production`
2. Review recent deployments: `kubectl rollout history deployment/<service>`
3. Tail error logs: `kubectl logs -f deploy/<service> --tail=100 | grep ERROR`
4. Check downstream dependencies (DB, cache, external APIs)

## Investigation Steps
1. Identify which endpoint is failing — filter Prometheus by `handler` label
2. Correlate error spike with recent deploys or config changes
3. Check circuit breaker status on the API gateway
4. Review database slow query log for lock contention

## Escalation
- If not resolved in **15 minutes** → page on-call engineer
- If data loss suspected → escalate to SEV0 and notify VP Engineering

## Rollback
```bash
kubectl rollout undo deployment/<service> -n production
kubectl rollout status deployment/<service> -n production
```

## Resolution Checklist
- [ ] Root cause identified
- [ ] Error rate returned to baseline (< 0.5%)
- [ ] Post-mortem scheduled within 48 hours
- [ ] Action items logged in Jira
""",
    "HighAPILatency": """# Runbook: High API Latency

**Alert:** HighAPILatency  
**Severity:** SEV2  
**Owner:** Platform Team

## Symptoms
- p99 request latency > 2 seconds
- Users experience slow page loads or timeouts

## Immediate Actions
1. Identify slow endpoints: query Prometheus `histogram_quantile(0.99, ...)`
2. Check DB query performance: look for missing indexes or lock waits
3. Check cache hit ratio — a drop could indicate cache eviction or miss storm
4. Review pod resource utilisation: `kubectl top pods -n production`

## Investigation Steps
1. Pull APM traces for the slow endpoint (AppDynamics / Jaeger)
2. Check if latency correlates with a specific downstream service
3. Look for N+1 query patterns in recent code changes
4. Verify connection pool sizes are appropriate for current load

## Quick Fixes
- Scale up replicas: `kubectl scale deployment/<svc> --replicas=<n>`
- Temporarily increase DB connection pool limit
- Enable query result caching if query is read-heavy

## Resolution Checklist
- [ ] Latency returned to SLO (p99 < 500ms)
- [ ] Root cause documented
- [ ] Fix deployed or workaround in place
""",
    "KubePodCrashLooping": """# Runbook: Pod Crash Looping

**Alert:** KubePodCrashLooping  
**Severity:** SEV2  
**Owner:** Infrastructure Team

## Symptoms
- Pod restart count increasing continuously
- Service may be partially or fully unavailable

## Immediate Actions
1. Get pod status: `kubectl describe pod <pod-name> -n production`
2. Check exit code and last logs: `kubectl logs <pod-name> --previous`
3. Verify ConfigMaps and Secrets are valid
4. Check resource limits — OOMKilled exit code (137) = memory limit hit

## Common Causes
| Exit Code | Cause | Fix |
|-----------|-------|-----|
| 1 | Application error | Check app logs |
| 137 | OOMKilled | Increase memory limit |
| 139 | Segfault | Check native deps |
| 143 | SIGTERM not handled | Fix graceful shutdown |

## Resolution
```bash
# Restart deployment
kubectl rollout restart deployment/<service> -n production

# Scale down then up
kubectl scale deployment/<service> --replicas=0 -n production
kubectl scale deployment/<service> --replicas=3 -n production
```
""",
    "default": """# Runbook: {alert_name}

**Alert:** {alert_name}  
**Severity:** {severity}  
**Service:** {service}

## Symptoms
{description}

## Immediate Actions
1. Acknowledge the alert and join the incident bridge
2. Assess impact scope — how many users/services affected?
3. Check recent changes: deployments, config updates, infra changes
4. Review monitoring dashboards for correlated anomalies

## Investigation Steps
1. Collect metrics, logs, and traces from the time of the alert
2. Identify the blast radius — upstream and downstream services
3. Form a hypothesis and test it systematically
4. Document findings in real time in the incident channel

## Escalation Path
- **< 15 min** unresolved → escalate to senior on-call
- **< 30 min** unresolved → escalate to engineering lead
- **Data/security impact** → notify CISO and VP Engineering immediately

## Resolution Checklist
- [ ] Service restored to normal operation
- [ ] Root cause identified
- [ ] Stakeholder update sent
- [ ] Post-mortem scheduled
- [ ] Action items created
""",
}


# ---------------------------------------------------------------------------
# Metrics calculations
# ---------------------------------------------------------------------------

def calculate_metrics(incidents):
    resolved = [i for i in incidents if i["status"] == "resolved"
                and i.get("resolved_at") and i.get("detected_at")]

    def minutes_between(a, b):
        fmt = "%Y-%m-%dT%H:%M:%S.%f" if "." in a else "%Y-%m-%dT%H:%M:%S"
        try:
            ta = datetime.strptime(a[:26], fmt)
            tb = datetime.strptime(b[:26], fmt)
        except Exception:
            return 0
        return max(0, (tb - ta).total_seconds() / 60)

    # MTTR — mean time to resolve (detection → resolution)
    mttr_values = [minutes_between(i["detected_at"], i["resolved_at"]) for i in resolved]
    mttr = round(sum(mttr_values) / len(mttr_values), 1) if mttr_values else 0

    # MTTD — mean time to detect (we mock detection delay as 0–5 min before ack)
    acked = [i for i in resolved if i.get("acknowledged_at")]
    mttd_values = [minutes_between(i["detected_at"], i["acknowledged_at"]) for i in acked]
    mttd = round(sum(mttd_values) / len(mttd_values), 1) if mttd_values else 0

    # MTTA — mean time to acknowledge
    mtta = mttd  # same as above in this model

    # Error budget (assume 99.9% SLO = 43.8 min/month downtime allowed)
    slo_budget_minutes = 43.8
    downtime_this_month = sum(
        minutes_between(i["detected_at"], i["resolved_at"])
        for i in resolved
        if i["severity"] in ("SEV1", "SEV2")
    )
    budget_remaining = max(0, round(slo_budget_minutes - downtime_this_month, 1))
    budget_pct = round((budget_remaining / slo_budget_minutes) * 100, 1)

    sev_counts = {"SEV1": 0, "SEV2": 0, "SEV3": 0}
    for i in incidents:
        sev_counts[i.get("severity", "SEV3")] = sev_counts.get(i.get("severity", "SEV3"), 0) + 1

    return {
        "mttr_minutes": mttr,
        "mttd_minutes": mttd,
        "mtta_minutes": mtta,
        "total_incidents": len(incidents),
        "open_incidents": len([i for i in incidents if i["status"] == "open"]),
        "active_incidents": len([i for i in incidents if i["status"] == "investigating"]),
        "resolved_incidents": len(resolved),
        "error_budget_remaining_minutes": budget_remaining,
        "error_budget_remaining_pct": budget_pct,
        "severity_breakdown": sev_counts,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/incidents")
def get_incidents():
    incidents = load_incidents()
    incidents.sort(key=lambda i: i["detected_at"], reverse=True)
    return jsonify(incidents)


@app.route("/api/incidents", methods=["POST"])
def create_incident():
    data = request.json
    incident = {
        "id": str(uuid.uuid4())[:8],
        "title": data.get("title", "Untitled incident"),
        "severity": data.get("severity", "SEV3"),
        "service": data.get("service", "unknown"),
        "alert_name": data.get("alert_name", "ManualIncident"),
        "status": "open",
        "detected_at": datetime.utcnow().isoformat(),
        "acknowledged_at": None,
        "resolved_at": None,
        "description": data.get("description", ""),
        "root_cause": "",
        "runbook_generated": False,
    }
    incidents = load_incidents()
    incidents.append(incident)
    save_incidents(incidents)
    return jsonify(incident), 201


@app.route("/api/incidents/<incident_id>/acknowledge", methods=["POST"])
def acknowledge_incident(incident_id):
    incidents = load_incidents()
    for i in incidents:
        if i["id"] == incident_id:
            i["status"] = "investigating"
            i["acknowledged_at"] = datetime.utcnow().isoformat()
            save_incidents(incidents)
            return jsonify(i)
    return jsonify({"error": "Not found"}), 404


@app.route("/api/incidents/<incident_id>/resolve", methods=["POST"])
def resolve_incident(incident_id):
    data = request.json or {}
    incidents = load_incidents()
    for i in incidents:
        if i["id"] == incident_id:
            i["status"] = "resolved"
            i["resolved_at"] = datetime.utcnow().isoformat()
            i["root_cause"] = data.get("root_cause", "")
            save_incidents(incidents)
            return jsonify(i)
    return jsonify({"error": "Not found"}), 404


@app.route("/api/incidents/<incident_id>/runbook")
def get_runbook(incident_id):
    incidents = load_incidents()
    incident = next((i for i in incidents if i["id"] == incident_id), None)
    if not incident:
        return jsonify({"error": "Not found"}), 404

    alert = incident.get("alert_name", "default")
    template = RUNBOOK_TEMPLATES.get(alert, RUNBOOK_TEMPLATES["default"])
    runbook = template.format(
        alert_name=alert,
        severity=incident.get("severity", "SEV3"),
        service=incident.get("service", "unknown"),
        description=incident.get("description", ""),
    )

    # Mark runbook as generated
    incident["runbook_generated"] = True
    save_incidents(incidents)

    return jsonify({"incident_id": incident_id, "runbook": runbook, "alert_name": alert})


@app.route("/api/metrics")
def get_metrics():
    incidents = load_incidents()
    return jsonify(calculate_metrics(incidents))


@app.route("/api/alert-rules")
def get_alert_rules():
    return jsonify(ALERT_RULES)


@app.route("/api/simulate-alert", methods=["POST"])
def simulate_alert():
    """Simulate a Prometheus-style alert firing and auto-create an incident."""
    data = request.json or {}
    rule_name = data.get("rule_name")
    rule = next((r for r in ALERT_RULES if r["name"] == rule_name), None)
    if not rule:
        return jsonify({"error": "Unknown alert rule"}), 400

    services_map = {
        "HighErrorRate": "api-gateway",
        "HighAPILatency": "api-gateway",
        "KubePodCrashLooping": "notification-service",
        "DBConnectionPoolExhausted": "auth-service",
        "NodeMemoryHigh": "report-worker",
        "DiskIOSaturation": "database",
    }

    incident = {
        "id": str(uuid.uuid4())[:8],
        "title": f"[ALERT] {rule['description']}",
        "severity": rule["severity"],
        "service": services_map.get(rule_name, "unknown"),
        "alert_name": rule_name,
        "status": "open",
        "detected_at": datetime.utcnow().isoformat(),
        "acknowledged_at": None,
        "resolved_at": None,
        "description": rule["description"],
        "root_cause": "",
        "runbook_generated": False,
    }
    incidents = load_incidents()
    incidents.append(incident)
    save_incidents(incidents)
    return jsonify({"message": "Alert fired and incident created", "incident": incident}), 201


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    app.run(debug=True, port=5000)
