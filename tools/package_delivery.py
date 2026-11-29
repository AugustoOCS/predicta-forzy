"""Package tracked/nonignored deliverables, excluding local runtime and secrets."""
from pathlib import Path
import hashlib
import json
import subprocess
import zipfile
import argparse
import re

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT.parent / "Predicta_Entrega_Final_Sprint4.zip"
FORBIDDEN_PARTS = {".git", ".venv", "node_modules", ".next", "tmp", "__pycache__"}
TEXT_EXTENSIONS = {".py", ".md", ".txt", ".ts", ".tsx", ".json", ".yaml", ".yml", ".toml"}


def verify_archive(path):
    """Verify every payload against its manifest without extracting or needing Git."""
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, "Corrupt ZIP member"
        names = archive.namelist()
        assert len(names) == len(set(names)), "Duplicate ZIP members"
        prefix = "predicta-forzy/"
        manifest_name = prefix + "DELIVERY_MANIFEST.json"
        manifest = json.loads(archive.read(manifest_name))
        expected = {manifest_name}
        for entry in manifest["files"]:
            name = entry["path"]
            assert not Path(name).is_absolute() and ".." not in Path(name).parts, name
            assert not FORBIDDEN_PARTS.intersection(Path(name).parts), name
            assert not (Path(name).name.startswith(".env") and not Path(name).name.endswith(".example")), name
            full = prefix + name
            data = archive.read(full)
            assert len(data) == entry["bytes"], name
            assert hashlib.sha256(data).hexdigest() == entry["sha256"], name
            expected.add(full)
        assert set(names) == expected, "ZIP contains undeclared files"
    return len(expected)


def main():
    listed = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    ).decode("utf-8").split("\0")
    paths = []
    for name in sorted(set(listed)):
        path = ROOT / name
        if not name or not path.is_file() or name == "DELIVERY_MANIFEST.json":
            continue
        assert not FORBIDDEN_PARTS.intersection(Path(name).parts), name
        assert path.name not in {".env", ".env.local", "evidence-credentials.json"}, name
        assert not (path.name.startswith(".env") and not path.name.endswith(".example")), name
        if path.suffix in {".zip", ".log"}:
            continue
        if path.suffix in TEXT_EXTENSIONS:
            text = path.read_text(encoding="utf-8")
            assert not any(ord(c) < 32 and c not in "\n\r\t" for c in text), name
        paths.append((name, path))
    # Compare locally configured secrets without printing or storing their values.
    secrets = []
    for env_name in (".env", ".env.local", "backend/.env"):
        env_path = ROOT / env_name
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            key, value = line.split("=", 1)
            value = value.strip().strip("\"'")
            if re.search(r"KEY|PASSWORD|TOKEN|SECRET", key) and len(value) >= 16:
                secrets.append(value.encode("utf-8"))
    for name, path in paths:
        data = path.read_bytes()
        assert not any(secret in data for secret in secrets), "Configured secret found in: " + name
    manifest = {
        "base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
        "delivery": "Local revision; no remote publication; secrets/runtime excluded",
        "files": [{"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "bytes": path.stat().st_size} for name, path in paths],
    }
    manifest_path = ROOT / "DELIVERY_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    paths.append((manifest_path.name, manifest_path))
    with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in paths:
            archive.write(path, f"predicta-forzy/{name}")
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert "predicta-forzy/output/pdf/Predicta_Documentacao_Final_Sprint4.pdf" in names
        assert "predicta-forzy/docs/evidence/scenarios.json" in names
        assert "predicta-forzy/docs/Documentacao_Final_Sprint4.md" in names
    verify_archive(ARCHIVE)
    print(json.dumps({"archive": str(ARCHIVE), "files": len(paths),
                      "bytes": ARCHIVE.stat().st_size,
                      "sha256": hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, help="Check an existing ZIP, including every SHA256")
    args = parser.parse_args()
    if args.verify:
        print(json.dumps({"verified_files": verify_archive(args.verify), "archive": str(args.verify)}))
    else:
        main()
