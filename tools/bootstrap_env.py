"""Create a private local .env without printing secrets or replacing existing files."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import secrets

ROOT = Path(__file__).resolve().parents[1]
SECRET_KEYS = {
    "POSTGRES_PASSWORD", "TIMESCALE_PASSWORD", "JWT_SECRET_KEY",
    *(f"SEED_{user}_PASSWORD" for user in ("ADMIN", "GESTOR", "OPERADOR", "AUDITOR", "VIEWER")),
}


def bootstrap(template: Path, destination: Path) -> None:
    lines = template.read_text(encoding="utf-8").splitlines()
    result = []
    for line in lines:
        key = line.partition("=")[0]
        result.append(f"{key}={secrets.token_hex(32)}" if key in SECRET_KEYS else line)
    # Exclusive creation also protects against overwriting via a symlink.
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(result) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--production", action="store_true")
    args = parser.parse_args()
    try:
        bootstrap(ROOT / (".env.prod.example" if args.production else ".env.example"), ROOT / ".env")
    except FileExistsError:
        parser.exit(1, ".env ja existe; preservado. Edite-o localmente para configurar ou rotacionar segredos.\n")
    print(".env criado com segredos individuais. Consulte-o em editor local; nao publique seu conteudo.")


if __name__ == "__main__":
    main()
