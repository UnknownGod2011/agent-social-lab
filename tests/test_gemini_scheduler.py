"""Real scheduler boundaries with fake HTTP and physically reopened SQLite state."""
import asyncio
import json
import time
from datetime import datetime, timezone

import httpx
import pytest

from engine.domain import RunConfig
from engine.scheduler import Scheduler, budget_usage, preview
from providers.base import ProviderError
from providers.gemini import GeminiPool
from storage.store import Store


MODEL = "gemini-3.5-flash-lite"


def configuration():
    return RunConfig(provider="gemini", model=MODEL, days=1, work_rounds=1, tick_ms=0,
                     max_tokens=10_000_000, max_cost_usd=10,
                     pricing={"input": .30, "output": 2.50, "cached": .03})


def configure_projects(monkeypatch, entries):
    manifest = []
    for index, (name, project, secret) in enumerate(entries, 1):
        variable = f"GEMINI_API_KEY_{index}"
        monkeypatch.setenv(variable, secret)
        manifest.append({"id": name, "project_id": project, "key_env": variable})
    monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", json.dumps(manifest))


def success(request, action=None):
    if action is None:
        view = json.loads(json.loads(request.content)["contents"][0]["parts"][0]["text"])
        action = ({"type": "chat_smalltalk", "utterance_id": next(iter(view["safe_utterances"]))}
                  if view["phase"] == "break" else {"type": "wait", "reason": "no_available_work"})
    return httpx.Response(200, json={
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(action)}]}}],
        "modelVersion": MODEL, "responseId": "fake-response",
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2, "totalTokenCount": 12},
    })


async def wait_for_status(storage, run_id, wanted, timeout=5):
    async with asyncio.timeout(timeout):
        while storage.get(run_id)["status"] != wanted:
            await asyncio.sleep(.01)


async def pause(scheduler, run_id):
    await scheduler.control(run_id, "pause")
    task = scheduler.tasks.get(run_id)
    if task is not None:
        await asyncio.wait_for(task, 2)
    assert scheduler.store.get(run_id)["status"] == "paused"


def test_pool_wait_has_no_attempt_reservation_and_manual_resume_keeps_cursor(tmp_path):
    async def exercise():
        requests = []

        def handler(request):
            requests.append(request)
            return success(request)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            pool = GeminiPool(["AQ.synthetic-wait-key"], client=client)
            pool.restore_cooldown(time.time() + 60)
            storage = Store(tmp_path / "waiting.sqlite3")
            scheduler = Scheduler(storage, pool)
            run_id = storage.create(configuration())["id"]
            try:
                await scheduler.control(run_id, "start")
                await wait_for_status(storage, run_id, "waiting_provider")
                cursor = storage.get(run_id)["state"]["cursor"]
                for cycle in range(2):
                    events = storage.events(run_id)
                    waits = storage.events(run_id, event_type="provider_wait")
                    assert len(waits) == cycle + 1
                    assert waits[-1]["payload_json"]["logical_id"] == f"{run_id}:{cursor}"
                    assert waits[-1]["payload_json"]["pool_state"]
                    assert datetime.fromisoformat(storage.get(run_id)["retry_at"]) > datetime.now(timezone.utc)
                    assert budget_usage(events) == dict(calls=0, tokens=0, estimated_cost_usd=0, uncertain_attempts=0)
                    assert not storage.events(run_id, event_type="provider_attempt_started")
                    assert not requests
                    await pause(scheduler, run_id)
                    if cycle == 0:
                        await scheduler.control(run_id, "resume")
                        await wait_for_status(storage, run_id, "waiting_provider")
                assert storage.get(run_id)["state"]["cursor"] == cursor
                assert storage.audit(run_id)["valid"]
            finally:
                await scheduler.shutdown()
                storage.close()
    asyncio.run(exercise())


def test_unconfigured_pool_blocks_without_a_phantom_attempt(tmp_path):
    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: pytest.fail("Unexpected request"))) as client:
            pool = GeminiPool([], client=client)
            storage = Store(tmp_path / "unconfigured.sqlite3")
            scheduler = Scheduler(storage, pool)
            run_id = storage.create(configuration())["id"]
            try:
                await scheduler.control(run_id, "start")
                await wait_for_status(storage, run_id, "provider_blocked")
                waits = storage.events(run_id, event_type="provider_wait")
                assert len(waits) == 1 and waits[0]["payload_json"]["classification"] == "no_credentials"
                assert storage.get(run_id)["retry_at"] is None
                assert budget_usage(storage.events(run_id))["calls"] == 0
                assert not storage.events(run_id, event_type="provider_attempt_failed")
            finally:
                await scheduler.shutdown()
                storage.close()
    asyncio.run(exercise())


