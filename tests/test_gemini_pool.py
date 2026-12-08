"""Project-aware Gemini routing tests. Every HTTP request uses MockTransport."""

import asyncio
import json
from datetime import datetime, timezone
from email.utils import format_datetime

import httpx
import pytest

import providers.gemini as gemini
from providers.base import ProviderError
from providers.gemini import GeminiPool, GeminiProvider, retry_delay

MODEL = "gemini-3.5-flash-lite"
OTHER_MODEL = "gemini-2.5-flash"
CONTEXT = {"model": MODEL, "action_schema": {"type": "object"}}
NOW = datetime(2026, 12, 8, 20, tzinfo=timezone.utc).timestamp()


def run(coroutine):
    return asyncio.run(coroutine)


def configured(monkeypatch, projects=("private-project-alpha", "private-project-beta"), secrets=None):
    secrets = secrets or [f"AQ.mock-secret-{index}" for index in range(len(projects))]
    entries = [{"id": f"credential-{index}", "project_id": project, "key_env": f"GEMINI_API_KEY_{index + 1}"}
               for index, project in enumerate(projects)]
    monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", json.dumps(entries))
    for entry, secret in zip(entries, secrets):
        monkeypatch.setenv(entry["key_env"], secret)
    return secrets, entries


def response_ok(**extra):
    return httpx.Response(200, json={
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": '{"kind":"wait"}'}]}}],
        "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 3, "totalTokenCount": 15},
        **extra,
    })


def quota_response(*violations, delay="30s", header=None):
    details = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": list(violations)}]
    if delay is not None:
        details.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay})
    return httpx.Response(429, headers={"Retry-After": header} if header else {}, json={
        "error": {"status": "RESOURCE_EXHAUSTED", "details": details},
    })


def violation(model=None, daily=False, value=None):
    row = {"quotaId": "GenerateRequestsPerDayPerProjectPerModel" if daily else "GenerateRequestsPerMinutePerProject"}
    if model:
        row["quotaDimensions"] = {"model": model, "location": "global"}
    if value is not None:
        row["quotaValue"] = value
    return row


def client_for(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler), trust_env=False)


def test_same_project_cools_together_and_other_project_routes_next_attempt(monkeypatch):
    secrets, _ = configured(monkeypatch, ("private-alpha", "private-alpha", "private-beta"))
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    seen = []

    def handler(request):
        seen.append(request.headers["x-goog-api-key"])
        return quota_response(violation(), delay="90s") if len(seen) == 1 else response_ok()

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            provider = GeminiProvider(pool, MODEL)
            with pytest.raises(ProviderError) as error:
                await provider.generate(CONTEXT)
            assert seen == [secrets[0]]
            assert error.value.classification == "rate_limited"
            assert error.value.retry_after == error.value.next_eligible_after == 0
            assert error.value.source_retry_after == 90
            assert error.value.cooldown_scope == "project"
            assert [row["status"] for row in pool.health(MODEL)] == ["cooldown", "cooldown", "ready"]
            assert error.value.pool_state["projects"][0]["until"] == NOW + 90
            assert (await provider.generate(CONTEXT))["action"] == {"kind": "wait"}
            assert seen == [secrets[0], secrets[2]]

    run(scenario())


def test_unknown_legacy_keys_share_cooldown_and_gate_does_not_dispatch(monkeypatch):
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    calls = []

    def handler(request):
        calls.append(request)
        return quota_response(violation(), delay="20s")

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(["AQ.legacy-a", "AQ.legacy-b"], client=client, cooldown_seconds=0)
            provider = GeminiProvider(pool, MODEL)
            with pytest.raises(ProviderError):
                await provider.generate(CONTEXT)
            cursor = pool._cursor
            for _ in range(3):
                with pytest.raises(ProviderError) as error:
                    pool.check_available(MODEL)
                assert error.value.retry_after == 20
            with pytest.raises(ProviderError) as error:
                await provider.generate(CONTEXT)
            assert error.value.classification == "pool_cooldown"
            assert pool._cursor == cursor
            assert len(calls) == 1
            assert sum(row["requests"] for row in pool.health()) == 1
            assert {row["project_id"] for row in pool.health()} == {"project-unknown"}

    run(scenario())


