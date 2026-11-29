"""Run browser checks against isolated production containers; keep credentials private."""
from pathlib import Path
import json
import os
import subprocess

ROOT = Path(__file__).resolve().parents[1]
private = ROOT / "tmp/stack-validation"
config = json.loads((private / "compose.json").read_text(encoding="utf-8"))
settings = config["services"]["backend"]["environment"]
(private / "browser-credentials.json").write_text(json.dumps({"username": "admin", "password": settings["SEED_ADMIN_PASSWORD"]}), encoding="utf-8")
env = os.environ.copy()
env.update(EVIDENCE_FRONTEND="http://localhost:13001", EVIDENCE_API="http://127.0.0.1:18000",
           EVIDENCE_CREDENTIALS="../tmp/stack-validation/browser-credentials.json",
           EVIDENCE_DESCRIPTION="Final production Docker images; PostgreSQL and TimescaleDB; explicit UTC import; no host API/source mount; LLM offline.")
raise SystemExit(subprocess.run(["node", "tools/capture_evidence.cjs"], cwd=ROOT, env=env).returncode)