def test_project_model_cooldown_survives_reopen_and_resumes_using_other_project(tmp_path, monkeypatch):
    entries = [("first", "project-one", "AQ.synthetic-first"),
               ("sibling", "project-one", "AQ.synthetic-sibling"),
               ("other", "project-two", "AQ.synthetic-other")]
    configure_projects(monkeypatch, entries)
    requests = []

    def handler(request):
        secret = request.headers["x-goog-api-key"]
        requests.append(secret)
        assert request.url.path.endswith(f"/{MODEL}:generateContent")
        if secret in {entries[0][2], entries[1][2]}:
            return httpx.Response(429, json={"error": {"details": [
                {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
                    "quotaId": "GenerateRequestsPerMinutePerProjectPerModel",
                    "quotaDimensions": {"model": MODEL}}]},
                {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "60s"},
            ]}})
        return success(request)

    async def exercise():
        path = tmp_path / "projects.sqlite3"
        config = configuration()
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            storage = Store(path)
            scheduler = Scheduler(storage, GeminiPool(client=client, cooldown_seconds=0))
            run_id = storage.create(config)["id"]
            try:
                await scheduler.control(run_id, "start")
                await wait_for_status(storage, run_id, "waiting_provider")
                failed = storage.events(run_id, event_type="provider_attempt_failed")[0]
                assert failed["payload_json"]["pool_state"]
                assert failed["payload_json"]["next_eligible_after_seconds"] == 0
                assert failed["payload_json"]["source_retry_after_seconds"] >= 60
                assert failed["payload_json"]["retry_after_seconds"] < 5
                cursor = storage.get(run_id)["state"]["cursor"]
                await pause(scheduler, run_id)
            finally:
                await scheduler.shutdown()
                storage.close()

            reopened = Store(path)
            pool = GeminiPool(client=client, cooldown_seconds=0)
            resumed = Scheduler(reopened, pool)
            try:
                await resumed.recover()
                assert reopened.get(run_id)["state"]["cursor"] == cursor
                assert pool.acquire(MODEL).secret == entries[2][2]
                # A model-scoped limit does not block another model in the first project.
                assert pool.acquire("a-different-model").secret in {entries[0][2], entries[1][2]}
                await resumed.control(run_id, "resume")
                await wait_for_status(reopened, run_id, "completed")
                completed = reopened.events(run_id, event_type="provider_attempt_completed")
                assert len(completed) == preview(config)["logical_calls"]
                assert len({event["payload_json"]["logical_id"] for event in completed}) == len(completed)
                assert completed[0]["payload_json"]["logical_id"] == failed["payload_json"]["logical_id"]
                assert all(event["payload_json"]["pool_state"] for event in completed)
                assert all(event["provider_model"] == MODEL for event in completed)
                assert requests == [entries[0][2]] + [entries[2][2]] * len(completed)
                assert budget_usage(reopened.events(run_id))["calls"] == len(requests)
                assert reopened.audit(run_id)["valid"]
                assert reopened.replay(run_id)["state"] == reopened.get(run_id)["state"]
                exported = json.dumps(reopened.events(run_id))
                assert all(secret not in exported for _, _, secret in entries)
            finally:
                await resumed.shutdown()
                reopened.close()
    asyncio.run(exercise())


