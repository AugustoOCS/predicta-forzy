"""Exercise the isolated PostgreSQL/Timescale stack; write sanitized evidence."""
from pathlib import Path
from datetime import datetime, timezone
import json
import subprocess
import time
import os
import sys
import hashlib
import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/evidence"
PRIVATE = ROOT / "tmp/stack-validation"
config = json.loads((PRIVATE / "compose.json").read_text())
env = config["services"]["backend"]["environment"]
COMPOSE = ["docker", "compose", "-f", str(PRIVATE / "compose.json"), "-p", "predicta-validation"]

def command(*args, **kwargs):
    result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", **kwargs)
    text = result.stdout + result.stderr
    for key, value in env.items():
        if value and any(part in key for part in ("PASSWORD", "SECRET", "API_KEY")):
            text = text.replace(str(value), "[REDACTED]")
    return {"exit_code": result.returncode, "output": text.strip()}

def compose(*args):
    return command(*COMPOSE, *args)

report = {"timestamp": datetime.now(timezone.utc).isoformat(), "project": "predicta-validation",
          "storage": "PostgreSQL16 + TimescaleDB16; new project volumes", "checks": [],
          "llm": "offline; OpenAI and Anthropic keys explicitly empty"}
previous_path = OUT / "stack_validation.json"
if previous_path.exists():
    previous = json.loads(previous_path.read_text(encoding="utf-8"))
    report["previous_attempts"] = previous.get("previous_attempts", [])
    if previous.get("result") == "blocked_before_container_start":
        report["previous_attempts"].append(previous)
client = httpx.Client(base_url="http://127.0.0.1:18000", timeout=90)
for attempt in range(90):
    try:
        if client.get("/health/ready").status_code == 200:
            break
    except httpx.HTTPError:
        pass
    time.sleep(2)
else:
    raise RuntimeError("Real stack readiness timeout")

def check(name, method, path, expected=200, **kwargs):
    response = client.request(method, path, **kwargs)
    try:
        body = response.json()
    except ValueError:
        body = response.text[:1000]
    if isinstance(body, dict):
        body = {k: v for k, v in body.items() if k not in ("access_token", "refresh_token")}
    report["checks"].append({"name": name, "status": response.status_code,
        "expected": expected, "passed": response.status_code == expected, "response": body})
    return response

check("liveness", "GET", "/health")
check("database readiness", "GET", "/health/ready")
check("anonymous users rejected by role guard", "GET", "/api/v1/users", expected=403)
check("anonymous ML rejected", "POST", "/api/v1/ml/baseline/predict", expected=401, json={"asset_tag": "MTR-F01"})
for username in ("admin", "viewer"):
    response = check(username + " database login", "POST", "/api/v1/auth/login",
        json={"username": username, "password": env["SEED_" + username.upper() + "_PASSWORD"]})
    token = response.json()["access_token"]
    if username == "admin":
        admin_headers = {"Authorization": "Bearer " + token}
    else:
        check("viewer users denied", "GET", "/api/v1/users", expected=403,
              headers={"Authorization": "Bearer " + token})
client.headers.update(admin_headers)
check("seed users", "GET", "/api/v1/users")
check("seed asset", "GET", "/api/v1/assets/MTR-F01")
check("real historical latest", "GET", "/api/v1/telemetry/MTR-F01/latest")
check("simulated OPC-UA live latest", "GET", "/api/v1/telemetry/MTR-001/latest")
check("ML model status", "GET", "/api/v1/ml/status")
check("ML imported historical prediction", "POST", "/api/v1/ml/baseline/predict", json={"asset_tag": "MTR-F01"})
check("ML missing normal attestation rejected", "POST", "/api/v1/ml/train", expected=422, json={"asset_tag": "MTR-F01"})
fault = check("ML fault on live simulated OPC-UA", "POST", "/api/v1/ml/fault/predict", json={"asset_tag": "MTR-001"}).json()
grounded = check("RAG grounded offline", "POST", "/api/v1/rag/chat", json={"asset_tag": "MTR-F01", "message": "O que causa desgaste de rolamento?"}).json()
unknown = check("RAG unknown abstention", "POST", "/api/v1/rag/chat", json={"message": "Qual a pressão de operação do óleo hidráulico da prensa?"}).json()
report["semantic_checks"] = {"rag_sources_present": len(grounded.get("sources", [])) > 0,
    "rag_offline": grounded.get("mode") == "offline", "unknown_has_no_sources": unknown.get("sources") == [],
    "live_fault_available_and_simulated": fault.get("available") is True and fault.get("simulated") is True}
report["docker"] = command("docker", "version", "--format", "{{json .}}")
report["containers"] = compose("ps", "--all", "--format", "json")
report["images"] = compose("images", "--format", "json")
image_ids = compose("images", "-q")["output"].splitlines()
report["image_digests"] = [command("docker", "image", "inspect", image_id, "--format",
    '{{json .Id}} {{json .RepoTags}} {{json .RepoDigests}}') for image_id in sorted(set(image_ids))]