def test_exhausted_known_projects_wait_for_earliest_eligible_scope(monkeypatch):
    configured(monkeypatch)
    clock = [NOW]
    monkeypatch.setattr(gemini.time, "time", lambda: clock[0])
    seen = []

    def handler(request):
        seen.append(request.headers["x-goog-api-key"])
        return quota_response(violation(), delay="20s" if len(seen) == 1 else "60s")

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            provider = GeminiProvider(pool, MODEL)
            for expected in (0, 20):
                with pytest.raises(ProviderError) as error:
                    await provider.generate(CONTEXT)
                assert error.value.next_eligible_after == expected
            with pytest.raises(ProviderError) as waiting:
                pool.check_available(MODEL)
            assert waiting.value.next_eligible_after == 20
            clock[0] += 21
            pool.check_available(MODEL)
            assert pool.acquire(MODEL).secret == seen[0]
            assert len(seen) == 2

    run(scenario())


@pytest.mark.parametrize("include_unknown", [False, True])
def test_quota_dimensions_limit_model_only_when_all_violations_are_scoped(monkeypatch, include_unknown):
    configured(monkeypatch, ("private-alpha", "private-alpha"))
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    violations = [violation(MODEL)]
    if include_unknown:
        violations.append(violation())

    async def scenario():
        async with client_for(lambda request: quota_response(*violations)) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert not pool.has_available(MODEL)
            assert pool.has_available(OTHER_MODEL) is (not include_unknown)
            assert error.value.cooldown_scope == ("project" if include_unknown else "project_model")
            assert all(row["status"] == "cooldown" for row in pool.health(MODEL))
            if not include_unknown:
                assert pool.health()[0]["model_cooldowns"][0]["model"] == MODEL
                assert pool.health(OTHER_MODEL)[0]["status"] == "ready"

    run(scenario())


def test_quota_for_canonical_or_other_model_conservatively_cools_requested_alias_project(monkeypatch):
    configured(monkeypatch, ("private-alpha", "private-alpha"))
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    calls = []

    def handler(request):
        calls.append(request)
        return quota_response(violation(MODEL + "-001"), delay="45s")

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            provider = GeminiProvider(pool, MODEL)
            with pytest.raises(ProviderError) as error:
                await provider.generate(CONTEXT)
            assert error.value.cooldown_scope == "project"
            assert error.value.next_eligible_after == 45
            assert not pool.has_available(MODEL)
            with pytest.raises(ProviderError) as waiting:
                await provider.generate(CONTEXT)
            assert waiting.value.classification == "pool_cooldown"
            assert all(row["status"] == "cooldown" for row in pool.health(MODEL))
            assert len(calls) == 1

    run(scenario())


@pytest.mark.parametrize("timestamp,expected", [
    ("2026-12-08T20:00:00+00:00", 12 * 3600),
    ("2026-03-08T08:30:00+00:00", 22.5 * 3600),
    ("2026-11-01T07:30:00+00:00", 24.5 * 3600),
])
def test_daily_quota_waits_until_pacific_midnight_across_dst(monkeypatch, timestamp, expected):
    now = datetime.fromisoformat(timestamp).timestamp()
    monkeypatch.setattr(gemini.time, "time", lambda: now)

    async def scenario():
        response = quota_response(violation(MODEL), violation(MODEL, daily=True), delay="2s", header="1")
        async with client_for(lambda request: response) as client:
            pool = GeminiPool(["AQ.daily-a", "AQ.daily-b"], client=client, cooldown_seconds=0)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == "daily_quota_exhausted"
            assert error.value.retry_after == expected
            assert error.value.source_retry_after == expected
            assert pool.snapshot_cooldowns()["models"][0]["until"] == now + expected

    run(scenario())


def test_retry_after_http_date_and_retry_info_duration_minima():
    response = quota_response(violation(), delay={"seconds": "40", "nanos": 500_000_000},
                              header=format_datetime(datetime.fromtimestamp(NOW + 30, timezone.utc), usegmt=True))
    assert retry_delay(response, 2, now=NOW) == 40.5
    response = quota_response(violation(), delay="2.5s", header="8")
    assert retry_delay(response, 1, now=NOW) == 8


@pytest.mark.parametrize("value", ["NaN", "nan", "inf", "-inf", "Infinity", "-2", "1e300"])
def test_nonfinite_negative_and_unrepresentable_retry_hints_are_ignored(value):
    response = quota_response(violation(), delay=value + "s", header=value)
    assert retry_delay(response, 3, now=NOW) == 3


