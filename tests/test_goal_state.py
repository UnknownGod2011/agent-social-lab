"""Catch worker checkpoints that could falsely finish or lose the research task."""
import copy
import json
from pathlib import Path

import pytest

from scripts.validate_goal import END, START, parse_state, validate_state


@pytest.fixture
def state():
    root = Path(__file__).resolve().parents[1]
    return parse_state((root / "GOAL.md").read_text()), root


def test_repository_checkpoint_is_valid(state):
    checkpoint, root = state
    assert validate_state(checkpoint, root) == []


def test_done_without_evidence_or_prerequisites_is_rejected(state):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint["tasks"]["BTT-000"]["status"] = "todo"
    checkpoint["tasks"]["BTT-003"].update(status="done", evidence=[])
    errors = validate_state(checkpoint, root)
    assert any("done requires evidence" in x for x in errors)
    assert any("incomplete prerequisites" in x for x in errors)


def test_dependency_cycle_cannot_stall_worker_forever(state):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint["tasks"]["BTT-001"]["depends_on"] = ["BTT-003"]
    assert "Cyclic task dependencies" in validate_state(checkpoint, root)


@pytest.mark.parametrize("mutation", ["unknown", "duplicate", "missing", "invalid_type"])
def test_invalid_priority_order_cannot_stall_or_omit_work(state, mutation):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    order = checkpoint["priority_order"]
    if mutation == "unknown":
        order[0] = "BTT-999"
    elif mutation == "duplicate":
        order[0] = order[1]
    elif mutation == "missing":
        order.pop()
    else:
        order[0] = {}
    assert "priority_order must list every task exactly once" in validate_state(checkpoint, root)


@pytest.mark.parametrize("budget", [-1, float("inf"), True, "300"])
def test_invalid_budget_is_rejected(state, budget):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint["automated_live_budget_usd"] = budget
    assert "Invalid live-call budget" in validate_state(checkpoint, root)


def test_live_calls_cannot_start_without_durable_secrets(state):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint.update(automated_live_calls_enabled=True, automated_live_budget_usd=1, credentials_status="session_only")
    assert "Live automation requires verified durable secret injection" in validate_state(checkpoint, root)


def test_completed_next_task_and_external_evidence_are_rejected(state):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint["next_task"] = "BTT-001"
    checkpoint["tasks"]["BTT-001"]["evidence"] = ["../../outside.md"]
    errors = validate_state(checkpoint, root)
    assert any("next_task already done" in x for x in errors)
    assert any("outside repository" in x for x in errors)


def test_duplicate_or_unfenced_state_is_rejected():
    with pytest.raises(ValueError):
        parse_state(START + "{}" + END)
    good = START + "\n```json\n{}\n```\n" + END
    with pytest.raises(ValueError):
        parse_state(good + good)


def test_overlong_lease_is_rejected(state):
    checkpoint, root = state
    checkpoint = copy.deepcopy(checkpoint)
    checkpoint["lease"] = {"run_id":"example", "acquired_at":"2026-12-08T12:00:00Z", "expires_at":"2026-12-08T14:00:00Z"}
    assert any("at most 60 minutes" in x for x in validate_state(checkpoint, root))