report["migrations"] = compose("exec", "-T", "backend", "alembic", "current")
report["seed_idempotence"] = compose("exec", "-T", "backend", "python", "-m", "app.scripts.seed")
report["import_idempotence"] = compose("exec", "-T", "backend", "python", "-m", "app.scripts.import_history", "data/history_forzy_iolink.csv")
report["python_packages"] = compose("exec", "-T", "backend", "pip", "freeze")
report["node_version"] = compose("exec", "-T", "frontend", "node", "--version")
report["timescale"] = compose("exec", "-T", "timescaledb", "psql", "-U", "forzy", "-d", "forzy_timeseries", "-At", "-c",
    "SELECT extname,extversion FROM pg_extension; SELECT asset_tag,count(*),min(time),max(time) FROM telemetry_processed GROUP BY asset_tag ORDER BY asset_tag; SELECT hypertable_name FROM timescaledb_information.hypertables;")
report["catalog"] = compose("exec", "-T", "postgres", "psql", "-U", "forzy", "-d", "forzy_catalog", "-At", "-c",
    "SELECT version(); SELECT count(*) FROM assets; SELECT count(*) FROM users;")
report["backend_logs"] = compose("logs", "--no-color", "--tail", "120", "backend")
if "--host-api" in sys.argv:
    host_env = os.environ.copy()
    host_env.update({k: str(v) for k, v in env.items() if v is not None})
    host_env.update(POSTGRES_HOST="127.0.0.1", POSTGRES_PORT="15432", TIMESCALE_HOST="127.0.0.1", TIMESCALE_PORT="15434", OPENAI_API_KEY="", ANTHROPIC_API_KEY="")
    def host_module(*args):
        return command(sys.executable, "-m", *args, cwd=ROOT / "backend", env=host_env)
    report["api_runtime"] = "Final source on host .venv with unmodified application lifespan against real Docker PostgreSQL/TimescaleDB"
    report["distributable_image_validated"] = False
    report["image_blocker"] = "Initial ENOSPC build produced zero-byte start.sh and unusable sqlalchemy; readonly source mount did not repair packages"
    report["migrations"] = host_module("alembic", "current")
    report["seed_idempotence"] = host_module("app.scripts.seed")
    report["import_idempotence"] = host_module("app.scripts.import_history", "data/history_forzy_iolink.csv")
    report["python_packages"] = host_module("pip", "freeze")
report["passed"] = all(item["passed"] for item in report["checks"]) and all(report["semantic_checks"].values())
report["runtime_validated"] = report["passed"] and all(report[key]["exit_code"] == 0 for key in ("timescale", "catalog", "migrations", "seed_idempotence", "import_idempotence"))
if "--host-api" not in sys.argv:
    report["api_runtime"] = "Distributable backend container; no host API or source mount"
    container_id = compose("ps", "-q", "backend")["output"]
    inspection = command("docker", "inspect", container_id, "--format", '{{json .Mounts}}')
    mounts = json.loads(inspection["output"]) if inspection["exit_code"] == 0 else []
    report["no_backend_source_mount"] = inspection["exit_code"] == 0 and not any(m["Destination"].startswith("/app") for m in mounts)
    report["backend_image"] = command("docker", "inspect", container_id, "--format", '{{.Image}}')
    paths = [p.relative_to(ROOT / "backend").as_posix() for p in (ROOT / "backend/app").rglob("*.py")]
    paths += ["start.sh", "pyproject.toml", "requirements.lock"]
    script = "import hashlib,json; from pathlib import Path; print(json.dumps({p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in " + repr(paths) + "}))"
    actual = compose("exec", "-T", "backend", "python", "-c", script)
    expected = {p: hashlib.sha256((ROOT / "backend" / p).read_bytes()).hexdigest() for p in paths}
    report["source_hashes_match"] = actual["exit_code"] == 0 and json.loads(actual["output"]) == expected
    report["source_hashes"] = expected
    report["container_readiness"] = compose("exec", "-T", "backend", "python", "-c", "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health/ready').read().decode())")
    front = httpx.get("http://127.0.0.1:13001/login", timeout=60)
    # Login is client-rendered; raw HTML contains the app shell, not form labels.
    report["frontend_http"] = {"status": front.status_code, "next_app_shell_present": "/_next/static/" in front.text}
    captures = json.loads((OUT / "screenshots/capture-results.json").read_text(encoding="utf-8"))
    frontend_id = compose("ps", "-q", "frontend")["output"]
    started = command("docker", "inspect", frontend_id, "--format", '{{.State.StartedAt}}')["output"]
    report["browser_checks"] = {"five_routes": len(captures.get("captures", [])) == 5,
        "no_errors": captures.get("errors") == [],
        "container_origin": all(c["finalUrl"].startswith("http://localhost:13001/") for c in captures.get("captures", [])),
        "container_environment": captures.get("fixture", "").startswith("Final production Docker images"),
        "login_validated": "logged in through UI" in captures.get("loginValidation", ""),
        "captured_after_container_start": datetime.fromisoformat(captures["capturedAt"]) >= datetime.fromisoformat(started)}
    report["distributable_image_validated"] = all((report["runtime_validated"], report["no_backend_source_mount"], report["source_hashes_match"], report["container_readiness"]["exit_code"] == 0, report["node_version"]["exit_code"] == 0, front.status_code == 200, "/_next/static/" in front.text, all(report["browser_checks"].values())))
OUT.mkdir(exist_ok=True)
(OUT / "stack_validation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"passed": report["passed"], "checks": [{"name": c["name"], "passed": c["passed"], "status": c["status"]} for c in report["checks"]]}, indent=2))
if not report.get("distributable_image_validated", False) and "--host-api" not in sys.argv:
    raise SystemExit("Container image validation did not pass")