def test_disabled_credential_restores_by_revision_after_physical_reopen(tmp_path, monkeypatch):
    entries = [("first", "shared-project", "AQ.synthetic-invalid"),
               ("second", "shared-project", "AQ.synthetic-healthy")]
    configure_projects(monkeypatch, entries)
    requests = []

    def handler(request):
        requests.append(request.headers["x-goog-api-key"])
        return httpx.Response(400, json={"error": {"details": [{"reason": "API_KEY_INVALID"}]}})

    async def exercise():
        path = tmp_path / "disabled.sqlite3"
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            storage = Store(path)
            scheduler = Scheduler(storage, GeminiPool(client=client))
            run_id = storage.create(configuration())["id"]
            try:
                await scheduler.control(run_id, "start")
                await wait_for_status(storage, run_id, "waiting_provider")
                failure = storage.events(run_id, event_type="provider_attempt_failed")[0]
                assert failure["payload_json"]["classification"] == "authentication_failed"
                await pause(scheduler, run_id)
            finally:
                await scheduler.shutdown()
                storage.close()
            reopened = Store(path)
            pool = GeminiPool(client=client)
            resumed = Scheduler(reopened, pool)
            try:
                await resumed.recover()
                assert pool.health()[0]["status"] == "disabled"
                assert pool.acquire(MODEL).secret == entries[1][2]
                assert requests == [entries[0][2]]
                assert budget_usage(reopened.events(run_id))["calls"] == 1
                assert reopened.audit(run_id)["valid"]
                # A new secret under the same configured name must not inherit the old disablement.
                monkeypatch.setenv("GEMINI_API_KEY_1", "AQ.synthetic-replacement")
                replacement = GeminiPool(client=client)
                replacement.restore_cooldowns(failure["payload_json"]["pool_state"])
                assert replacement.acquire(MODEL).secret == "AQ.synthetic-replacement"
            finally:
                await resumed.shutdown()
                reopened.close()
    asyncio.run(exercise())


def test_legacy_failure_keeps_conservative_global_cooldown_after_reopen(tmp_path, monkeypatch):
    configure_projects(monkeypatch, [("one", "project-one", "AQ.synthetic-legacy-one"),
                                     ("two", "project-two", "AQ.synthetic-legacy-two")])
    path = tmp_path / "legacy.sqlite3"
    storage = Store(path)
    run_id = storage.create(configuration())["id"]
    storage.append(run_id, [{"event_type": "provider_attempt_failed", "payload_json": {
        "attempt_id": "historic", "classification": "rate_limited", "retry_after_seconds": 60}}])
    storage.close()

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: pytest.fail("Unexpected request"))) as client:
            reopened = Store(path)
            pool = GeminiPool(client=client)
            scheduler = Scheduler(reopened, pool)
            try:
                await scheduler.recover()
                for model in (MODEL, "a-different-model"):
                    with pytest.raises(ProviderError, match="cooldown"):
                        pool.check_available(model)
                assert all(item["status"] == "cooldown" for item in pool.health())
                assert reopened.audit(run_id)["valid"]
            finally:
                await scheduler.shutdown()
                reopened.close()
    asyncio.run(exercise())


def test_malformed_legacy_retry_values_do_not_prevent_recovery(tmp_path):
    path = tmp_path / "malformed-legacy.sqlite3"
    storage = Store(path)
    run_ids = []
    for delay in (float("inf"), float("nan"), 1e300, -1, True, {"invalid": "delay"}):
        run_id = storage.create(configuration())["id"]
        run_ids.append(run_id)
        storage.append(run_id, [{"event_type": "provider_attempt_failed", "payload_json": {
            "attempt_id": "historic", "classification": "rate_limited", "retry_after_seconds": delay}}])
    storage.close()

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: pytest.fail("Unexpected request"))) as client:
            reopened = Store(path)
            pool = GeminiPool(["AQ.synthetic-legacy-validation"], client=client)
            scheduler = Scheduler(reopened, pool)
            try:
                await scheduler.recover()
                pool.check_available(MODEL)
                assert all(reopened.get(run_id)["status"] == "ready" for run_id in run_ids)
                assert all(reopened.audit(run_id)["valid"] for run_id in run_ids)
            finally:
                await scheduler.shutdown()
                reopened.close()
    asyncio.run(exercise())


def test_schema_invalid_actions_remain_recorded_rejections_without_extra_generation(tmp_path):
    requests = []

    def handler(request):
        requests.append(request)
        return success(request, {"type": "claim_task"})

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            storage = Store(tmp_path / "schema.sqlite3")
            scheduler = Scheduler(storage, GeminiPool(["AQ.synthetic-schema"], client=client))
            config = configuration()
            run_id = storage.create(config)["id"]
            try:
                await scheduler.control(run_id, "start")
                await wait_for_status(storage, run_id, "completed")
                assert len(requests) == preview(config)["logical_calls"]
                assert len(storage.events(run_id, event_type="action_rejected")) == len(requests)
                assert len(storage.events(run_id, event_type="provider_attempt_completed")) == len(requests)
                assert not storage.events(run_id, event_type="provider_attempt_failed")
                assert storage.audit(run_id)["valid"]
            finally:
                await scheduler.shutdown()
                storage.close()
    asyncio.run(exercise())
