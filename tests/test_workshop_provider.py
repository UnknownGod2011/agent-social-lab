import json

import httpx
import pytest

from providers.workshop import WorkshopError, build_request, call


KEY = "mock-workshop-credential"
PAYLOAD = '  {"task": "book a seat — 雪"}\n'
COUNTS = {"prompt_tokens": 12, "prompt_cache_hit_tokens": 3, "prompt_cache_miss_tokens": 9,
          "completion_tokens": 4, "total_tokens": 16}


def completion(content="{}", finish="stop"):
    return {
        "id": "mock-id", "model": "deepseek-flash",
        "usage": {**COUNTS, "prompt_tokens_details": {"cached_tokens": 3}},
        "choices": [{"finish_reason": finish, "message": {
            "role": "assistant", "content": content, "reasoning_content": "excluded",
        }}],
    }


def request(handler):
    with httpx.Client(transport=httpx.MockTransport(handler), timeout=11, follow_redirects=True) as client:
        return call(client, KEY, build_request(PAYLOAD, 120))


@pytest.mark.parametrize("cap", [0, -1, True, 393_217])
def test_invalid_cap(cap):
    with pytest.raises(WorkshopError, match="^invalid_request$"):
        build_request(PAYLOAD, cap)


def test_fixed_request_and_visible_fields_only():
    def handler(req):
        assert req.method == "POST" and str(req.url) == "https://api.deepseek.com/chat/completions"
        assert req.headers["authorization"] == "Bearer " + KEY
        assert req.extensions["timeout"]["read"] == 11
        body = json.loads(req.content)
        system = body["messages"][0]["content"]
        assert isinstance(system, str) and "JSON" in system
        assert body == {
            "model": "deepseek-flash", "max_tokens": 120, "thinking": {"type": "disabled"},
            "temperature": 0, "stream": False, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": PAYLOAD}],
        }
        return httpx.Response(200, json={**completion(PAYLOAD), "system_fingerprint": "mock-fp"})

    assert request(handler) == {
        "raw": PAYLOAD, "usage": COUNTS, "model": "deepseek-flash",
        "id": "mock-id", "system_fingerprint": "mock-fp", "finish_reason": "stop",
    }


@pytest.mark.parametrize("content,finish", [
    ("", "stop"), ("    ", "stop"), ('{"pass":', "length"), (None, "content_filter"),
])
def test_keeps_unusable_output_and_billable_usage(content, finish):
    result = request(lambda req: httpx.Response(200, json=completion(content, finish)))
    assert result["raw"] == (content or "") and result["finish_reason"] == finish
    assert result["usage"] == COUNTS and result["system_fingerprint"] is None


@pytest.mark.parametrize("usage", [
    None, {}, {**COUNTS, "total_tokens": 15}, {**COUNTS, "prompt_cache_hit_tokens": 0},
    {**COUNTS, "prompt_cache_hit_tokens": -1, "prompt_cache_miss_tokens": 13},
    {**COUNTS, "completion_tokens": True, "total_tokens": 13}, {**COUNTS, "prompt_tokens": 12.0},
    {**COUNTS, "prompt_tokens_details": {"cached_tokens": 1}},
])
def test_bad_counts_are_never_guessed(usage):
    with pytest.raises(WorkshopError, match="^invalid_usage$"):
        request(lambda req: httpx.Response(200, json={**completion(), "usage": usage}))


@pytest.mark.parametrize("data", [
    {}, completion(KEY), completion([]), completion(finish="insufficient_system_resource"),
    {**completion(), "choices": []}, {**completion(), "choices": completion()["choices"] * 2},
    {**completion(), "system_fingerprint": {"leak": KEY}},
])
def test_malformed_response_is_not_an_agent_turn(data):
    with pytest.raises(WorkshopError, match="^invalid_response$"):
        request(lambda req: httpx.Response(200, json=data))


@pytest.mark.parametrize("status,code", [
    (307, "http_307"), (429, "http_429"), (503, "http_503"), (200, "invalid_response"),
    (httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "network_error"),
])
def test_single_attempt_no_redirect_or_error_leak(status, code):
    attempts = []

    def handler(req):
        attempts.append(req)
        if isinstance(status, int):
            return httpx.Response(status, text=KEY, headers={"Location": "https://elsewhere.invalid/"})
        raise status(KEY)

    with pytest.raises(WorkshopError) as caught:
        request(handler)
    assert len(attempts) == 1
    assert caught.value.code == str(caught.value) == code
    assert KEY not in repr(caught.value)