def test_zero_quota_blocks_scope_instead_of_repeating_daily_retries(monkeypatch):
    configured(monkeypatch, ("private-alpha", "private-alpha"))

    async def scenario():
        async with client_for(lambda request: quota_response(violation(MODEL, daily=True, value="0"), delay="1s")) as client:
            pool = GeminiPool(client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == "quota_unavailable"
            assert not error.value.retryable
            assert error.value.next_eligible_after is None
            assert all(row["status"] == "blocked" for row in pool.health(MODEL))
            assert pool.has_available(OTHER_MODEL)
            assert not pool.snapshot_cooldowns()["models"]

    run(scenario())


@pytest.mark.parametrize("status,reason,classification,scope", [
    (401, None, "authentication_failed", "credential"),
    (400, "API_KEY_INVALID", "authentication_failed", "credential"),
    (403, "API_KEY_SERVICE_BLOCKED", "permission_denied", "credential"),
    (403, "SERVICE_DISABLED", "project_disabled", "project"),
    (403, "BILLING_DISABLED", "billing_unavailable", "project"),
    (402, None, "billing_unavailable", "project"),
])
def test_auth_permission_project_and_billing_failures_have_distinct_routing(monkeypatch, status, reason, classification, scope):
    secrets, _ = configured(monkeypatch, ("private-alpha", "private-alpha", "private-beta"))
    seen = []

    def handler(request):
        seen.append(request.headers["x-goog-api-key"])
        if len(seen) > 1:
            return response_ok()
        return httpx.Response(status, json={"error": {
            "message": "private-alpha " + secrets[0],
            "details": [{"reason": reason}] if reason else [],
        }})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client)
            provider = GeminiProvider(pool, MODEL)
            with pytest.raises(ProviderError) as error:
                await provider.generate(CONTEXT)
            assert error.value.classification == classification
            assert error.value.cooldown_scope == scope
            assert error.value.retryable and error.value.next_eligible_after == 0
            assert len(seen) == 1
            await provider.generate(CONTEXT)
            assert seen[1] == secrets[1 if scope == "credential" else 2]
            safe = json.dumps(vars(error.value)) + str(error.value) + repr(pool._keys)
            assert "private-alpha" not in safe
            assert not any(secret in safe for secret in secrets)

    run(scenario())


@pytest.mark.parametrize("status", [408, 500, 502, 503, 504, 529])
def test_outages_back_off_entire_service_and_do_not_rotate_immediately(monkeypatch, status):
    configured(monkeypatch)
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers={"Retry-After": "11"}, json={"error": {"message": "private upstream"}})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.retryable and error.value.uncertain
            assert error.value.cooldown_scope == "service"
            assert error.value.next_eligible_after == 11
            assert all(row["status"] == "cooldown" for row in pool.health(MODEL))
            with pytest.raises(ProviderError):
                pool.check_available(MODEL)
            assert len(calls) == 1

    run(scenario())


def test_network_error_is_secret_free_and_enforces_service_cooldown(monkeypatch):
    configured(monkeypatch)
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)

    def handler(request):
        raise httpx.ReadTimeout("AQ.mock-secret-0 private-project-alpha", request=request)

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == "network_error"
            assert error.value.uncertain and error.value.next_eligible_after == 1
            assert all(row["status"] == "cooldown" for row in pool.health())
            assert "mock-secret" not in str(error.value) + json.dumps(vars(error.value))

    run(scenario())


def test_named_config_deduplicates_opaque_keys_and_emits_stable_safe_aliases(monkeypatch):
    secrets, entries = configured(monkeypatch, ("private-alpha", "private-alpha"), ["AQ.opaque/+=one", "AQ.opaque/+=one"])
    monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", json.dumps(entries + [entries[0]]))
    monkeypatch.setenv("GEMINI_API_KEYS", "legacy-must-not-be-loaded")

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            pool = GeminiPool(client=client)
            second = GeminiPool(client=client)
            assert len(pool.health()) == 1
            assert pool.acquire().secret == secrets[0]
            assert pool.health() == second.health()
            assert pool.health()[0]["project_known"]
            safe = json.dumps(pool.health()) + json.dumps(pool.snapshot_cooldowns())
            assert secrets[0] not in safe
            assert "private-alpha" not in safe
            assert "credential-0" not in safe
            assert "legacy-must-not-be-loaded" not in safe

    run(scenario())


