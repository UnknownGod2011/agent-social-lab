"""Check a trusted local website_lab development run without executing any application code."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha1
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.webstudy import CAPS, SPEC, STARTER, digest, run_team, schedule
from scripts.website_lab import git


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(folder: Path) -> dict:
    store = folder / "controller"
    manifest = json.loads((store / "manifest.json").read_text(encoding="utf-8"))
    plan = json.loads((store / "plan.json").read_text(encoding="utf-8"))
    require(manifest["partition"] in {"development", "pilot-draft"}, "Unknown partition")
    development = manifest["partition"] == "development"
    rehearsal = manifest["kind"] == "scripted-development"
    require(manifest["kind"] == "empty-workspaces" or (development and rehearsal),
            "Only empty or scripted development runs are supported")
    require(manifest["model_calls"] == 0 and manifest["spec_sha256"] == digest(SPEC) and
            manifest["starter_sha256"] == digest(STARTER) and manifest["protocol"] == SPEC["version"]
            and manifest["caps"] == CAPS, "Protocol drift")
    cells = schedule(manifest["seed"], development=development)
    require(plan == {**manifest, "cells": cells}, "Plan changed")
    require(len(manifest["cells"]) == len(cells), "Incomplete block")
    starts, stores = set(), set()
    counts = Counter()
    for original, row in zip(cells, manifest["cells"], strict=True):
        label = original["slot"]
        require(all(row[k] == v for k, v in original.items()), f"{label} mismatched assignment")
        repo = folder / label
        db = repo / ".git/objects"
        # A .git file or a commondir pointer can redirect Git even when the
        # lexical objects paths are distinct. Only standalone stores qualify.
        require(repo.resolve() == folder.resolve() / label and (repo / ".git").is_dir()
                and db.is_dir() and db.resolve() == repo.resolve() / ".git/objects"
                and not (repo / ".git/commondir").exists()
                and not (db / "info/alternates").exists(), "Linked repository")
        actual = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        require(actual.resolve() == db.parent.resolve(), "Shared Git directory")
        stores.add((db.stat().st_dev, db.stat().st_ino))
        require(not git(repo, "remote") and not git(repo, "status", "--porcelain"), f"{label} dirty or remote")
        commits = row["commits"]
        phases = ["starter", "build", "change"] if rehearsal else ["starter"]
        require(set(commits) == set(phases) and git(repo, "rev-list", "--reverse", "HEAD").split() ==
                [commits[k] for k in phases], f"{label} unexpected history")
        starts.add(commits["starter"])
        snapshots = {"starter": STARTER}
        if rehearsal:
            trace = json.loads((store / f"{label}.json").read_text(encoding="utf-8"))
            require(digest(trace) == row["trace_sha256"], f"{label} changed trace")
            lines = (store / f"{label}.jsonl").read_text(encoding="utf-8").splitlines()
            require([json.loads(line) for line in lines] == trace["events"], f"{label} partial journal")
            replies = iter(e["raw"] for e in trace["events"])
            replay = run_team(original, lambda *_: next(replies), snapshots.__setitem__)
            require(trace == replay, f"{label} altered events")
            counts.update(e["phase"] for e in replay["events"])
        for phase, files in snapshots.items():
            commit = commits[phase]
            # Read the committed Git objects rather than relying on a clean working copy.
            require(set(git(repo, "ls-tree", "-r", "--name-only", commit).splitlines()) == set(files),
                    f"{label} wrong file set")
            expected = {f: git(repo, "rev-parse", f"{commit}:{f}") for f in files}
            for name, content in files.items():
                data = content.encode("utf-8")
                blob = sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
                require(blob == expected[name], f"{label} {phase} mismatched file {name}")
    require(len(stores) == len(cells) and len(starts) == 1, "Invalid isolation or starter")
    return dict(kind=manifest["kind"], partition=manifest["partition"], repositories=len(stores),
                starter=starts.pop(), spec_sha256=manifest["spec_sha256"], seed=manifest["seed"],
                manifest_sha256=digest(manifest), scripted_turns=counts, model_calls=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(audit(parser.parse_args().folder), indent=2))
