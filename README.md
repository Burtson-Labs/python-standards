<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cdn.burtson.ai/logos/burtson-labs-logo-alt.png" />
    <source media="(prefers-color-scheme: light)" srcset="https://cdn.burtson.ai/logos/burtson-labs-logo.png" />
    <img src="https://cdn.burtson.ai/logos/burtson-labs-logo-alt.png" alt="Burtson Labs" width="220" />
  </picture>

  # Python Standards

  **Python for AI and ML workers, held to the same bar as everything else.**

  uv lockfiles, ruff, strict mypy, safe FastAPI defaults, and containers that run without root or compilers.

  [![CI](https://github.com/Burtson-Labs/python-standards/actions/workflows/ci.yml/badge.svg)](https://github.com/Burtson-Labs/python-standards/actions/workflows/ci.yml)
  [![License](https://img.shields.io/badge/license-MIT-a60ee5)](LICENSE)
  [![uv](https://img.shields.io/badge/uv-locked-DE5FE9?logo=astral)](https://docs.astral.sh/uv/)
  [![ruff](https://img.shields.io/badge/ruff-lint%20%2B%20format-D7FF64?logo=ruff&logoColor=111)](https://docs.astral.sh/ruff/)

  **<img src="https://icons.burtson.ai/svg-accent/hand-heart.svg" align="absmiddle" alt=""> Open standards, courtesy of [Burtson Labs](https://burtson.ai).**
</div>

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/sparkles.svg"/><img src="https://icons.burtson.ai/svg-black/sparkles.svg" align="center" alt=""/></picture> Where Python fits

Burtson Labs uses Python for **AI and ML jobs and workers**: inference and training services, speech, image and document pipelines, evaluation harnesses and scripts. Core APIs are .NET or TypeScript; desktop and endpoint software is Rust.

A Python worker usually sits behind an API that has already authenticated the user, but it still verifies every token itself, bounds every input, and runs as an unprivileged, read-only container.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/package-build.svg"/><img src="https://icons.burtson.ai/svg-black/package-build.svg" align="center" alt=""/></picture> Copy the templates

| File | Purpose |
|---|---|
| [`templates/pyproject.toml`](templates/pyproject.toml) | Project metadata, dev group, ruff, mypy, pytest and coverage settings. |
| [`templates/.python-version`](templates/.python-version) | The interpreter version uv installs everywhere. |
| [`templates/Dockerfile`](templates/Dockerfile) | Two-stage, digest-pinned, non-root image with no build tools at runtime. |
| [`example/`](example) | A small FastAPI worker that passes the whole gate. |

CI is one reusable workflow:

```yaml
jobs:
  python:
    uses: Burtson-Labs/actions/.github/workflows/python-ci.yaml@main
    with:
      working_directory: services/acme-worker
      coverage_fail_under: '80'
```

It runs `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy`, `pytest` with coverage, `pip-audit` over the hashed runtime dependency set, and the license policy over a runtime-only environment.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/gauge.svg"/><img src="https://icons.burtson.ai/svg-black/gauge.svg" align="center" alt=""/></picture> Python version and uv

- **Pin the interpreter** in `.python-version` (3.12 or 3.13; new projects start on the newest minor their ML stack supports). The Dockerfile base image uses the same minor version; `requires-python` in `pyproject.toml` allows only that minor (for example `>=3.12,<3.13`).
- **uv manages environments and the lock file.** Direct dependencies go in `pyproject.toml` with a lower bound; `uv.lock` pins every package with hashes and is committed.
- `uv sync --locked` in CI and in the image build: it fails when the lock file and `pyproject.toml` disagree.
- Development tools (ruff, mypy, pytest) live in `[dependency-groups] dev`, so their versions are locked too.
- GPU wheels come from an explicit index (`[[tool.uv.index]]` with `explicit = true`, mapped in `[tool.uv.sources]`), never from a global `--extra-index-url` that could shadow a PyPI name.
- Upgrade on purpose: `uv lock --upgrade-package <name>` in its own pull request.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/scan-search.svg"/><img src="https://icons.burtson.ai/svg-black/scan-search.svg" align="center" alt=""/></picture> Lint, format, types

- **ruff** formats (`ruff format`, 100 columns, LF) and lints. The template enables pycodestyle, pyflakes, isort, naming, pyupgrade, bugbear, **bandit security rules (`S`)**, async blocking calls, pytest style, pathlib, logging hygiene and **no `print`**.
- **Banned APIs**: `jwt.decode` outside the one auth helper, and `pickle` (never unpickle untrusted data; use JSON or safetensors).
- **mypy strict** on all code. A legacy module that cannot be made strict yet is listed under `[[tool.mypy.overrides]]` with `ignore_errors = true`; that list only shrinks, and new modules are never added to it.
- Suppressions name the rule and the reason: `# noqa: S603 - argv is a fixed list` or `# type: ignore[arg-type]  # upstream stub is wrong`.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/blocks.svg"/><img src="https://icons.burtson.ai/svg-black/blocks.svg" align="center" alt=""/></picture> Project layout

```
acme-worker/
  pyproject.toml      metadata, dependencies, tool settings
  uv.lock             committed
  .python-version
  app/                the service package (or src/acme_worker/ for a library)
    main.py           FastAPI app, routes only
    auth.py           the one token verifier
    settings.py       configuration from the environment, validated
  tests/
  Dockerfile
```

- Configuration comes from environment variables, parsed once at startup into a typed object (`pydantic-settings` or a dataclass). A missing required setting fails startup, not the first request.
- No module-level side effects beyond defining things: models load in a startup hook or lazily, not at import.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/terminal.svg"/><img src="https://icons.burtson.ai/svg-black/terminal.svg" align="center" alt=""/></picture> FastAPI services

- **Typed requests and responses.** Every body is a pydantic model with bounds: `Field(max_length=...)`, `ge`/`le`, enums instead of free strings. Return a response model, not a raw dict.
- **Size limits.** Reject bodies over the service's limit before reading them (`Content-Length` check plus a streaming cap for chunked uploads), and limit uploaded file size, page count, audio duration and image dimensions explicitly.
- **Timeouts everywhere.** Every outbound call sets one (`httpx.Client(timeout=httpx.Timeout(10.0, connect=3.0))`); `requests` calls without `timeout=` are a lint failure (`S113`). Long jobs run in a worker with a deadline, not inside a request.
- **Blocking work off the event loop.** CPU-bound or synchronous model calls run in `def` endpoints or a thread/process pool, never inside `async def`.
- **Health endpoints** (`/healthz` for liveness, `/readyz` once models are loaded) need no auth and do no heavy work.
- Errors return a short `detail`; stack traces and internal paths never reach the client.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/key.svg"/><img src="https://icons.burtson.ai/svg-black/key.svg" align="center" alt=""/></picture> Authentication

- Every request is authenticated by the service itself, even behind a gateway.
- Verify JWTs through **one helper** ([`example/app/auth.py`](example/app/auth.py)). It always checks **signature, `exp`, `aud` and `iss`**, requires `exp`/`iat`/`sub`, and pins the accepted algorithms. Never pass `verify_signature=False` or `verify_exp=False`, and never accept `alg: none`.
- Prefer **asymmetric tokens (ES256)** verified against the issuer's JWKS (`jwt.PyJWKClient` with key caching). Shared-secret HS256 remains only where an issuer has not moved yet, behind the same helper, so the switch is configuration.
- Service-to-service calls use short-lived, scoped tokens, not a user's session token and not long-lived API keys in code.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/scroll-text.svg"/><img src="https://icons.burtson.ai/svg-black/scroll-text.svg" align="center" alt=""/></picture> Logging and secrets

- Use `logging` with a JSON formatter in services (one event per line, fields in `extra=`), never `print`. Log calls use `%`-style or `extra`, not f-strings (`G004`), so arguments are not formatted for disabled levels.
- **Never log secrets**: tokens, keys, passwords, cookies, `Authorization` headers, presigned URLs, full prompts or documents a customer sent. Log sizes, ids and hashes instead.
- Secrets arrive through environment variables or mounted files from the platform's secret store, never in the image, the repository or a command line. Wrap them in `pydantic.SecretStr` so `repr` prints `**********`.
- Temporary files that hold customer data are created with `tempfile` (mode `0600`) and deleted in a `finally` block.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/list-checks.svg"/><img src="https://icons.burtson.ai/svg-black/list-checks.svg" align="center" alt=""/></picture> Dependencies

- **Vulnerabilities**: `pip-audit` over the hashed runtime set exported from `uv.lock` runs in CI (`osv-scanner` over `uv.lock` is an acceptable alternative). A finding is fixed by upgrading, or ignored in the caller workflow with the id and a reason.
- **Licenses**: runtime dependencies are checked against the shared policy. **GPL, LGPL, AGPL, SSPL, BUSL, the Elastic License, Commons Clause** and other source-available or commercial terms fail; a reviewed decision goes in `.github/license-exceptions.json` with its reason.
- Model weights are dependencies too: record the license of every model you ship or serve, and keep non-commercial weights out of commercial paths.
- Every new dependency earns its place; prefer the standard library and packages already in the lock file.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/shield-proof.svg"/><img src="https://icons.burtson.ai/svg-black/shield-proof.svg" align="center" alt=""/></picture> Containers

- **Base images are slim and pinned by digest** (`python:3.12-slim-bookworm@sha256:...`, or a CUDA runtime image by digest for GPU work). A bot or a scheduled pull request bumps the digest.
- **Two stages**: build with uv (and compilers, if a wheel needs them); copy only the virtual environment and the app into a runtime stage with no compiler, no uv, no pip cache.
- **Non-root** (`USER 10001`), and the root filesystem **read-only** in the deployment; writable paths (`/tmp`, model caches) are explicit volumes.
- No secrets in build arguments or layers. `.dockerignore` excludes `.venv`, tests, `.git` and local data.
- Models are baked into a separate, versioned image layer or pulled at startup from a pinned revision into a cache volume; never fetched from `main` of a model hub at request time.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/cpu.svg"/><img src="https://icons.burtson.ai/svg-black/cpu.svg" align="center" alt=""/></picture> ML specifics

- **Pin models**: model id plus an immutable revision (commit hash or content digest) in configuration. The same for tokenizers, LoRA adapters and embedding models. Record them in the service's startup log and its health output.
- **Deterministic evaluations**: seed `random`, `numpy` and `torch` (and `torch.use_deterministic_algorithms(True)` where supported) for benchmarks and regression evals; store the seed, model revision and dataset version with the results.
- **GPU limits**: every GPU workload declares its GPU count and memory expectations in the deployment (`nvidia.com/gpu` limits), sets a batch size and context length that fit, and releases GPU memory when idle where the platform shares the device.
- Inputs to models are bounded like any other input: token counts, image sizes, audio length.
- Training and evaluation data that contains customer content follows the same retention and logging rules as production data.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/beaker.svg"/><img src="https://icons.burtson.ai/svg-black/beaker.svg" align="center" alt=""/></picture> Testing

- **pytest**, with tests in `tests/`. Use FastAPI's `TestClient` and dependency overrides instead of patching globals.
- **Critical paths are covered**: authentication (expired, wrong audience, wrong issuer, unsigned and tampered tokens all rejected), input limits, and the core transformation. Set `coverage_fail_under` for the repository and raise it over time.
- Model-dependent tests use a tiny fixture model or a fake behind the same interface; a separate, scheduled job runs the real model.
- Tests never need network access or a GPU unless marked and run in a dedicated job.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/file-text.svg"/><img src="https://icons.burtson.ai/svg-black/file-text.svg" align="center" alt=""/></picture> Pull request checklist

- [ ] `uv sync --locked`, `ruff check`, `ruff format --check`, `mypy` and `pytest` pass.
- [ ] New dependencies are in `pyproject.toml` and `uv.lock`, pass `pip-audit` and the license policy.
- [ ] Every new endpoint has a typed, bounded request model, a size limit and an auth dependency.
- [ ] Every outbound call has a timeout.
- [ ] No secret, token or customer content reaches a log or an error response.
- [ ] Tokens are verified through the shared helper (signature, `exp`, `aud`, `iss`, pinned algorithms).
- [ ] Model ids and revisions are pinned; evals are seeded.
- [ ] The image still builds, runs as non-root and starts with a read-only root filesystem.

---

## <picture><source media="(prefers-color-scheme: dark)" srcset="https://icons.burtson.ai/svg-white/workflow-branch.svg"/><img src="https://icons.burtson.ai/svg-black/workflow-branch.svg" align="center" alt=""/></picture> Contributing

Issues and pull requests are welcome. A new rule should explain the failure it prevents, include an example, and stay useful outside a single repository.

```bash
cd example
uv sync --locked
uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest --cov
```

---

<div align="center">
  <sub>Built in the open by <a href="https://burtson.ai">Burtson Labs</a> · MIT licensed</sub>
</div>
