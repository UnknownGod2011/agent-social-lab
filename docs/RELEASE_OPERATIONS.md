# Public release operations

## What this build publishes

The Vercel build emits only `.vercel/output/config.json` and static assets under
`.vercel/output/static/`. The public React app reads generated mock replay JSON.
The private FastAPI app, SQLite database, provider operations and live controls
are not deployed by this build. The public site is a research demonstration, not
the headless experiment runner.

`scripts/build_public_release.py` executes state validation, all backend tests,
the frontend framing test, the public frontend build, and mock replay generation.
It then rejects missing demo files, non-mock run metadata, configured-provider
health, unindexed recordings, private file types and credential-shaped bytes. The
generated demo subtree is cleared before recording to discard copied/stale exports.
It emits the artifact only
after those checks pass and removes stale generated output first. These checks are
defense in depth, not proof that arbitrary future data is safe to publish.

The build's subprocess environment removes provider credentials and disables
dotenv loading. Never put secrets in `VITE_*`, frontend source, recordings or public
project variables. Research keys belong only in the private execution environment.
No keys are needed to build or view this demonstration.

## GitHub integration and verification

Repository configuration is prepared for a Vercel project with repository root
as Root Directory and framework **Other** (represented by `framework: null`).
The install and build commands are in `vercel.json`; they install the locked
Python dependencies and `web/package-lock.json`. Do not override those commands
with an unverified older dashboard setting.

The previous repository documented manual PowerShell deployment. This session
cannot verify or change the existing project's Git connection because access to
the user's signed-in browser is deferred. Therefore **automatic deployment and
production promotion remain unverified**, even when GitHub CI succeeds.

When that access is available, verify the connected repository, root directory,
production branch, build commands and preview configuration. Configure deployment
checks to require Research CI before production promotion where the account
supports them. Build-time tests still enforce the release gate independently.
Verify a preview's source SHA, successful build, HTTP response, static asset
loading, navigation and demo replay before promoting it. Preserve the previous
working deployment until verification is complete; use Vercel rollback if promotion
reveals a regression. Record the deployment URL and SHA in validation evidence.

Root `package.json` pins Vercel to Node 22, matching CI. Local release verification
needs Node 22.18 or later within that major because the framing test imports
TypeScript directly. Vercel chooses the current patch of the configured major.

The historical `scripts/deploy_preview.ps1` is retained for compatibility. It is
not evidence that the new Git build or existing project integration has passed.

## Local verification

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
npm --prefix web ci --ignore-scripts
.venv/bin/python scripts/build_public_release.py
```

The last command tests and builds; it never deploys. Generated output is ignored
by Git. Provider smoke tests and experiment execution are separate operations with
their own authorization, credential and budget gates.

## Primary references

Verified 2026-12-08:

- Vercel [Build Output API](https://vercel.com/docs/build-output-api): a build can
  emit the platform's native output directory directly.
- Vercel [primitives](https://vercel.com/docs/build-output-api/primitives): static
  assets and functions are explicit output primitives.
- Vercel [deployment checks](https://vercel.com/docs/deployment-checks): external
  checks can control production promotion when configured.
- Vercel [GitHub integration](https://vercel.com/docs/git/vercel-for-github): Git
  integration must actually be connected; a configuration file is not a connection.
- Vercel [Node versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions):
  root `package.json` engines can override the dashboard major version.
