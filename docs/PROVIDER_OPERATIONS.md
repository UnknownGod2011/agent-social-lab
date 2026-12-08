# Provider credentials, retries and research integrity

## Configure the server

Keep credentials in a runtime secret store or a private ignored `.env` file, never
in Git or `web/`. Configure `DEEPSEEK_API_KEY` and `GEMINI_API_KEY_1` through
`GEMINI_API_KEY_8`. The numbers are stable labels, not priority or model names.
`GEMINI_CREDENTIALS_JSON` contains a JSON array of references, for example:

```json
[
  {"id":"gemini-01","project_id":"YOUR_FIRST_REAL_PROJECT_NUMBER","key_env":"GEMINI_API_KEY_1"},
  {"id":"gemini-02","project_id":"YOUR_SECOND_REAL_PROJECT_NUMBER","key_env":"GEMINI_API_KEY_2"}
]
```

This is a format example, not a usable configuration. Add one entry per credential.
Use the true quota project membership: two keys in the same project **must** share
the same `project_id`. The private manifest may use the supplied project numbers;
public health and event records contain safe aliases/fingerprints. Literal keys
are rejected in the manifest; `key_env` references a numbered server variable.
Treat keys as opaque strings, including Google's `AQ.` authorization keys.

The named manifest takes precedence over the legacy `GEMINI_API_KEYS` list. Legacy
keys without project identity deliberately share a quota bucket. Explicit
constructor credentials remain available for isolated tests. Missing, ambiguous
or contradictory configuration fails visibly; it does not silently fall back to
another provider or a guessed model.

## What the runtime does

- Rotates eligible credentials, sharing quotas for keys in the same project.
- Honors structured Google quota details and both forms of HTTP `Retry-After`.
- Defers daily quotas until midnight Pacific time, using a timezone-aware reset.
- Quarantines invalid credentials; configuration/billing failures do not trigger
  endless retries. Whole-service outages back off rather than burning every key.
- Keeps the requested model and exact work item unchanged through a retry.
- Uses one HTTP attempt per adapter call. The scheduler owns bounded retries,
  at most four actual attempts per logical turn in the current v1 runtime.
- Records pure pool waiting separately from model attempts, so waiting does not
  consume call/token budget. Attempts with uncertain usage retain reservations.
- Persists safe pool state in run events and restores it before resumed dispatch.
  Replacement secrets under an old label are not disabled by an old key's state.
- Keeps mock output explicitly separate. Exhaustion cannot synthesize success.

This pool does not create new projects or keys, bypass restrictions, or make quota
claims based on key count. Each configured project remains subject to its own
limits, and the research run has an aggregate budget. Provider availability is an
operational variable recorded separately from team performance.

## Validation and operations

```sh
.venv/bin/python scripts/check_provider.py --provider deepseek
.venv/bin/python scripts/check_provider.py --provider gemini --model gemini-3.5-flash-lite
```

These commands list models. A successful catalog call confirms visibility, not
that a project can pay for or complete generation. Appending `--generate`
authorizes one short generation, capped at 64 output tokens, with no hidden retry.
Run it only in a runtime that already has the intended secrets and an approved
validation allowance. Normal tests use mock HTTP transports and need no secrets.

For persistent execution, inject secrets into the actual runner. GitHub connection
for file edits is distinct from GitHub Actions secret administration. The current
connector can write code but exposes no secret-write operation. ChatGPT hourly
development does not automatically receive repository secrets; paid experiment
jobs must execute in a separately verified runner that receives them. Until that
is configured, offline development and CI continue, automated live calls stay off.

Run-event snapshots preserve failures/cooldowns observed during experiments.
Standalone preflight state is local to that pool process unless a surrounding
runner persists it. Do not advertise it as a durable cross-process global limiter.
The existing scheduler serializes dispatch per server; multiple independent
processes need a shared quota coordinator before high-concurrency research runs.
Do not automatically resume a `provider_blocked` run to reset its retry allowance.

After correcting persistent billing, API access or authentication, explicitly
increment `GEMINI_HEALTH_EPOCH` (positive integer, default 1) and restart the server.
Old permanent failure state then stops applying. **Timed project/model/service
cooldowns still apply**, and logical attempt budgets are unchanged. If the provider
still rejects access, that failure persists in the new epoch. Do not use epoch
changes as an automatic retry mechanism or to bypass provider restrictions.

## Research version boundary

Legacy v1 retries malformed JSON but records schema-invalid actions as rejections.
That behavior is retained for reproducibility in this infrastructure change.
The proposed v2 study must explicitly freeze how model-invalid decisions are scored
and must not count regeneration as a transport retry. Provider reliability alone
does not implement the five-arm research protocol.

## Official sources checked 2026-12-08

- [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits): per-project
  RPM/TPM/RPD limits and midnight Pacific daily reset.
- [Gemini API key guide](https://ai.google.dev/gemini-api/docs/api-key): standard and
  authorization keys, environment variables and secret handling.
- [GenerateContent reference](https://aistudio.google.com/api-reference/generate-content/generate-content):
  `responseFormat.text`, model version, response ID and usage metadata.
- [Google RPC error details](https://github.com/googleapis/googleapis/blob/master/google/rpc/error_details.proto):
  RetryInfo, QuotaFailure and ErrorInfo fields.
- [DeepSeek error codes](https://api-docs.deepseek.com/quick_start/error_codes/).
- [DeepSeek model pricing](https://api-docs.deepseek.com/quick_start/pricing/).