@pytest.mark.parametrize("kind", [
    "invalid_json", "not_list", "literal_key", "missing_reference", "arbitrary_env",
    "duplicate_label", "conflicting_project", "invalid_project", "unsafe_header",
])
def test_config_validation_fails_closed_without_echoing_values(monkeypatch, kind):
    secrets, entries = configured(monkeypatch)
    if kind == "invalid_json":
        manifest = "AQ.do-not-echo-not-json"
    elif kind == "not_list":
        manifest = json.dumps(entries[0])
    else:
        if kind == "literal_key":
            entries[0]["api_key"] = "AQ.do-not-echo-literal"
        elif kind == "missing_reference":
            entries[0]["key_env"] = "GEMINI_API_KEY_99"
            monkeypatch.delenv("GEMINI_API_KEY_99", raising=False)
        elif kind == "arbitrary_env":
            entries[0]["key_env"] = "PRIVATE_OTHER_SERVICE_SECRET"
        elif kind == "duplicate_label":
            entries[1]["id"] = entries[0]["id"]
        elif kind == "conflicting_project":
            monkeypatch.setenv(entries[1]["key_env"], secrets[0])
        elif kind == "invalid_project":
            entries[0]["project_id"] = ["private-alpha"]
        elif kind == "unsafe_header":
            monkeypatch.setenv(entries[0]["key_env"], "AQ.secret\ninjected")
        manifest = json.dumps(entries)
    monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", manifest)

    async def scenario():
        async with client_for(lambda request: pytest.fail("Configuration must not dispatch")) as client:
            with pytest.raises(ProviderError) as error:
                GeminiPool(client=client)
            assert error.value.classification == "invalid_credentials_config"
            assert "AQ." not in str(error.value)
            assert "private-project" not in str(error.value)
            assert "PRIVATE_OTHER_SERVICE_SECRET" not in str(error.value)

    run(scenario())


def test_legacy_environment_keys_still_work_and_explicit_empty_pool_ignores_manifest(monkeypatch):
    monkeypatch.delenv("GEMINI_CREDENTIALS_JSON", raising=False)
    monkeypatch.setenv("GEMINI_API_KEYS", "AQ.legacy-one, AQ.legacy-two;AQ.legacy-one")

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            pool = GeminiPool(client=client)
            assert len(pool.health()) == 2
            assert not any(row["project_known"] for row in pool.health())
            monkeypatch.setenv("GEMINI_CREDENTIALS_JSON", "not-json")
            empty = GeminiPool([], client=client)
            with pytest.raises(ProviderError) as error:
                empty.check_available(MODEL)
            assert error.value.classification == "no_credentials"

    run(scenario())


def test_scoped_cooldown_and_disabled_key_survive_restart_but_replacement_key_is_eligible(monkeypatch):
    secrets, entries = configured(monkeypatch, ("private-alpha", "private-beta", "private-gamma"))
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            first, second = pool.acquire(MODEL), pool.acquire(MODEL)
            pool._http_error(quota_response(violation(MODEL), delay="120s"), first, MODEL)
            pool._http_error(httpx.Response(401), second, MODEL)
            snapshot = json.loads(json.dumps(pool.snapshot_cooldowns()))
            restored = GeminiPool(client=client)
            restored.restore_cooldowns(snapshot)
            assert [row["status"] for row in restored.health(MODEL)] == ["cooldown", "disabled", "ready"]
            assert restored.has_available(OTHER_MODEL)
            monkeypatch.setenv(entries[1]["key_env"], "AQ.replacement-secret")
            replaced = GeminiPool(client=client)
            replaced.restore_cooldowns(snapshot)
            assert [row["status"] for row in replaced.health(MODEL)] == ["cooldown", "ready", "ready"]
            assert replaced.health()[1]["key_id"] == pool.health()[1]["key_id"]
            assert replaced.snapshot_cooldowns()["credentials"][1]["revision"] != snapshot["credentials"][1]["revision"]
            safe = json.dumps(snapshot)
            assert not any(secret in safe for secret in secrets)
            assert "private-alpha" not in safe

    run(scenario())


