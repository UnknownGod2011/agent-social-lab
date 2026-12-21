"""Prepare independent Git repositories or exercise the pipeline with trusted authored files."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.webstudy import CAPS, CONTRACTS, SPEC, STARTER, digest, encode, run_team, schedule

FIXTURES = ROOT / "tests/website"
STAMP = "2000-01-01T00:00:00+00:00"


def git(folder: Path, *args: str) -> str:
    # Do not inherit an enclosing checkout's hooks, index, alternates, signing or identity.
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TEMP", "TMP") if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE=STAMP, GIT_COMMITTER_DATE=STAMP, GIT_ATTR_NOSYSTEM="1")
    result = subprocess.run(
        ["git", "-c", "user.name=Workshop", "-c", "user.email=fixture@example.invalid",
         "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + os.devnull, *args],
        cwd=folder, env=env, check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def snapshot(folder: Path, phase: str, files: dict[str, str]) -> str:
    if files.keys() != STARTER.keys() or files["index.html"] != STARTER["index.html"]:
        raise ValueError("Invalid file set")
    for name, source in files.items():
        (folder / name).write_bytes(source.encode("utf-8"))
    git(folder, "add", "--", *STARTER)
    git(folder, "commit", "-q", "--allow-empty", "-m", phase)
    return git(folder, "rev-parse", "HEAD")


def fixture(payload: str, cap: int) -> str:
    """Wiring check only. Authored files have access to the answer by design."""
    view = json.loads(payload)
    if view["phase"] == "prepare":
        return encode({"text": "Scripted warm-up marker."})
    path = FIXTURES / view["phase"] / view["owned_file"]
    return encode(dict(text="Scripted file check.", to=None,
                       source=path.read_text(encoding="utf-8") if path.exists() else None))


def prepare(out: Path, seed: int, *, rehearse: bool = False, pilot: bool = False) -> dict:
    if pilot and rehearse:
        raise ValueError("The reference is for the development brief only")
    cells = schedule(seed, development=not pilot)
    # A partial directory after interruption is evidence. Never overwrite or resume it.
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    records = out / "controller"
    records.mkdir(mode=0o700)
    manifest = dict(protocol=SPEC["version"], spec_sha256=digest(SPEC), starter_sha256=digest(STARTER),
                    kind="scripted-development" if rehearse else "empty-workspaces",
                    partition="pilot-draft" if pilot else "development", seed=seed, caps=CAPS,
                    model_calls=0, cells=cells)
    if pilot:
        manifest["contracts_sha256"] = digest(CONTRACTS)
    (records / "plan.json").write_text(encode(manifest) + "\n", encoding="utf-8")
    for cell in cells:
        folder = out / cell["slot"]
        folder.mkdir(mode=0o700)
        git(folder, "init", "-q", "--template=", "--object-format=sha1", "-b", "main")
        commits = {"starter": snapshot(folder, "starter", STARTER)}
        cell["commits"] = commits
        if rehearse:
            def save(phase, files):
                commits[phase] = snapshot(folder, phase, files)

            with (records / (cell["slot"] + ".jsonl")).open("x", encoding="utf-8") as stream:
                def record(event):
                    stream.write(event + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())

                trace = run_team(cell, fixture, save, journal=record)
            cell["trace_sha256"] = digest(trace)
            (records / (cell["slot"] + ".json")).write_text(encode(trace) + "\n", encoding="utf-8")
    if len({c["commits"]["starter"] for c in cells}) != 1:
        raise RuntimeError("Mismatched starter commits")
    (records / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "init", "rehearse"))
    parser.add_argument("--seed", type=int, default=1512)
    parser.add_argument("--pilot", action="store_true", help="Use six draft briefs instead of the development brief")
    parser.add_argument("--out", type=Path, help="Fresh, private folder outside the source tree or under data/")
    args = parser.parse_args()
    if args.action == "plan":
        print(json.dumps(schedule(args.seed, development=not args.pilot), indent=2))
        return
    if not args.out or (args.pilot and args.action == "rehearse"):
        parser.error("Specify --out and use rehearse only with the development brief")
    out = args.out.resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT / "data"):
        parser.error("Inside the project, use an ignored data/ subfolder")
    manifest = prepare(out, args.seed, rehearse=args.action == "rehearse", pilot=args.pilot)
    print(f"{manifest['kind']}: {len(manifest['cells'])} independent Git repos, zero model calls.")
    print("Starter:", manifest["cells"][0]["commits"]["starter"])
    print("Controller:", out / "controller/manifest.json")


if __name__ == "__main__":
    main()
