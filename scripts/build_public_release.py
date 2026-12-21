"""Verify the project and emit a static-only Vercel Build Output API artifact.

This command never deploys. It runs tests before building, generates an explicitly
mock read-only demonstration, and rejects credential-shaped output. No research
API, provider secret, source tree or live experiment database is published.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".vercel" / "output"
SECRET = re.compile(rb"(?:sk-[A-Za-z0-9_-]{24,}|AQ\.[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{30,})")


def public_environment():
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("GEMINI_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "GOOGLE_API_KEY"))
           and key != "GEMINI_CREDENTIALS_JSON"}
    env.update(PYTHON_DOTENV_DISABLED="1", GEMINI_API_KEYS="", GEMINI_API_KEY="",
               GEMINI_CREDENTIALS_JSON="", GEMINI_HEALTH_EPOCH="1",
               DEEPSEEK_API_KEY="", OPENAI_API_KEY="")
    return env


def verify_static(directory: Path):
    # rglob does not descend directory links, whereas copytree follows them.
    # Reject links so verification and copying cover the same files.
    if directory.is_symlink() or any(path.is_symlink() for path in directory.rglob("*")):
        raise ValueError("Symbolic links are not permitted in public artifacts")
    required = [directory / "index.html", directory / "demo/api/runs.json",
                directory / "demo/api/health.json", directory / "demo/api/studies.json"]
    if not all(path.is_file() for path in required):
        raise ValueError("Public release is missing required app/demo files")
    runs = json.loads((directory / "demo/api/runs.json").read_text())
    if not isinstance(runs, list) or not runs or any(row.get("config", {}).get("provider") != "mock" for row in runs):
        raise ValueError("Generated demonstration must be explicitly mock")
    api = directory / "demo/api"
    for collection, rows in (("runs", runs), ("studies", json.loads((api / "studies.json").read_text()))):
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("Invalid public recording index")
        ids = [row.get("id") for row in rows]
        if any(not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", item) for item in ids):
            raise ValueError("Invalid public recording ID")
        for path in (api / collection).glob("*"):
            if path.name not in ids and path.name not in {item + ".json" for item in ids}:
                raise ValueError("Unindexed recording found in public artifact")
        for row in rows:
            provider = row.get("provider") if collection == "studies" else row.get("config", {}).get("provider")
            if provider != "mock":
                raise ValueError("Every public recording must be explicitly mock")
    health = json.loads((directory / "demo/api/health.json").read_text())
    providers = health.get("providers", {})
    if providers.get("gemini", {}).get("configured_keys") != 0 or any(
        providers.get(name, {}).get("configured") for name in ("deepseek", "openai")
    ):
        raise ValueError("Public demonstration exposed configured provider state")
    files = [p for p in directory.rglob("*") if p.is_file()]
    for path in files:
        if path.suffix in {".py", ".sqlite3", ".sqlite", ".db", ".env"} or path.name.startswith(".env"):
            raise ValueError("Private research material found in public artifact")
        if SECRET.search(path.read_bytes()):
            raise ValueError("Potential credential material found in public artifact")
    return len(files)


def main():
    env = public_environment()
    commands = [
        [sys.executable, "scripts/validate_goal.py"],
        [sys.executable, "-m", "pytest", "-q"],
        ["node", "--test", "web/tests/framing.test.mjs"],
        [shutil.which("npm") or "npm", "--prefix", "web", "run", "build", "--", "--mode", "public"],
    ]
    for command in commands:
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    # Vite copies web/public verbatim. Never retain stale or unindexed recordings.
    demo = ROOT / "web/dist/demo"
    if demo.exists():
        shutil.rmtree(demo)
    subprocess.run([sys.executable, "scripts/build_public_demo.py", "--output", str(demo)],
                   cwd=ROOT, env=env, check=True)
    count = verify_static(ROOT / "web/dist")
    # Hosted Linux CI supplies Chrome. Local release builds need no browser.
    if env.get("GITHUB_ACTIONS") == "true" and env.get("RUNNER_OS") == "Linux":
        subprocess.run([sys.executable, "scripts/check_board_ui.py"], cwd=ROOT, env=env, check=True)
        subprocess.run(["node", "web/scripts/check-sites.mjs"], cwd=ROOT, env=env, check=True, timeout=360)
    # The output directory is generated only; clean it so obsolete functions cannot survive.
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)
    shutil.copytree(ROOT / "web/dist", OUTPUT / "static")
    (OUTPUT / "config.json").write_text(json.dumps({
        "version": 3,
        "routes": [{"src": "^/$", "dest": "/index.html"}, {"handle": "filesystem"}],
    }, separators=(",", ":")))
    print(f"Validated static-only release: {count} files; no deployment performed.")


if __name__ == "__main__":
    main()
