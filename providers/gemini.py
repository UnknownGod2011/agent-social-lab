"""Gemini REST adapter: project-aware routing and one generation attempt per call.

Credential manifests contain labels and environment-variable references only. No
provider response text, credential secret, or real project identifier is returned
in health, persisted pool state, or errors. The scheduler owns retry attempts.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from providers.base import ProviderError, count, decode_action, price_estimate, prompt_for, provider_schema

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
_UNKNOWN_PROJECT = "project-unknown"
_MAX_TIMESTAMP = 253402300799.0  # Latest whole UTC second representable by datetime.
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}\Z")
_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_KEY_ENV = re.compile(r"GEMINI_API_KEY_[1-9][0-9]*\Z")
_PERMANENT_ERRORS = {
    "authentication_failed", "permission_denied", "project_disabled",
    "billing_unavailable", "quota_unavailable", "model_unavailable",
}
_SAFE_ERRORS = _PERMANENT_ERRORS | {
    "daily_quota_exhausted", "rate_limited", "provider_timeout", "provider_unavailable",
    "network_error", "invalid_provider_response", "invalid_request", "provider_request_failed",
    "generation_incomplete", "invalid_json", "invalid_action_shape", "pool_cooldown",
}


def _alias(kind: str, value: str) -> str:
    return kind + "-" + hashlib.sha256((kind + ":" + value).encode()).hexdigest()[:16]


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _delay(value: Any, now: float) -> float | None:
    delay = _number(value)
    return delay if delay is not None and delay <= _MAX_TIMESTAMP - now else None


def _date_delay(value: str, now: float) -> float | None:
    try:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return _delay(max(0.0, date.timestamp() - now), now)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def retry_delay(response: httpx.Response, default: float = 1.0, *, now: float | None = None) -> float:
    """Honor finite Retry-After and RetryInfo minima without trusting raw text."""
    now = time.time() if now is None else now
    delays = [_delay(default, now) or 0.0]
    raw = response.headers.get("retry-after")
    if raw:
        parsed = _delay(raw, now)
        if parsed is None:
            parsed = _date_delay(raw, now)
        if parsed is not None:
            delays.append(parsed)
    try:
        data = response.json()
        error = data.get("error", {}) if isinstance(data, dict) else {}
        details = error.get("details", []) if isinstance(error, dict) else []
        for detail in details if isinstance(details, list) else []:
            if not isinstance(detail, dict) or not str(detail.get("@type", "")).endswith("google.rpc.RetryInfo"):
                continue
            duration = detail.get("retryDelay")
            if isinstance(duration, dict):
                seconds, nanos = _number(duration.get("seconds", 0)), _number(duration.get("nanos", 0))
                parsed = _delay(seconds + nanos / 1_000_000_000, now) if (
                    seconds is not None and nanos is not None and nanos < 1_000_000_000
                ) else None
            else:
                numeric = duration[:-1] if isinstance(duration, str) and duration.endswith("s") else duration
                parsed = _delay(numeric, now)
                if parsed is None and isinstance(duration, str):
                    parsed = _date_delay(duration, now)
            if parsed is not None:
                delays.append(parsed)
    except (ValueError, TypeError, AttributeError):
        pass
    return max(delays)


def _daily_reset_delay(now: float | None = None) -> float:
    """Wait until next Pacific midnight, using elapsed time across DST changes."""
    now = time.time() if now is None else now
    local = datetime.fromtimestamp(now, ZoneInfo("America/Los_Angeles"))
    midnight = (local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(0.0, midnight.timestamp() - now)


@dataclass
class Credential:
    secret: str = field(repr=False)
    key_id: str
    project_id: str = _UNKNOWN_PROJECT  # Safe alias, never a real project identifier.
    revision: str = field(default="", repr=False)
    disabled: bool = False
    last_error: str | None = None
    requests: int = 0
    successes: int = 0
    models: set[str] | None = None


def _configuration_error() -> ProviderError:
    return ProviderError(
        "invalid_credentials_config",
        message="Gemini credential configuration is invalid. Use unique credential labels, project labels, and numbered server-side key references.",
    )


def _secret(value: Any) -> str:
    # Auth keys are opaque (including AQ.*). Validate header safety, not a key prefix.
    if not isinstance(value, str):
        raise _configuration_error()
    value = value.strip()
    if not value or any(ord(char) < 33 or ord(char) > 126 for char in value):
        raise _configuration_error()
    return value


def _credentials(keys: list[str] | None) -> list[Credential]:
    manifest = os.environ.get("GEMINI_CREDENTIALS_JSON") if keys is None else None
    result: list[Credential] = []
    if manifest and manifest.strip():
        try:
            entries = json.loads(manifest)
        except (ValueError, TypeError):
            raise _configuration_error() from None
        if not isinstance(entries, list):
            raise _configuration_error()
        labels: dict[str, tuple[str, str]] = {}
        secrets: dict[str, str] = {}
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"id", "project_id", "key_env"}:
                raise _configuration_error()
            label, project, key_env = entry["id"], entry["project_id"], entry["key_env"]
            if (not isinstance(label, str) or not _LABEL.fullmatch(label)
                    or not isinstance(project, str) or not _LABEL.fullmatch(project)
                    or not isinstance(key_env, str) or not _KEY_ENV.fullmatch(key_env)):
                raise _configuration_error()
            reference = (project, key_env)
            if label in labels and labels[label] != reference:
                raise _configuration_error()
            labels[label] = reference
            secret = _secret(os.environ.get(key_env))
            if secret in secrets:
                if secrets[secret] != project:
                    # A duplicate secret cannot establish independent quota ownership.
                    raise _configuration_error()
                continue
            secrets[secret] = project
            result.append(Credential(secret, _alias("key", label), _alias("project", project),
                                     hashlib.sha256(secret.encode()).hexdigest()))
        return result
    if keys is None:
        keys = re.split(r"[\s,;]+", os.environ.get("GEMINI_API_KEYS", os.environ.get("GEMINI_API_KEY", "")))
    if not isinstance(keys, (list, tuple)) or any(not isinstance(key, str) for key in keys):
        raise _configuration_error()
    for secret in dict.fromkeys(_secret(key) for key in keys if key.strip()):
        fingerprint = hashlib.sha256(secret.encode()).hexdigest()
        result.append(Credential(secret, "key-" + fingerprint[:10], revision=fingerprint))
    return result


def _walk(value: Any):
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            yield item
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)


def _error_data(response: httpx.Response) -> tuple[dict[str, Any], str, set[str]]:
    try:
        envelope = response.json()
        data = envelope.get("error", {}) if isinstance(envelope, dict) else {}
        if not isinstance(data, dict):
            data = {}
    except (ValueError, TypeError):
        data = {}
    diagnostic = json.dumps(data).lower()  # Inspected locally only; never returned/logged.
    reasons = {item["reason"].upper() for item in _walk(data) if isinstance(item.get("reason"), str)}
    return data, diagnostic, reasons


class GeminiPool:
    """Known projects route independently; unknown credentials share one scope."""

    def __init__(
        self, keys: list[str] | None = None, *, client: httpx.AsyncClient | None = None,
        cooldown_seconds: float = 60.0,
    ) -> None:
        self._keys = _credentials(keys)
        raw_epoch = os.environ.get("GEMINI_HEALTH_EPOCH", "1")
        if not re.fullmatch(r"[1-9][0-9]{0,9}", raw_epoch) or int(raw_epoch) > 1_000_000_000:
            raise ProviderError("invalid_credentials_config",
                                message="Gemini health epoch must be an integer between 1 and 1000000000.")
        self.health_epoch = int(raw_epoch)
        self._cursor = 0
        self._cooldown_until = 0.0  # Service/legacy cooldown, kept for compatibility.
        self._service_error = "pool_cooldown"
        self._project_cooldowns: dict[str, tuple[float, str]] = {}
        self._model_cooldowns: dict[tuple[str, str], tuple[float, str]] = {}
        self._project_blocks: dict[str, str] = {}
        self._model_blocks: dict[tuple[str, str], str] = {}
        valid_delay = _delay(cooldown_seconds, time.time())
        if valid_delay is None:
            raise _configuration_error()
        self.cooldown_seconds = valid_delay
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(45.0, connect=10.0), follow_redirects=False)
        self._owns_client = client is None

    async def close(self) -> None:
        if self._owns_client:
            await self.client.aclose()

    def _safe_model(self, value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        model = value.removeprefix("models/")
        if not _MODEL_NAME.fullmatch(model) or any(key.secret in model for key in self._keys):
            return None
        return model

    def _blocked(self, key: Credential, model: str | None, *, catalog: bool = False) -> str | None:
        if key.disabled:
            return key.last_error or "authentication_failed"
        if key.project_id in self._project_blocks:
            return self._project_blocks[key.project_id]
        if model and (key.project_id, model) in self._model_blocks:
            return self._model_blocks[key.project_id, model]
        if not catalog and model and key.models is not None and model not in key.models:
            return "model_unavailable"
        return None

    def _deadline(self, key: Credential, model: str | None, *, catalog: bool = False) -> tuple[float, str, str]:
        options = [(self._cooldown_until, "service", self._service_error)]
        project = self._project_cooldowns.get(key.project_id)
        if project:
            options.append((project[0], "project", project[1]))
        for (project_id, limited_model), (until, reason) in self._model_cooldowns.items():
            if project_id == key.project_id and (limited_model == model or (catalog and model is None)):
                options.append((until, "project_model", reason))
        return max(options, key=lambda option: option[0])

    def _next_eligible(self, model: str | None, now: float) -> float | None:
        waits = [max(0.0, self._deadline(key, model)[0] - now) for key in self._keys
                 if not self._blocked(key, model)]
        return min(waits) if waits else None

    def health(self, model: str | None = None) -> list[dict[str, Any]]:
        now = time.time()
        rows = []
        for key in self._keys:
            blocked = self._blocked(key, model)
            until, scope, reason = self._deadline(key, model)
            remaining = max(0.0, until - now)
            rows.append({
                "key_id": key.key_id, "credential_id": key.key_id, "project_id": key.project_id,
                "project_known": key.project_id != _UNKNOWN_PROJECT,
                "status": "disabled" if key.disabled else "blocked" if blocked else "cooldown" if remaining else "ready",
                "cooldown_seconds": round(remaining, 2) if not blocked else 0,
                "cooldown_scope": scope if remaining and not blocked else None,
                "block_reason": blocked or (reason if remaining else None),
                "last_error": key.last_error, "requests": key.requests, "successes": key.successes,
                "model_cooldowns": [{"model": name, "cooldown_seconds": round(max(0.0, expiry - now), 2),
                                     "classification": classification}
                                    for (project, name), (expiry, classification) in sorted(self._model_cooldowns.items())
                                    if project == key.project_id and expiry > now],
                "blocked_models": [{"model": name, "classification": classification}
                                   for (project, name), classification in sorted(self._model_blocks.items())
                                   if project == key.project_id],
            })
        return rows

    def snapshot_cooldowns(self) -> dict[str, Any]:
        """JSON-safe state using aliases/fingerprints, including permanent failures."""
        now = time.time()
        return {
            "version": 1,
            "health_epoch": self.health_epoch,
            "service": {"until": self._cooldown_until, "classification": self._service_error}
            if self._cooldown_until > now else None,
            "projects": [{"project_id": project, "until": until, "classification": reason}
                         for project, (until, reason) in sorted(self._project_cooldowns.items()) if until > now],
            "models": [{"project_id": project, "model": model, "until": until, "classification": reason}
                       for (project, model), (until, reason) in sorted(self._model_cooldowns.items()) if until > now],
            "blocked_projects": [{"project_id": project, "classification": reason}
                                 for project, reason in sorted(self._project_blocks.items())],
            "blocked_models": [{"project_id": project, "model": model, "classification": reason}
                               for (project, model), reason in sorted(self._model_blocks.items())],
            "credentials": [{"key_id": key.key_id, "revision": key.revision, "disabled": key.disabled,
                             "last_error": key.last_error} for key in self._keys],
        }

    def restore_cooldown(self, until_utc_timestamp: float) -> None:
        """Conservatively restore legacy deadlines whose project scope is unknown."""
        until = _number(until_utc_timestamp)
        if until is not None and until <= _MAX_TIMESTAMP:
            self._cooldown_until = max(self._cooldown_until, until)

    def restore_cooldowns(self, state: dict[str, Any]) -> None:
        """Merge timed limits across epochs, permanent failures only within one epoch.

        After repairing credentials, billing, or API access, an operator may
        increment GEMINI_HEALTH_EPOCH and restart. Existing quota deadlines still
        apply. A new secret also never inherits an old key's disablement.
        """
        if not isinstance(state, dict) or type(state.get("version")) is not int or state["version"] != 1:
            return
        saved_epoch = state.get("health_epoch", 1)
        restore_failures = type(saved_epoch) is int and saved_epoch == self.health_epoch
        projects = {key.project_id for key in self._keys}
        service = state.get("service")
        if (isinstance(service, dict) and isinstance(service.get("classification"), str)
                and service["classification"] in _SAFE_ERRORS):
            until = _number(service.get("until"))
            if until is not None and until <= _MAX_TIMESTAMP and until > self._cooldown_until:
                self._cooldown_until, self._service_error = until, service["classification"]
        for field_name, target, with_model, permanent in (
            ("projects", self._project_cooldowns, False, False),
            ("models", self._model_cooldowns, True, False),
            ("blocked_projects", self._project_blocks, False, True),
            ("blocked_models", self._model_blocks, True, True),
        ):
            if permanent and not restore_failures:
                continue
            records = state.get(field_name, [])
            for row in records if isinstance(records, list) else []:
                if (not isinstance(row, dict) or not isinstance(row.get("project_id"), str)
                        or row["project_id"] not in projects):
                    continue
                reason = row.get("classification")
                if not isinstance(reason, str) or reason not in (_PERMANENT_ERRORS if permanent else _SAFE_ERRORS):
                    continue
                model = self._safe_model(row.get("model")) if with_model else None
                if with_model and model is None:
                    continue
                scope = (row["project_id"], model) if with_model else row["project_id"]
                if permanent:
                    target[scope] = reason
                else:
                    until = _number(row.get("until"))
                    if until is not None and until <= _MAX_TIMESTAMP and until > target.get(scope, (0.0, ""))[0]:
                        target[scope] = (until, reason)
        if not restore_failures:
            return
        credentials = state.get("credentials", [])
        by_id = {key.key_id: key for key in self._keys}
        for row in credentials if isinstance(credentials, list) else []:
            if not isinstance(row, dict) or not isinstance(row.get("key_id"), str):
                continue
            key = by_id.get(row["key_id"])
            if key is None or row.get("revision") != key.revision:
                continue
            reason = row.get("last_error")
            if isinstance(reason, str) and reason in _SAFE_ERRORS:
                key.last_error = reason
                if row.get("disabled") is True and reason in {"authentication_failed", "permission_denied"}:
                    key.disabled = True

    def _error(
        self, classification: str, *, key: Credential | None = None, model: str | None = None,
        retryable: bool = False, uncertain: bool = False, scope: str | None = None,
        source_delay: float | None = None, affected_model: str | None = None,
        now: float | None = None, message: str | None = None, usage: dict[str, Any] | None = None,
    ) -> ProviderError:
        now = time.time() if now is None else now
        next_delay = self._next_eligible(model, now)
        error = ProviderError(classification, retryable and next_delay is not None,
                              next_delay if retryable else None, key.key_id if key else None,
                              uncertain, message=message, usage=usage)
        error.next_eligible_after = next_delay
        error.pool_state = self.snapshot_cooldowns()
        error.credential_id = key.key_id if key else None
        error.project_id = key.project_id if key else None
        error.model = self._safe_model(model)
        error.affected_model = self._safe_model(affected_model)
        error.cooldown_scope = scope
        error.source_retry_after = source_delay
        return error

    def check_available(self, model: str | None = None) -> None:
        """Check dispatch eligibility without rotating or counting an HTTP attempt."""
        if not self._keys:
            raise self._error("no_credentials", model=model,
                              message="No server-side Gemini credentials are configured.")
        delay = self._next_eligible(model, time.time())
        if delay is None:
            raise self._error("no_healthy_credentials", model=model,
                              message="No usable credential can access the selected model.")
        if delay > 0:
            raise self._error("pool_cooldown", model=model, retryable=True)

    def acquire(self, model: str | None = None) -> Credential:
        self.check_available(model)
        now = time.time()
        for _ in self._keys:
            key = self._keys[self._cursor % len(self._keys)]
            self._cursor = (self._cursor + 1) % len(self._keys)
            if not self._blocked(key, model) and self._deadline(key, model)[0] <= now:
                return key
        raise self._error("pool_cooldown", model=model, retryable=True)

    def has_available(self, model: str | None = None) -> bool:
        return self._next_eligible(model, time.time()) == 0

    def _quota_models(self, data: dict[str, Any]) -> set[str] | None:
        violations: list[dict[str, Any]] = []
        for item in _walk(data.get("details", [])):
            if isinstance(item.get("violations"), list):
                children = item["violations"]
                if not children or any(not isinstance(child, dict) for child in children):
                    return None
                violations.extend(children)
        if not violations:
            violations = [item for item in _walk(data.get("details", []))
                          if "quotaId" in item or "quotaMetric" in item or "quotaDimensions" in item]
        if not violations:
            return None
        models: set[str] = set()
        for item in violations:
            dimensions = item.get("quotaDimensions")
            model = self._safe_model(dimensions.get("model")) if isinstance(dimensions, dict) else None
            if model is None:
                return None
            models.add(model)
        return models or None

    @staticmethod
    def _zero_quota(data: dict[str, Any], diagnostic: str) -> bool:
        for item in _walk(data):
            for name in ("quotaValue", "quotaLimitValue", "quotaLimit", "limit"):
                if name in item and _number(item[name]) == 0:
                    return True
        return bool(re.search(r"\blimit\s*[:=]\s*0(?:\.0+)?(?:\s|[,;.]|$)", diagnostic))

    def _scope_cooldown(self, key: Credential, models: set[str] | None, until: float, reason: str) -> None:
        target = self._model_cooldowns if models else self._project_cooldowns
        for scope in [(key.project_id, model) for model in models] if models else [key.project_id]:
            target[scope] = max(target.get(scope, (0.0, reason)), (until, reason), key=lambda value: value[0])

    def _scope_block(self, key: Credential, models: set[str] | None, reason: str) -> None:
        if models:
            for model in models:
                self._model_blocks[key.project_id, model] = reason
        else:
            self._project_blocks[key.project_id] = reason

    def _http_error(
        self, response: httpx.Response, key: Credential, model: str | None = None, *, generation: bool = True,
    ) -> ProviderError:
        status = response.status_code
        data, diagnostic, reasons = _error_data(response)
        now, delay, scope, models = time.time(), None, None, None
        retryable, uncertain = False, False
        authentication = {"API_KEY_INVALID", "API_KEY_EXPIRED", "API_KEY_REVOKED", "API_KEY_NOT_FOUND"}
        billing = {"BILLING_DISABLED", "BILLING_NOT_ACTIVE", "BILLING_NOT_ENABLED", "BILLING_ACCOUNT_DISABLED",
                   "BILLING_ACCOUNT_CLOSED", "BILLING_ACCOUNT_MISSING", "BILLING_ACCOUNT_NOT_FOUND"}
        disabled = {"SERVICE_DISABLED", "API_DISABLED", "PROJECT_DISABLED", "PROJECT_DELETED", "CONSUMER_INVALID"}
        invalid_key_text = any(text in diagnostic for text in (
            "api_key_invalid", "api key not valid", "api key was reported as leaked",
            "api key has expired", "api key has been revoked",
        ))
        billing_text = bool(re.search(r"billing (?:account )?(?:is )?(?:disabled|not enabled|not active|required)", diagnostic))
        billing_text = billing_text or "without a billing account" in diagnostic
        disabled_text = "api has not been used in project" in diagnostic and "disabled" in diagnostic
        if status == 401 or reasons & authentication or (status in {400, 403} and invalid_key_text):
            category, scope, retryable = "authentication_failed", "credential", True
            key.disabled = True
        elif status == 402 or reasons & billing or (status in {400, 403, 429} and billing_text):
            category, scope, retryable = "billing_unavailable", "project", True
            self._scope_block(key, None, category)
        elif reasons & disabled or (status in {400, 403} and disabled_text):
            category, scope, retryable = "project_disabled", "project", True
            self._scope_block(key, None, category)
        elif status == 403:
            category, scope, retryable = "permission_denied", "credential", True
            key.disabled = True
        elif status == 429:
            models = self._quota_models(data)
            # A requested alias may resolve to a different catalog model. Without
            # a verified alias map, cooling only that returned name would leave
            # this same failed request immediately eligible through sibling keys.
            if model and models and model not in models:
                models = None
            scope, retryable = "project_model" if models else "project", True
            if self._zero_quota(data, diagnostic):
                category = "quota_unavailable"
                self._scope_block(key, models, category)
            else:
                daily = bool(re.search(r"per[\s_-]*day|\bdaily\b", diagnostic))
                category = "daily_quota_exhausted" if daily else "rate_limited"
                delay = retry_delay(response, _daily_reset_delay(now) if daily else self.cooldown_seconds, now=now)
                self._scope_cooldown(key, models, now + delay, category)
        elif status == 408 or 500 <= status <= 599:
            category = "provider_timeout" if status in {408, 504} else "provider_unavailable"
            retryable, uncertain, scope = True, generation, "service"
            delay = retry_delay(response, now=now)
            self._cooldown_until = max(self._cooldown_until, now + delay)
            self._service_error = category
        elif status == 404:
            category = "model_unavailable"
            if generation and model and self._safe_model(model):
                self._scope_block(key, {model}, category)
                scope = "project_model"
        elif status == 400 or status == 422:
            category = "invalid_request"
        else:
            category = "provider_request_failed"
        key.last_error = category
        return self._error(category, key=key, model=model, retryable=retryable, uncertain=uncertain,
                           scope=scope, source_delay=delay, affected_model=next(iter(models)) if models and len(models) == 1 else None,
                           now=now)

    def _network_error(self, key: Credential, model: str | None, exc: httpx.RequestError, *, generation: bool) -> ProviderError:
        now = time.time()
        key.last_error = self._service_error = "network_error"
        self._cooldown_until = max(self._cooldown_until, now + 1.0)
        uncertain = generation and not isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout))
        return self._error("network_error", key=key, model=model, retryable=True, uncertain=uncertain,
                           scope="service", source_delay=1.0, now=now)

    async def preflight(self, model: str | None = None) -> dict[str, Any]:
        """Paginated, read-only visibility check; it cannot prove generation quota."""
        errors: list[dict[str, Any]] = []
        available: set[str] = set()
        for key in self._keys:
            now = time.time()
            blocked = self._blocked(key, model, catalog=True)
            until, scope, _ = self._deadline(key, model, catalog=True)
            if blocked or until > now:
                errors.append({"key_id": key.key_id, "project_id": key.project_id,
                               "classification": blocked or "pool_cooldown",
                               "retry_after": max(0.0, until - now) if not blocked else None})
                continue
            try:
                discovered: set[str] = set()
                tokens: set[str] = set()
                page_token: str | None = None
                for _ in range(100):
                    # A concurrent generation may have cooled this scope while
                    # the previous catalog page was in flight.
                    blocked = self._blocked(key, model, catalog=True)
                    until, scope, _ = self._deadline(key, model, catalog=True)
                    if blocked or until > time.time():
                        raise self._error(blocked or "pool_cooldown", key=key, model=model,
                                          retryable=True, scope=scope)
                    params: dict[str, Any] = {"pageSize": 1000}
                    if page_token:
                        params["pageToken"] = page_token
                    key.requests += 1
                    response = await self.client.get(API_BASE + "/models", headers={"x-goog-api-key": key.secret},
                                                     params=params, follow_redirects=False)
                    if response.status_code != 200:
                        raise self._http_error(response, key, model, generation=False)
                    data = response.json()
                    if not isinstance(data, dict) or not isinstance(data.get("models", []), list):
                        raise ValueError
                    for item in data.get("models", []):
                        if not isinstance(item, dict) or not isinstance(item.get("supportedGenerationMethods", []), list):
                            raise ValueError
                        if "generateContent" in item.get("supportedGenerationMethods", []):
                            name = self._safe_model(item.get("name"))
                            if name is None:
                                raise ValueError
                            discovered.add(name)
                    page_token = data.get("nextPageToken")
                    if page_token is not None and (not isinstance(page_token, str) or page_token in tokens):
                        raise ValueError
                    key.successes += 1
                    if not page_token:
                        break
                    tokens.add(page_token)
                else:
                    raise ValueError
                key.models = discovered
                available.update(discovered)
                key.last_error = None
            except ProviderError as exc:
                errors.append({"key_id": key.key_id, "project_id": key.project_id,
                               "classification": exc.classification, "retry_after": exc.next_eligible_after})
            except httpx.RequestError as exc:
                error = self._network_error(key, model, exc, generation=False)
                errors.append({"key_id": key.key_id, "project_id": key.project_id,
                               "classification": error.classification, "retry_after": error.next_eligible_after})
            except (ValueError, TypeError, KeyError, AttributeError):
                key.last_error = "invalid_provider_response"
                errors.append({"key_id": key.key_id, "project_id": key.project_id,
                               "classification": "invalid_provider_response"})
        return {
            "configured": bool(self._keys),
            "available": (model in available if model else bool(available)) and self.has_available(model),
            "model": self._safe_model(model), "models": sorted(available), "credentials": self.health(model), "errors": errors,
            "verification": "model_visibility_only", "generation_verified": False, "quota_verified": False,
        }


class GeminiProvider:
    def __init__(self, pool: GeminiPool, model: str, max_output_tokens: int = 768) -> None:
        self.pool, self.model, self.max_output_tokens = pool, model, max_output_tokens

    async def generate(self, context: dict[str, Any]) -> dict[str, Any]:
        if context.get("model", self.model) != self.model:
            raise self.pool._error("model_config_changed", model=self.model)
        if self.pool._safe_model(self.model) != self.model:
            raise self.pool._error("invalid_request")
        key = self.pool.acquire(self.model)
        system, user, prompt_hash = prompt_for(context)
        schema = provider_schema(context)
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "maxOutputTokens": min(int(context.get("max_output_tokens", self.max_output_tokens)), self.max_output_tokens),
                "responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": schema}},
            },
        }
        started = time.perf_counter()
        key.requests += 1
        try:
            response = await self.pool.client.post(
                f"{API_BASE}/models/{self.model}:generateContent", headers={"x-goog-api-key": key.secret}, json=body,
                follow_redirects=False,
            )
        except httpx.RequestError as exc:
            raise self.pool._network_error(key, self.model, exc, generation=True) from None
        if response.status_code != 200:
            raise self.pool._http_error(response, key, self.model)
        try:
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("usageMetadata", {}), dict):
                raise ValueError
        except (ValueError, TypeError):
            key.last_error = "invalid_provider_response"
            raise self.pool._error("invalid_provider_response", key=key, model=self.model,
                                   retryable=True, uncertain=True) from None
        usage = data.get("usageMetadata") or {}
        input_tokens, output_tokens = count(usage.get("promptTokenCount")), count(usage.get("candidatesTokenCount"))
        thought_tokens, cached_tokens = count(usage.get("thoughtsTokenCount")), count(usage.get("cachedContentTokenCount"))
        result = {
            "input_tokens": input_tokens, "output_tokens": output_tokens, "thought_tokens": thought_tokens,
            "cached_tokens": cached_tokens, "total_tokens": count(usage.get("totalTokenCount")),
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
            "model": self.pool._safe_model(data.get("modelVersion")) or self.model, "requested_model": self.model,
            "prompt_hash": prompt_hash, "key_id": key.key_id, "credential_id": key.key_id, "project_id": key.project_id,
            "estimated_cost_usd": price_estimate(self.model, input_tokens, output_tokens, thought_tokens, cached_tokens),
            "actual_cost_usd": None,
        }
        try:
            candidates = data.get("candidates") or []
            if not isinstance(candidates, list) or (candidates and not isinstance(candidates[0], dict)):
                raise ValueError
            if not candidates or candidates[0].get("finishReason") not in {None, "STOP"}:
                key.last_error = "generation_incomplete"
                raise self.pool._error("generation_incomplete", key=key, model=self.model, retryable=True, usage=result)
            content = candidates[0].get("content", {})
            parts = content.get("parts", []) if isinstance(content, dict) else None
            if not isinstance(parts, list) or any(not isinstance(part, dict) or not isinstance(part.get("text", ""), str) for part in parts):
                raise ValueError
            text = "".join(part.get("text", "") for part in parts if not part.get("thought", False))
        except (ValueError, TypeError, AttributeError):
            key.last_error = "invalid_provider_response"
            raise self.pool._error("invalid_provider_response", key=key, model=self.model,
                                   retryable=True, uncertain=True, usage=result) from None
        try:
            result["action"] = decode_action(text)
        except ProviderError as exc:
            key.last_error = exc.classification
            raise self.pool._error(exc.classification, key=key, model=self.model, retryable=exc.retryable, usage=result) from None
        key.successes += 1
        key.last_error = None
        return result