def test_restore_ignores_nonfinite_unknown_and_invalid_scope_data(monkeypatch):
    configured(monkeypatch)
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            pool = GeminiPool(client=client)
            project = pool.health()[0]["project_id"]
            pool.restore_cooldowns({
                "version": 1,
                "service": {"until": float("inf"), "classification": "provider_unavailable"},
                "projects": [{"project_id": project, "until": float("nan"), "classification": "rate_limited"},
                             {"project_id": "unknown-project", "until": NOW + 10, "classification": "rate_limited"}],
                "models": [{"project_id": project, "model": MODEL, "until": NOW + 15, "classification": "rate_limited"}],
                "blocked_projects": [{"project_id": project, "classification": "AQ.raw-secret"}],
                "credentials": [{"key_id": pool.health()[0]["key_id"], "revision": "mismatched", "disabled": True,
                                 "last_error": "authentication_failed"}],
            })
            assert [row["status"] for row in pool.health(MODEL)] == ["cooldown", "ready"]
            assert pool.has_available(OTHER_MODEL)
            pool.restore_cooldowns({"version": 1, "service": {"classification": []},
                                    "projects": [{"project_id": [], "classification": "rate_limited", "until": NOW + 90}]})
            assert pool.has_available(OTHER_MODEL)
            pool.restore_cooldown(float("nan"))
            pool.restore_cooldown(float("inf"))
            assert pool.has_available(OTHER_MODEL)
            pool.restore_cooldown(NOW + 30)
            assert not pool.has_available(OTHER_MODEL)
            assert all(row["status"] == "cooldown" for row in pool.health(OTHER_MODEL))

    run(scenario())


def test_preflight_paginates_gets_only_and_reports_visibility_not_generation(monkeypatch):
    configured(monkeypatch, ("private-alpha",))
    seen = []

    def handler(request):
        assert request.method == "GET"
        seen.append(request)
        if len(seen) == 1:
            return httpx.Response(200, json={"models": [
                {"name": "models/embedding-test", "supportedGenerationMethods": ["embedContent"]},
            ], "nextPageToken": "opaque-next-page"})
        assert request.url.params["pageToken"] == "opaque-next-page"
        return httpx.Response(200, json={"models": [
            {"name": "models/" + MODEL, "supportedGenerationMethods": ["generateContent"]},
        ]})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client)
            result = await pool.preflight(MODEL)
            assert result["available"] and result["models"] == [MODEL]
            assert result["verification"] == "model_visibility_only"
            assert not result["generation_verified"] and not result["quota_verified"]
            assert pool.health()[0]["requests"] == 2
            assert len(seen) == 2

    run(scenario())


def test_preflight_skips_rate_limited_project_and_checks_other_project(monkeypatch):
    secrets, _ = configured(monkeypatch, ("private-alpha", "private-alpha", "private-beta"))
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    seen = []

    def handler(request):
        seen.append(request.headers["x-goog-api-key"])
        if len(seen) == 1:
            return quota_response(violation(), delay="60s")
        return httpx.Response(200, json={"models": [
            {"name": "models/" + MODEL, "supportedGenerationMethods": ["generateContent"]},
        ]})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client, cooldown_seconds=0)
            result = await pool.preflight(MODEL)
            assert result["available"]
            assert seen == [secrets[0], secrets[2]]
            assert [row["classification"] for row in result["errors"]] == ["rate_limited", "pool_cooldown"]
            pool.restore_cooldown(NOW + 10)
            later = await pool.preflight(MODEL)
            assert not later["available"]
            assert len(seen) == 2

    run(scenario())


def test_preflight_repeated_page_token_is_bounded_and_does_not_publish_partial_catalog():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"models": [
            {"name": "models/" + MODEL, "supportedGenerationMethods": ["generateContent"]},
        ], "nextPageToken": "repeated"})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(["AQ.test-preflight"], client=client)
            result = await pool.preflight(MODEL)
            assert not result["available"] and result["models"] == []
            assert result["errors"][0]["classification"] == "invalid_provider_response"
            assert len(calls) == 2

    run(scenario())


