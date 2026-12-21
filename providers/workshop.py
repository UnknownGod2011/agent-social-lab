"""One private DeepSeek request per reserved workshop turn. No retries or fallback."""

import httpx

from providers.deepseek import BASE_URL, DEFAULT_MODEL


class WorkshopError(Exception):
    """Only this classification may be recorded when a request fails."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def build_request(payload: str, cap: int) -> dict:
    if not isinstance(payload, str) or type(cap) is not int or not 1 <= cap <= 393_216:
        raise WorkshopError("invalid_request")
    return {
        "model": DEFAULT_MODEL,
        "messages": [
            {"role": "system", "content": "Respond with one JSON object matching the requested format."},
            {"role": "user", "content": payload},
        ],
        "response_format": {"type": "json_object"},
        "max_tokens": cap,
        "temperature": 0,
        "thinking": {"type": "disabled"},
        "stream": False,
    }


def _counts(usage: object) -> dict:
    fields = ("prompt_tokens", "completion_tokens", "total_tokens",
              "prompt_cache_hit_tokens", "prompt_cache_miss_tokens")
    if not isinstance(usage, dict) or any(type(usage.get(k)) is not int or usage[k] < 0 for k in fields):
        raise WorkshopError("invalid_usage")
    prompt, hits = usage["prompt_tokens"], usage["prompt_cache_hit_tokens"]
    details = usage.get("prompt_tokens_details", {})
    if (prompt != hits + usage["prompt_cache_miss_tokens"]
            or usage["total_tokens"] != prompt + usage["completion_tokens"]):
        raise WorkshopError("invalid_usage")
    if not isinstance(details, dict):
        raise WorkshopError("invalid_usage")
    cached = details.get("cached_tokens", hits)
    if type(cached) is not int or cached != hits:
        raise WorkshopError("invalid_usage")
    return {k: usage[k] for k in fields}


def call(client: httpx.Client, key: str, body: dict) -> dict:
    """Use the caller's timeout. Preserve even blank or truncated visible output for scoring."""
    try:
        response = client.post(
            BASE_URL + "/chat/completions", headers={"Authorization": "Bearer " + key},
            json=body, follow_redirects=False,
        )
    except httpx.TimeoutException:
        raise WorkshopError("timeout") from None
    except (httpx.HTTPError, httpx.InvalidURL):
        raise WorkshopError("network_error") from None
    except (ValueError, TypeError):
        raise WorkshopError("invalid_request") from None
    if response.status_code != 200:
        raise WorkshopError(f"http_{response.status_code}")

    try:
        data = response.json()
        (choice,) = data["choices"]
        finish = choice["finish_reason"]
        content = choice["message"]["content"]
        model, request_id = data["model"], data["id"]
        fingerprint = data.get("system_fingerprint")
        raw = "" if content is None else content
        if finish not in ("stop", "length", "content_filter") or not model or not request_id:
            raise WorkshopError("invalid_response")
        visible = (raw, model, request_id, fingerprint if fingerprint is not None else "")
        if any(not isinstance(s, str) or key in s for s in visible):
            raise WorkshopError("invalid_response")
        return {
            "raw": raw, "model": model, "usage": _counts(data.get("usage")),
            "finish_reason": finish, "id": request_id, "system_fingerprint": fingerprint,
        }
    except (ValueError, KeyError, TypeError, RecursionError):
        raise WorkshopError("invalid_response") from None
