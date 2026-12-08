"""Validate the authoritative worker state without credentials or network access."""

from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

START = "<!-- btt-state:start -->"
END = "<!-- btt-state:end -->"
STATUSES = {"todo", "in_progress", "blocked", "review", "done"}


def parse_state(text: str) -> dict:
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("GOAL needs exactly one worker-state block")
    block = text.split(START, 1)[1].split(END, 1)[0].strip()
    match = re.fullmatch(r"```json\s*\n(.*?)\n```", block, re.DOTALL)
    if not match:
        raise ValueError("Worker state must be a fenced JSON object")
    state = json.loads(match.group(1))
    if not isinstance(state, dict):
        raise ValueError("Worker state must be an object")
    return state


def validate_state(state: dict, root: Path) -> list[str]:
    errors = []
    if state.get("schema_version") != 1:
        errors.append("Unsupported state schema")
    if state.get("repository") != "UnknownGod2011/agent-social-lab":
        errors.append("Wrong repository")
    if state.get("protocol_status") not in {"proposed", "pilot", "frozen"}:
        errors.append("Unknown protocol status")
    if not re.fullmatch(r"[0-9a-f]{40}", str(state.get("baseline_sha", ""))):
        errors.append("baseline_sha must be an exact Git commit")
    if not isinstance(state.get("automation_enabled"), bool):
        errors.append("automation_enabled must be a boolean")
    if not isinstance(state.get("automated_live_calls_enabled"), bool):
        errors.append("automated_live_calls_enabled must be a boolean")
    budget = state.get("automated_live_budget_usd")
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or not math.isfinite(budget) or budget < 0:
        errors.append("Invalid live-call budget")
    elif state.get("automated_live_calls_enabled") and budget <= 0:
        errors.append("Enabled live calls require a positive recorded cap")
    if state.get("automated_live_calls_enabled") and state.get("credentials_status") != "durable_verified":
        errors.append("Live automation requires verified durable secret injection")
    if not isinstance(state.get("next_action"), str) or not state["next_action"].strip():
        errors.append("Missing exact next action")
    branch = state.get("active_branch")
    if not isinstance(branch, str) or not re.fullmatch(r"[A-Za-z0-9._/-]+", branch):
        errors.append("Invalid active branch")
    pr = state.get("active_pr")
    if pr is not None and (type(pr) is not int or pr <= 0):
        errors.append("active_pr must be a positive issue number or null")

    tasks = state.get("tasks")
    if not isinstance(tasks, dict) or not tasks:
        return errors + ["Missing task dictionary"]
    priority = state.get("priority_order")
    if (not isinstance(priority, list) or any(not isinstance(x, str) for x in priority)
            or len(priority) != len(tasks) or set(priority) != set(tasks)):
        errors.append("priority_order must list every task exactly once")
    for task_id, task in tasks.items():
        if not re.fullmatch(r"BTT-\d{3}", task_id) or not isinstance(task, dict):
            errors.append("Invalid task entry")
            continue
        if task.get("status") not in STATUSES:
            errors.append(f"{task_id}: unknown status")
        if not isinstance(task.get("acceptance"), str) or not task["acceptance"].strip():
            errors.append(f"{task_id}: missing acceptance criteria")
        dependencies = task.get("depends_on")
        if not isinstance(dependencies, list) or any(not isinstance(x, str) or x not in tasks for x in dependencies):
            errors.append(f"{task_id}: unknown dependency")
            dependencies = []
        if task_id in dependencies:
            errors.append(f"{task_id}: cannot depend on itself")
        evidence = task.get("evidence", [])
        if not isinstance(evidence, list) or any(not isinstance(x, str) for x in evidence):
            errors.append(f"{task_id}: invalid evidence list")
            evidence = []
        if task.get("status") == "done":
            if not evidence:
                errors.append(f"{task_id}: done requires evidence")
            if any(not isinstance(tasks.get(dep), dict) or tasks[dep].get("status") != "done" for dep in dependencies):
                errors.append(f"{task_id}: done with incomplete prerequisites")
        for item in evidence:
            # Evidence is versioned alongside the state, never an opaque local path.
            resolved = (root / item).resolve()
            if Path(item).is_absolute() or not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
                errors.append(f"{task_id}: evidence path absent or outside repository")
        if task.get("status") == "blocked" and not task.get("blocker"):
            errors.append(f"{task_id}: blocked needs a concrete blocker")

    def visit(node, path, checked):
        if node in path:
            errors.append("Cyclic task dependencies")
            return
        if node in checked or not isinstance(tasks.get(node), dict):
            return
        checked.add(node)
        deps = tasks[node].get("depends_on", [])
        if isinstance(deps, list):
            for dep in deps:
                if isinstance(dep, str) and dep in tasks:
                    visit(dep, path | {node}, checked)

    checked = set()
    for task in tasks:
        visit(task, set(), checked)
    next_task = state.get("next_task")
    if not isinstance(next_task, str) or next_task not in tasks:
        errors.append("next_task does not exist")
    elif isinstance(tasks[next_task], dict) and tasks[next_task].get("status") == "done":
        errors.append("next_task already done; choose unfinished work")

    lease = state.get("lease")
    if lease is not None:
        if not isinstance(lease, dict) or not lease.get("run_id"):
            errors.append("Invalid worker lease")
        else:
            try:
                start = datetime.fromisoformat(lease["acquired_at"].replace("Z", "+00:00"))
                end = datetime.fromisoformat(lease["expires_at"].replace("Z", "+00:00"))
                if start.tzinfo is None or end.tzinfo is None or not 0 < (end - start).total_seconds() <= 3600:
                    errors.append("Lease must have timezone-aware timestamps and last at most 60 minutes")
            except (KeyError, TypeError, ValueError, AttributeError):
                errors.append("Invalid lease timestamps")
    return list(dict.fromkeys(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--next", action="store_true", help="Print the safe, recorded next action")
    args = parser.parse_args()
    try:
        state = parse_state((args.root / "GOAL.md").read_text(encoding="utf-8"))
        errors = validate_state(state, args.root)
    except (OSError, ValueError) as exc:
        print(f"GOAL validation failed: {type(exc).__name__}")
        return 1
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"GOAL state valid: {len(state['tasks'])} tasks; next={state['next_task']}")
    if args.next:
        print(state["next_action"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