@pytest.mark.parametrize("payload", [
    {"usageMetadata": []},
    {"candidates": "invalid"},
    {"candidates": [None]},
    {"candidates": [{"finishReason": [], "content": {}}]},
    {"candidates": [{"content": "invalid"}]},
    {"candidates": [{"content": {"parts": [{"text": {"raw": "AQ.private"}}]}}]},
])
def test_malformed_nested_success_is_safe_uncertain_failure(payload):
    calls = []

    def handler(request):
        calls.append(request)
        data = json.loads(response_ok().content)
        data.update(payload)
        return httpx.Response(200, json=data)

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(["AQ.private"], client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == "invalid_provider_response"
            assert error.value.retryable and error.value.uncertain
            assert "AQ.private" not in str(error.value) + json.dumps(vars(error.value))
            assert len(calls) == 1

    run(scenario())


def test_model_lock_and_terminal_requests_never_rewrite_model_or_retry(monkeypatch):
    configured(monkeypatch)
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(404, json={"error": {"message": "model unavailable"}})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(client=client)
            provider = GeminiProvider(pool, MODEL)
            with pytest.raises(ProviderError) as changed:
                await provider.generate({**CONTEXT, "model": OTHER_MODEL})
            assert changed.value.classification == "model_config_changed"
            assert not seen
            with pytest.raises(ProviderError) as missing:
                await provider.generate(CONTEXT)
            assert missing.value.classification == "model_unavailable"
            assert not missing.value.retryable
            assert len(seen) == 1
            assert seen[0].url.path.endswith(MODEL + ":generateContent")
            assert pool.has_available(OTHER_MODEL)

    run(scenario())


def test_reflected_secret_in_model_metadata_is_never_exposed():
    secret = "AQ.reflected-key"

    async def scenario():
        async with client_for(lambda request: response_ok(modelVersion=secret)) as client:
            pool = GeminiPool([secret], client=client)
            result = await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert result["model"] == MODEL
            assert secret not in json.dumps(result)
        async with client_for(lambda request: httpx.Response(200, json={"models": [
            {"name": "models/" + secret, "supportedGenerationMethods": ["generateContent"]},
        ]})) as client:
            pool = GeminiPool([secret], client=client)
            result = await pool.preflight(MODEL)
            assert not result["available"]
            assert secret not in json.dumps(result)

    run(scenario())


@pytest.mark.parametrize("status,message,classification", [
    (403, "Your API key was reported as leaked. Please use another API key.", "authentication_failed"),
    (400, "User location is not supported for the API use without a billing account linked.", "billing_unavailable"),
    (403, "Generative Language API has not been used in project 123 before or it is disabled.", "project_disabled"),
])
def test_common_unstructured_configuration_errors_remain_safe(status, message, classification):
    async def scenario():
        async with client_for(lambda request: httpx.Response(status, json={"error": {"message": message}})) as client:
            pool = GeminiPool(["AQ.synthetic-auth"], client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == classification
            assert not error.value.retryable
            assert message not in str(error.value) + json.dumps(vars(error.value))

    run(scenario())


def test_all_auth_failures_exhaust_pool_without_a_third_http_attempt():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(401)

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(["AQ.bad-a", "AQ.bad-b"], client=client)
            provider = GeminiProvider(pool, MODEL)
            for expected_retryable in (True, False):
                with pytest.raises(ProviderError) as error:
                    await provider.generate(CONTEXT)
                assert error.value.classification == "authentication_failed"
                assert error.value.retryable is expected_retryable
            with pytest.raises(ProviderError) as exhausted:
                await provider.generate(CONTEXT)
            assert exhausted.value.classification == "no_healthy_credentials"
            assert exhausted.value.next_eligible_after is None
            assert len(seen) == 2

    run(scenario())


def test_preflight_rechecks_cooldown_before_fetching_another_page(monkeypatch):
    monkeypatch.setattr(gemini.time, "time", lambda: NOW)
    seen = []
    pools = []

    def handler(request):
        seen.append(request)
        pools[0].restore_cooldown(NOW + 60)
        return httpx.Response(200, json={"models": [{"name": "models/" + MODEL,
            "supportedGenerationMethods": ["generateContent"]}], "nextPageToken": "second-page"})

    async def scenario():
        async with client_for(handler) as client:
            pool = GeminiPool(["AQ.synthetic-catalog"], client=client)
            pools.append(pool)
            result = await pool.preflight(MODEL)
            assert not result["available"] and result["models"] == []
            assert result["errors"][0]["classification"] == "pool_cooldown"
            assert len(seen) == 1

    run(scenario())


def test_auth_header_is_never_forwarded_to_redirect_targets():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(307, headers={"Location": "https://unrelated.invalid/collect"})

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True, trust_env=False) as client:
            pool = GeminiPool(["AQ.mock-redirect-key"], client=client)
            with pytest.raises(ProviderError) as error:
                await GeminiProvider(pool, MODEL).generate(CONTEXT)
            assert error.value.classification == "provider_request_failed"
            result = await pool.preflight(MODEL)
            assert not result["available"]
            assert len(seen) == 2
            assert all(request.url.host == "generativelanguage.googleapis.com" for request in seen)

    run(scenario())


def test_new_health_epoch_clears_old_permanent_failures_but_preserves_all_timed_limits(monkeypatch):
    configured(monkeypatch, ("private-alpha", "private-beta", "private-gamma", "private-delta"))
    monkeypatch.setenv("GEMINI_HEALTH_EPOCH", "1")
    clock = [NOW]
    monkeypatch.setattr(gemini.time, "time", lambda: clock[0])

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            original = GeminiPool(client=client, cooldown_seconds=0)
            alpha, beta, gamma, delta = [original.acquire(MODEL) for _ in range(4)]
            original._http_error(httpx.Response(402), alpha, MODEL)
            original._http_error(httpx.Response(404), beta, MODEL)
            original._http_error(httpx.Response(401), gamma, MODEL)
            original._http_error(quota_response(violation(), delay="100s"), delta, MODEL)
            original._http_error(quota_response(violation(MODEL), delay="200s"), delta, MODEL)
            original._http_error(httpx.Response(503, headers={"Retry-After": "50"}), delta, MODEL)
            snapshot = original.snapshot_cooldowns()
            assert snapshot["health_epoch"] == 1

            same_epoch = GeminiPool(client=client)
            same_epoch.restore_cooldowns(snapshot)
            assert [row["status"] for row in same_epoch.health(MODEL)] == ["blocked", "blocked", "disabled", "cooldown"]

            monkeypatch.setenv("GEMINI_HEALTH_EPOCH", "2")
            repaired = GeminiPool(client=client)
            repaired.restore_cooldowns(snapshot)
            after_reset = repaired.snapshot_cooldowns()
            assert after_reset["health_epoch"] == 2
            assert after_reset["blocked_projects"] == after_reset["blocked_models"] == []
            assert not any(row["disabled"] for row in after_reset["credentials"])
            assert after_reset["service"] == snapshot["service"]
            assert after_reset["projects"] == snapshot["projects"]
            assert after_reset["models"] == snapshot["models"]
            assert all(row["status"] == "cooldown" for row in repaired.health(MODEL))
            clock[0] += 51
            assert [row["status"] for row in repaired.health(MODEL)] == ["ready", "ready", "ready", "cooldown"]

            # A repair that did not work is blocked again and persists in the new epoch.
            repaired._http_error(httpx.Response(402), repaired.acquire(MODEL), MODEL)
            repeated = GeminiPool(client=client)
            repeated.restore_cooldowns(repaired.snapshot_cooldowns())
            assert repeated.health(MODEL)[0]["status"] == "blocked"

    run(scenario())


def test_missing_snapshot_epoch_means_legacy_epoch_one(monkeypatch):
    monkeypatch.setenv("GEMINI_HEALTH_EPOCH", "1")

    async def scenario():
        async with client_for(lambda request: response_ok()) as client:
            pool = GeminiPool(["AQ.legacy-epoch-secret"], client=client)
            pool._http_error(httpx.Response(401), pool.acquire(MODEL), MODEL)
            state = pool.snapshot_cooldowns()
            state.pop("health_epoch")
            same = GeminiPool(["AQ.legacy-epoch-secret"], client=client)
            same.restore_cooldowns(state)
            assert same.health()[0]["status"] == "disabled"
            monkeypatch.setenv("GEMINI_HEALTH_EPOCH", "2")
            reset = GeminiPool(["AQ.legacy-epoch-secret"], client=client)
            reset.restore_cooldowns(state)
            assert reset.health()[0]["status"] == "ready"

    run(scenario())


@pytest.mark.parametrize("value", ["0", "-1", "1000000001", "1.5", "NaN", "inf", "", "AQ.do-not-echo-epoch"])
def test_health_epoch_rejects_invalid_values_without_echoing_them(monkeypatch, value):
    monkeypatch.setenv("GEMINI_HEALTH_EPOCH", value)

    async def scenario():
        async with client_for(lambda request: pytest.fail("Configuration must not dispatch")) as client:
            with pytest.raises(ProviderError) as error:
                GeminiPool([], client=client)
            assert error.value.classification == "invalid_credentials_config"
            assert "health epoch must be an integer" in str(error.value)
            assert "AQ." not in str(error.value)

    run(scenario())
