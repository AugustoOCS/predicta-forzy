"""Prepare isolated real Compose validation; private material stays in ignored tmp/."""
from pathlib import Path
import json
import subprocess
import argparse
import uuid
from bootstrap_env import bootstrap

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--fresh-storage", action="store_true", help="Use separate image-validation volumes; preserve previous volumes")
parser.add_argument("--diagnostic-source-mount", action="store_true",
                    help="Mount final backend source readonly; does not validate distributable image")
args = parser.parse_args()
PRIVATE = ROOT / "tmp/stack-validation"
PRIVATE.mkdir(parents=True, exist_ok=True)
env = PRIVATE / ".env"
if not env.exists():
    bootstrap(ROOT / ".env.example", env)
# Never resolve the user's .env: replace the base service env_file before Compose.
base = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
base = base.replace("env_file: .env", f"env_file: {env.as_posix()}")
basefile = PRIVATE / "base.yml"
basefile.write_text(base, encoding="utf-8")
result = subprocess.run(["docker", "compose", "--project-directory", str(ROOT),
                         "--env-file", str(env), "-f", str(basefile),
                         "config", "--format", "json"], capture_output=True, text=True, check=True)
config = json.loads(result.stdout)
config["name"] = "predicta-validation"
ports = {"postgres": 15432, "timescaledb": 15434, "redis": 16379,
         "chromadb": 18001, "mosquitto": 11883, "opcua-simulator": 14840,
         "backend": 18000, "frontend": 13001}
for name, service in config["services"].items():
    service.pop("container_name", None)
    service["restart"] = "no"
    service["mem_limit"] = "2g" if name == "frontend" else "1g" if name in ("backend", "timescaledb") else "512m"
    for port in service.get("ports", []):
        port["published"] = str(ports[name])
        port["host_ip"] = "127.0.0.1"
backend = config["services"]["backend"]
backend["command"] = ["sh", "start.sh"]
if args.diagnostic_source_mount:
    backend.setdefault("volumes", []).append({"type": "bind", "source": str(ROOT / "backend"), "target": "/app", "read_only": True})
backend["environment"].update(OPENAI_API_KEY="", ANTHROPIC_API_KEY="",
    EXTERNAL_SENSORS_BASE_URL="", CORS_ORIGINS="http://localhost:13001",
    FRONTEND_BASE_URL="http://localhost:13001", DATABASE_URL="")
config["services"]["frontend"]["environment"]["NEXT_PUBLIC_API_URL"] = "http://localhost:18000"
config["services"]["frontend"]["build"].setdefault("args", {})["NEXT_PUBLIC_API_URL"] = "http://localhost:18000"
volume_prefix = "predicta-validation-image-" + uuid.uuid4().hex[:8] + "_" if args.fresh_storage else "predicta-validation_"
for name, volume in config.get("volumes", {}).items():
    volume["name"] = volume_prefix + name
for name, network in config.get("networks", {}).items():
    network["name"] = "predicta-validation_" + name
(PRIVATE / "compose.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
print("Prepared private isolated Compose config; loopback ports 18000 API / 13001 frontend.")
