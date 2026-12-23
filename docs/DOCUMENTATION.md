# Python Project Blueprint – Documentation

This document explains how the Python Project Blueprint is built, why it is built that way and how to adapt it to your project. For the setup sequence, follow the [Checklist](CHECKLIST.md).

The blueprint is a starting point for Python applications and packages. It ships packaging, configuration, structured logging, tests, quality tools, security checks, a container setup and GitHub automation, all configured and working together. Application architecture and infrastructure are left to you.

> [!NOTE]
> This file documents the template. The bootstrap workflow replaces it with `docs/PROJECT_DOCUMENTATION.md`, a skeleton for your own project documentation.

## Table of Contents

1. [Overview](#1-overview)
2. [Repository Layout and Naming](#2-repository-layout-and-naming)
3. [Application Core](#3-application-core)
4. [Quality and Testing](#4-quality-and-testing)
5. [Security](#5-security)
6. [GitHub Automation](#6-github-automation)
7. [Containers](#7-containers)
8. [Packaging and Dependencies](#8-packaging-and-dependencies)
9. [Adapting the Template](#9-adapting-the-template)
10. [Bootstrap Design](#10-bootstrap-design)
11. [Updating from the Template](#11-updating-from-the-template)

---

## 1. Overview

| Area | What the template provides |
|:--|:--|
| **Packaging** | `pyproject.toml` with PEP 621 metadata, PEP 639 license fields and PEP 735 dependency groups; `src/` layout; setuptools build backend; committed `uv.lock`. |
| **Configuration** | Typed, frozen settings with pydantic-settings, layered from environment variables, an optional dotenv file and an environment-specific TOML file. |
| **Logging** | structlog on top of the standard `logging` module: JSON or console output, optional rotating file logs and masking of sensitive fields. |
| **Quality** | Ruff for linting and formatting, Mypy in strict mode for source and tests, local hooks with prek. |
| **Testing** | pytest in strict mode with branch coverage, a 60% minimum and Codecov reporting. |
| **Security** | Ruff `S` rules, gitleaks (local), TruffleHog, Snyk Open Source and Snyk Code (CI), Dependabot, SHA-pinned actions. |
| **Containers** | Multi-stage Docker build with uv, non-root runtime user, Docker Compose service. |
| **Automation** | Pull-request checks, a cross-platform CI matrix, security scans, a CD workflow with prepared publishing jobs, label synchronization. |
| **Bootstrap** | A one-time workflow that personalizes the repository and removes the template-only files. |
| **Governance** | Issue and pull-request templates, `CODEOWNERS`, label definitions, contributing guide, security policy and code of conduct. |

---

## 2. Repository Layout and Naming

```text
python-project-blueprint/
├── .config/
│   ├── .env.example            # Example environment variables (not loaded)
│   └── config.dev.toml         # Development settings
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── scripts/
│   │   └── bootstrap.py        # Template only
│   ├── workflows/
│   │   ├── bootstrap.yml       # Template only
│   │   ├── cd.yml
│   │   ├── ci.yml
│   │   ├── label-sync.yml
│   │   ├── pr-checks.yml
│   │   └── security.yml
│   ├── CODEOWNERS
│   ├── dependabot.yml
│   ├── labels.yml
│   └── PULL_REQUEST_TEMPLATE.md
├── data/
│   ├── processed/
│   └── raw/
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── docs/
│   ├── CHECKLIST.md            # Template only
│   ├── CODE_OF_CONDUCT.md      # Template only, replaced by PROJECT_CODE_OF_CONDUCT.md
│   ├── CONTRIBUTING.md         # Template only, replaced by PROJECT_CONTRIBUTING.md
│   ├── DOCUMENTATION.md        # Template only, replaced by PROJECT_DOCUMENTATION.md
│   ├── PROJECT_CODE_OF_CONDUCT.md
│   ├── PROJECT_CONTRIBUTING.md
│   ├── PROJECT_DOCUMENTATION.md
│   ├── PROJECT_LICENSE.md
│   ├── PROJECT_README.md
│   ├── PROJECT_SECURITY.md
│   └── SECURITY.md             # Template only, replaced by PROJECT_SECURITY.md
├── notebooks/
├── res/
├── src/
│   └── package_name/
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py
│       │   └── logger.py
│       ├── __init__.py
│       └── main.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_config.py
│   ├── test_logger.py
│   └── test_main.py
├── .dockerignore
├── .gitattributes
├── .gitignore
├── .pre-commit-config.yaml
├── codecov.yml
├── LICENSE.md                  # Template only, replaced by PROJECT_LICENSE.md
├── pyproject.toml
├── README.md                   # Template only, replaced by PROJECT_README.md
└── uv.lock
```

### Supporting directories

- **`data/`** contains `raw/` and `processed/`. Every file in `data/` is ignored by Git; `.gitkeep` files keep the structure. The directory is excluded from the Docker build context.
- **`notebooks/`** is a place for exploration and prototyping. It is excluded from the Docker build context.
- **`res/`** is an optional place for static resources. It is excluded from the Docker build context; move runtime assets into the package if the application needs them in a container.
- **`.log/`** is created locally and ignored by Git. It holds `logs.json` (when file logging is enabled), coverage data and reports in `.log/coverage/`, and the caches of Mypy, pytest and Ruff (`.log/mypy_cache/`, `.log/pytest_cache/`, `.log/ruff_cache/`).

### Naming

The bootstrap derives all names from the repository name. A lowercase, hyphen-separated repository name is recommended.

| Used for | Style | Example |
|:--|:--|:--|
| Repository name | lowercase, hyphen-separated | `my-python-project` |
| Distribution name and console command | lowercase, hyphen-separated | `my-python-project` |
| Python package | lowercase snake_case | `my_python_project` |
| Docker Compose image and container | distribution name with a suffix | `my-python-project-image:local` |

A repository name that does not produce a valid Python identifier (for example one starting with a digit) is rejected by the bootstrap.

---

## 3. Application Core

### Configuration

Configuration lives in `src/package_name/core/config.py` and uses pydantic-settings.

#### Sources and precedence

Settings are combined from these sources, highest priority first:

1. **Init arguments**, for example `Settings(app_name="x")` in tests.
2. **Process environment variables**, from the shell, Docker or the deployment platform.
3. **`.config/.env.<env>`**, if the file exists.
4. **`.config/config.<env>.toml`**, which must exist.
5. **Model defaults** defined in the settings classes.

Nested values use `__` as the delimiter: `DATABASE__HOST=db.local` overrides `[database] host` from the TOML file. Unknown keys inside a section (`[database]`, `[api]`, `[logging]` or variables such as `LOGGING__…`) are rejected with a `ValidationError` at startup, so typos fail loudly. The same applies to unknown top-level keys in the TOML file, including a misspelled section name such as `[databse]`. Validation errors name the field but not the rejected value, so a mistyped secret does not end up in logs or tracebacks.

Unrelated entries in dotenv files and environment variables are ignored, because both may also hold variables for other tools. A misspelled section name there, such as `DATABSE__HOST`, therefore still goes unnoticed.

#### Settings models

`Settings` contains `app_name`, `app_env` and three sections: `database` (`DatabaseSettings`), `api` (`APISettings`) and `logging` (`LoggingSettings`). All models are **frozen**, including the nested sections, so loaded settings cannot be changed at runtime. Credentials such as `database.url` and `api.key` use `SecretStr` and are not shown in `repr()` or logs.

#### Loading settings

```python
from pathlib import Path

from package_name.core.config import Settings

settings = Settings.load()  # APP_ENV / APP_CONFIG_DIR, then defaults
settings = Settings.load(env="staging", config_dir=Path("conf"))
```

`Settings.load(env=None, config_dir=None)` resolves both values **when it is called**, not when the module is imported:

- `env` falls back to `APP_ENV`, then to `dev`. It is normalized to lowercase and must match `[a-z0-9_-]+`, so a value such as `../prod` is rejected with `ConfigurationError`.
- `config_dir` falls back to `APP_CONFIG_DIR`, then to `.config`. Relative paths are resolved against the current working directory.
- If `config.<env>.toml` does not exist, `load()` raises `ConfigurationError` with the expected path instead of silently running on defaults. `.env.<env>` is optional.
- The resolved environment is stored in `settings.app_env`.

Creating `Settings()` directly reads neither file, only init arguments, environment variables and defaults. `load()` passes the selected file paths to the settings sources through class attributes for the duration of the call, so it is not meant to run concurrently from several threads; applications load their settings once at startup.

#### Included files

- **`.config/config.dev.toml`** holds the development settings: `app_name`, `[database]`, `[api]` and `[logging]` with console output.
- **`.config/.env.example`** shows the format for secrets (`API__KEY`, `DATABASE__URL`). It is not loaded; copy it to `.config/.env.dev` for local development. Dotenv files are ignored by Git.

Only the development environment is included. For production, see [Adding a production environment](#adding-a-production-environment).

#### Adding a setting

1. Add the field to the matching model in `config.py` (or a new `BaseModel` section with `model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)`).
2. Add the value to `config.<env>.toml`, or to `.env.<env>` if it is a secret.
3. Add a test in `tests/test_config.py`.

### Logging

Logging lives in `src/package_name/core/logger.py`. It uses structlog together with the standard `logging` module, so logs from third-party libraries are rendered the same way as the application's own logs.

#### Startup sequence

`main()` calls `setup_logging()` first. Without arguments it configures JSON output at `INFO` level, so errors while loading the settings are already logged. After the settings are loaded, `configure_logging(settings.logging, environment=settings.app_env)` configures logging again from the `[logging]` section. Each call replaces the root handlers.

#### Settings

| Key | Default | Meaning |
|:--|:--|:--|
| `level` | `"INFO"` | A standard level name; validated and normalized to uppercase. |
| `json_output` | `true` | `true` renders JSON, `false` renders human-readable console output. |
| `write_to_disk` | `false` | Also writes JSON logs to `<dir>/logs.json`. The console handler stays active. |
| `dir` | `".log"` | Directory for the log file. |
| `max_file_size_mb` | `10` | Size at which `logs.json` is rotated (at least 1). |
| `backup_count` | `3` | Number of rotated files to keep (0 or more). |

`config.dev.toml` sets `json_output = false`. Every key can be overridden with an environment variable, for example `LOGGING__JSON_OUTPUT=true` or `LOGGING__LEVEL=DEBUG`. Logs are written to standard output.

#### Processor pipeline

Every event passes through these processors:

1. **Level filter (`filter_by_level`):** events below the configured level are dropped before any further processing. It runs only for structlog loggers; standard-library records have already passed their level check.
2. **Context and metadata:** context variables, logger name, log level and an ISO 8601 UTC timestamp.
3. **Environment:** adds `_env` with the environment name, fixed when logging is configured.
4. **Standard-library extras:** values passed with `extra=` are added to the event.
5. **Masking:** sensitive values are replaced with `********` (see below).
6. **Formatting:** positional arguments and stack information.

The JSON handlers then format exceptions as a traceback string (`format_exc_info`) and render JSON. The console handler leaves exceptions to `ConsoleRenderer`, which renders its own tracebacks.

#### Console colors

Console output follows structlog's default color rules: no colors if `NO_COLOR` is set, colors if `FORCE_COLOR` is set, otherwise colors only when standard output is a terminal. Piped output, such as in Docker or CI, therefore contains no ANSI escape codes. On Windows, colors require the `colorama` package.

#### Masking sensitive data

A key is sensitive when one of its segments (split on `_`, `-` and `.`, case-insensitive) is `password`, `passwd`, `token`, `secret`, `key`, `apikey`, `auth`, `authorization`, `credential` or `credentials`. `api_key`, `access_token` and `X-Auth-Token` are masked; `monkey` and `author` are not.

Masking also applies to keys inside nested dicts, lists and tuples, for example `headers={"Authorization": ...}`. Nested values are copied, so the caller's objects are never changed. Masking works on key names only: a secret inside a message string or under a harmless key name is not detected, so avoid logging credentials in the first place.

#### Note on reconfiguration

structlog caches a logger the first time it is used (`cache_logger_on_first_use=True`). A logger that has already logged keeps the configuration it saw at that point. In `main()` nothing logs between the two setup calls except a configuration error, so this has no effect on the template; keep it in mind if you add logging before `configure_logging()`.

### Entry point

`src/package_name/main.py` contains `main()`, an example entry point that sets up minimal logging, loads the settings, configures logging from them and logs three startup events. Replace it with your application logic.

Run it with `python -m package_name.main` or through the console command defined in `[project.scripts]` (the distribution name, for example `my-python-project`). Both exit with the return value of `main()`:

- **`0`**: the application finished.
- **`1`**: an error stopped it, logged as one entry. A configuration error gives a short message without a traceback; any other error includes the traceback inside the entry.

`main()` accepts `argv` for your own command-line options; the template does not use it yet.

`package_name.__version__` reads the version of the installed distribution from its metadata and falls back to `"unknown"` if the package is not installed.

---

## 4. Quality and Testing

### Ruff

Ruff lints and formats `src/` and `tests/` with a 120-character line length. The Python target is taken from `requires-python`. Enabled rule sets:

| Code | Rules |
|:--|:--|
| `E`, `W` | pycodestyle errors and warnings |
| `F` | Pyflakes |
| `I` | import sorting (isort) |
| `N` | pep8-naming |
| `UP` | pyupgrade |
| `B` | flake8-bugbear |
| `C4` | flake8-comprehensions |
| `SIM` | flake8-simplify |
| `S` | flake8-bandit (security) |
| `RUF` | Ruff-specific rules |
| `PT` | flake8-pytest-style |

`E501` (line length) is left to the formatter, and `S101` (`assert`) is allowed in `tests/`. `.log/` is excluded in addition to Ruff's default excludes.

### Mypy

Mypy runs in `strict` mode with `warn_unused_configs` and `warn_unreachable` over `src/package_name` and `tests`. Run it with `uv run mypy`; passing a path on the command line would override the configured files.

### pytest and coverage

pytest runs in strict mode (`strict = true`): unknown configuration keys, unregistered markers and duplicate parametrize IDs are errors, and `xfail` tests that unexpectedly pass fail the run. Every run measures branch coverage of `src/` and writes:

- a terminal report with missing lines;
- an HTML report in `.log/coverage/htmlcov/`;
- an XML report at `.log/coverage/coverage.xml`;
- coverage data in `.log/coverage/.coverage`.

A run fails below **60%** total coverage. This limit catches serious breakage and is not a target. Use `--no-cov` to disable coverage, for example when debugging.

### Test suite

- **`conftest.py`** sets `APP_ENV=dev` and `APP_CONFIG_DIR` to the repository's `.config/` for every test, restores the root logger after each test and provides an empty temporary configuration directory.
- **`test_config.py`** covers loading, call-time resolution, environment-name validation, the missing-file error, the source precedence, frozen settings and value validation.
- **`test_logger.py`** covers the environment processor, masking (including nested values), renderers, exception formatting, level filtering, console colors and file rotation.
- **`test_main.py`** checks the startup events, the exit codes and the log entry for configuration and unexpected errors. It also runs the module and the installed console command as separate processes.

### Local hooks with prek

`.pre-commit-config.yaml` defines the hooks; prek runs them and is installed with the development dependencies. Activate them once per clone:

```bash
uv run prek install
```

| Hook | Purpose |
|:--|:--|
| `pre-commit-hooks` | Trailing whitespace, end of file, YAML and TOML syntax, large files, shebangs on executables |
| `ruff-check` (`--fix`) and `ruff-format` | Linting with automatic fixes, then formatting |
| `gitleaks` | Blocks commits that contain secrets |
| `actionlint` | Validates GitHub Actions workflow files |

The configuration is compatible with pre-commit. Dependabot keeps the hook versions up to date. Mypy and pytest are not run as hooks; they run in the pull-request checks.

### Codecov

`codecov.yml` sets the project coverage status to the same 60% limit, makes patch coverage informational and configures the pull-request comment. Coverage is uploaded from the pull-request checks and from the Ubuntu / Python 3.14 run of the CI matrix. It requires the Codecov GitHub app and the `CODECOV_TOKEN` secret.

---

## 5. Security

### Tools

| Concern | Tool | Where | Fails on |
|:--|:--|:--|:--|
| Insecure code patterns | Ruff `S` rules | Local hooks, pull-request checks | Any finding |
| Secrets in commits | gitleaks | Local hooks | Any finding |
| Secrets in the repository | TruffleHog | `security.yml` | Verified secrets |
| Vulnerable dependencies | Snyk Open Source | `security.yml` | High and critical findings |
| Deeper code analysis | Snyk Code | `security.yml` | Medium and high findings |
| Outdated dependencies | Dependabot | `dependabot.yml` | – (opens pull requests) |

**gitleaks** scans staged changes before each commit. For a known false positive, add a `gitleaks:allow` comment to the line, or add the finding's fingerprint to a `.gitleaksignore` file.

**TruffleHog** scans the pull-request changes on pull requests and the full Git history on the weekly schedule and on manual runs. It reports only secrets it could verify as live (`--results=verified`). The action is pinned; the scanner image it runs is the latest release.

**Snyk** runs two scans. Snyk Open Source checks the third-party dependencies: the locked versions are exported from `uv.lock` with `uv export --locked` and installed with pip, so Snyk checks exactly the versions CI and Docker install (Snyk's native `uv.lock` support is not generally available). Snyk Code analyzes the source code. Each scan fails the job above its threshold, and scanner or authentication errors fail it as well. Both SARIF reports are always uploaded as a workflow artifact. Uploading them to GitHub's Security tab is prepared in `security.yml` but commented out.

Snyk needs the `SNYK_TOKEN` and `SNYK_ORG_ID` secrets, and Codecov needs `CODECOV_TOKEN`. Add them as **Actions** and as **Dependabot** secrets: pull requests opened by Dependabot only receive Dependabot secrets.

### Supply-chain policy

- **Actions** are pinned to full commit SHAs with the release as a comment (`@<sha> # v7.0.1`). Dependabot updates the SHA and the comment together; GitHub Actions updates are grouped into one pull request per week.
- **Hooks** are pinned by tag in `.pre-commit-config.yaml` and updated by Dependabot.
- **Docker images** are pinned by tag (uv version, Python version and Debian release) and by digest, so every build uses the same image. Dependabot updates tag and digest together, for both images in one group.
- **Python dependencies** are locked in `uv.lock`; Dependabot updates `pyproject.toml` and `uv.lock`.
- **uv** has a minimum version, set with `[tool.uv] required-version = ">=0.13.7"` in `pyproject.toml`. An older local uv stops with a clear message. In CI, `setup-uv` installs the newest uv release that satisfies it.
- **Manual pins:** Dependabot does not update the Snyk CLI version (`snyk-version` in `security.yml`).

### Workflow hardening

- Workflows grant `contents: read` by default. Additional permissions are declared only where they are needed: the pull-request labeler job (`issues` and `pull-requests: write`), label synchronization (`issues: write`), the CD artifact download (`actions: read`) and the bootstrap (`contents: write` to push its branch).
- `actions/checkout` runs with `persist-credentials: false` in all workflows except the bootstrap, which needs the token to push its branch.
- Untrusted values such as workflow inputs and the repository description reach scripts through environment variables, not through `${{ }}` expressions inside `run:` blocks.

GitHub's own secret scanning, push protection, Dependabot alerts and CodeQL default setup complement these tools and are free for public repositories (see the [Checklist](CHECKLIST.md)).

---

## 6. GitHub Automation

The default branching model is GitHub Flow with `main` as the target branch. Commented branch filters in `pr-checks.yml`, `ci.yml` and `security.yml` prepare Git Flow.

| Workflow | Trigger | Purpose |
|:--|:--|:--|
| `pr-checks.yml` | Pull requests to `main` | Title, description, lint, types, tests, coverage, repository hygiene, labels |
| `ci.yml` | Pushes to `main`, manual | Version check, full test matrix, distribution and Docker builds, smoke tests |
| `cd.yml` | Successful CI run on `main` | Downloads and verifies the distribution; prepared publishing jobs |
| `security.yml` | Pull requests to `main`, Mondays 00:00 UTC, manual | Snyk and TruffleHog scans |
| `label-sync.yml` | Changes to `.github/labels.yml` on `main`, manual | Synchronizes repository labels |
| `bootstrap.yml` | Manual, once (template only) | Personalizes the repository |

The lint, type-check, test and build jobs use `astral-sh/setup-uv`, which also provides the Python version, and `uv sync --locked`, which fails if `uv.lock` is out of date. Two jobs use pip on purpose: the Snyk scan installs the dependencies exported from `uv.lock`, and the wheel smoke test installs the built wheel the way a user would. Every workflow that sets up Python defines the primary version once as `PYTHON_VERSION: "3.14"`.

### Pull-request checks

`pr-checks.yml` runs on opened, updated, reopened, edited and ready-for-review pull requests:

- **Title:** must follow Conventional Commits with one of `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`; a scope such as `feat(api):` is allowed.
- **Description:** must be at least 50 characters long. Only the length is checked, so an unedited pull-request template also passes.
- **Lint and format:** `ruff check` and `ruff format --check` on `src/` and `tests/`.
- **Types:** `mypy` over the configured files.
- **Tests:** `pytest` with coverage on Python 3.14; uploads the coverage report as an artifact and to Codecov.
- **Merge conflicts:** fails on conflict markers in tracked files outside `.github/`.
- **File size:** fails on files larger than 10 MB.
- **Summary:** a single job that fails if any of the above failed or was cancelled, suitable as a required status check.
- **Labeler:** adds a label based on the title prefix. It is the only job with write permissions, and its failure does not fail the workflow.

| Title prefix | Label |
|:--|:--|
| `feat:` | `feature` |
| `fix:` | `bug` |
| `docs:` | `documentation` |
| `style:`, `perf:`, `test:`, `build:`, `chore:` | `enhancement` |
| `refactor:` | `refactor` |
| `ci:` | `ci` |

### CI

`ci.yml` runs on every push to `main` and on manual dispatch:

1. **Version check:** reads `version` from `pyproject.toml` and fails if it is missing or if the tag `v<version>` already exists. Once release tags exist, every push to `main` needs a new version.
2. **Test matrix:** Ubuntu and Windows with Python 3.14 and 3.15. The Ubuntu / Python 3.14 run uploads coverage.
3. **Distribution:** builds the sdist and wheel with `uv build` and uploads them as an artifact named after the commit.
4. **Docker:** builds the image and runs its default command as a smoke test.
5. **Wheel smoke test:** installs the wheel with pip in a clean job, imports the package and runs its console command.

### CD

`cd.yml` starts when CI completes on `main` and continues only if that run succeeded. It downloads the distribution artifact of exactly that CI run and checks that it is not empty.

Three publishing jobs are prepared as comments:

- **Docker image** to GitHub Container Registry for `linux/amd64` and `linux/arm64` (QEMU and Buildx), tagged `latest` and with the project version.
- **TestPyPI** with trusted publishing (`id-token: write`) in a `testpypi` environment.
- **GitHub Release** with the distribution files, tagged `v<version>` on the commit CI tested, with generated release notes.

See [Enabling publishing](#enabling-publishing) before uncommenting them.

### Security

See [Security](#5-security). The workflow runs on pull requests to `main`, every Monday at 00:00 UTC and on manual dispatch.

### Label synchronization

`label-sync.yml` applies `.github/labels.yml` to the repository when that file changes on `main` or when started manually. Labels that are not in the file are removed, so add custom labels to `labels.yml`. The file already contains GitHub's default labels and the labels used by Dependabot and the PR labeler.

### Dependabot

`.github/dependabot.yml` checks weekly (Mondays, 09:00 UTC):

| Ecosystem | Scope | Grouping |
|:--|:--|:--|
| `uv` | `pyproject.toml` and `uv.lock` | One pull request for all Python dependencies, assigned to the repository owner |
| `github-actions` | Workflow files | One pull request for all actions |
| `pre-commit` | `.pre-commit-config.yaml` | One pull request for all hooks |
| `docker` | `docker/Dockerfile` | One pull request for all images |

Review requests come from `CODEOWNERS`.

### Governance files

- **`.github/ISSUE_TEMPLATE/`** provides bug-report and feature-request templates.
- **`.github/PULL_REQUEST_TEMPLATE.md`** asks for a description, the change type and testing notes.
- **`.github/CODEOWNERS`** assigns the repository owner as reviewer.
- **`docs/CONTRIBUTING.md`**, **`docs/SECURITY.md`** and **`docs/CODE_OF_CONDUCT.md`** describe the template itself. The bootstrap replaces them with their `docs/PROJECT_*.md` versions, personalized for your project.

---

## 7. Containers

### Dockerfile

`docker/Dockerfile` follows uv's recommended multi-stage pattern:

- **Builder** (`ghcr.io/astral-sh/uv` with a pinned uv version, Python 3.15 and Debian trixie, pinned by digest): installs the dependencies first and the project second, both with `uv sync --locked`, so the image contains exactly the versions from `uv.lock`. Development dependencies are excluded, bytecode is compiled and the uv cache is mounted for faster rebuilds.
- **Runtime** (`python:3.15-slim-trixie`, pinned by digest): copies only the virtual environment, which contains the installed package, and `.config/` from the builder, puts the virtual environment on `PATH` and runs the console command as the non-root user `nonroot` (UID and GID 999). Both belong to `root` and are read-only for `nonroot`; only `/app/.log` and `/app/data` are writable.

### Writable directories

The running application cannot change its own code or installed packages. Data it writes goes into two dedicated directories owned by `nonroot`:

- **`/app/.log`** for file logs when `write_to_disk` is enabled. In containers, standard output is usually the better log target; file logging is optional.
- **`/app/data`** for application data, for example an SQLite database with `DATABASE__URL=sqlite:////app/data/app.db`. Docker Compose mounts the named volume `app-data` there, so the data survives container restarts. A named volume takes over the directory's `nonroot` ownership; a bind mount needs a host directory writable for UID 999.

The image also runs with a read-only root filesystem (`docker run --read-only`) when both directories are mounted as volumes or as `tmpfs` owned by the runtime user (`--tmpfs /app/.log:uid=999,gid=999`).

The environment is set with a build argument:

```dockerfile
ARG APP_ENV=dev
ENV APP_ENV=$APP_ENV
```

The image defaults to `dev`, matching the only configuration file shipped. Pass `--build-arg APP_ENV=prod` or set `APP_ENV` at runtime to use another environment; the matching `config.<env>.toml` must be in the image.

### Docker Compose

`docker/docker-compose.yml` defines one `app` service that builds from the repository root with `docker/Dockerfile`, sets `APP_ENV: dev` and mounts the named volume `app-data` on `/app/data`. It is a starting point; add databases or other services as your project needs them.

### Build context

`.dockerignore` excludes everything the image does not need, so the build context contains `pyproject.toml`, `uv.lock`, `README.md`, `LICENSE.md`, `src/` and the `config.*.toml` files. It lists exclusions, so a new top-level directory such as `scripts/` is sent to the build unless you add it. Dotenv files are always excluded, so secrets must be provided as runtime environment variables.

---

## 8. Packaging and Dependencies

### pyproject.toml

- **`[project]`:** distribution name, version, description, `requires-python = ">=3.14"`, the SPDX license expression `MIT` with `license-files`, authors, classifiers, URLs and the runtime dependencies `pydantic`, `pydantic-settings` and `structlog`.
- **`[project.scripts]`:** maps the console command to `package_name.main:main`.
- **`[dependency-groups]`:** `test` (`pytest`, `pytest-cov`), `quality` (`prek`, `ruff`, `mypy`) and `dev`, which includes both.
- **Build backend:** setuptools 77 or newer (required for PEP 639 license metadata), discovering packages under `src/` with namespace packages disabled.
- **Tool configuration:** pytest, coverage, Ruff and Mypy, described in [Quality and Testing](#4-quality-and-testing).
- **`[tool.uv] required-version`:** the minimum uv version the project accepts, read by uv and by `setup-uv` in CI. pip and Poetry ignore it.
- **`[tool.blueprint]`:** the template state the project is based on: `template-version` and, once updated, `template-commit`. See [Updating from the Template](#11-updating-from-the-template). Package managers ignore this table.

The minimum versions in `pyproject.toml` match the versions in `uv.lock`, so installations with pip or Poetry get at least the versions the template was tested with.

### Package managers

uv is the reference: CI, Docker and the committed `uv.lock` use it. pip and Poetry install the project from the same standard metadata but resolve dependencies themselves.

```bash
uv sync                          # uv (reference), reads uv.lock
pip install -e . --group dev     # pip 25.1 or newer, inside a virtual environment
poetry install                   # Poetry 2.3 or newer
```

The bootstrap updates `uv.lock` for the project name and version and keeps the locked dependency versions. Afterwards the lock file belongs to the project: add dependencies with `uv add`, or edit `pyproject.toml` and run `uv lock`, then commit `uv.lock`.

### Versioning

The version in `pyproject.toml` is the single source. The CI version check prevents publishing the same version twice: once a `v<version>` tag exists, the next push to `main` must change the version.

---

## 9. Adapting the Template

### Removing Snyk

Delete the `snyk-security-scan` job from `.github/workflows/security.yml` and the `SNYK_TOKEN` / `SNYK_ORG_ID` secrets. TruffleHog keeps running.

### Removing Codecov

Delete `codecov.yml` and the `Upload coverage reports to Codecov` steps in `ci.yml` and `pr-checks.yml`. Coverage is still enforced locally and in CI by the 60% minimum.

### Switching to Git Flow

Uncomment the additional branch filters in `pr-checks.yml`, `ci.yml` and `security.yml`, or delete the commented lines if you stay with GitHub Flow.

### Adding a production environment

1. Create `.config/config.prod.toml` with the same structure as `config.dev.toml`, typically with `json_output = true`. Git and the Docker build context include every `config.*.toml` file, so no further setup is needed.
2. Select it with `APP_ENV=prod`: in `docker/docker-compose.yml`, as `--build-arg APP_ENV=prod` or as a runtime variable.
3. Provide secrets through the platform's environment variables (for example `DATABASE__URL`), not through a dotenv file.

### Enabling publishing

All three jobs in `cd.yml` are commented out; enable only what you need. TestPyPI and the container image can be enabled on their own; the release job depends on both.

- **TestPyPI:** create a pending trusted publisher on TestPyPI for `cd.yml` and the `testpypi` environment, create that environment under **Settings** → **Environments**, and replace the environment URL marked `TODO` with your distribution name.
- **GitHub Container Registry:** the job declares `packages: write` and logs in with `GITHUB_TOKEN`; no secret is needed. Remove `linux/arm64` if you only need one platform.
- **GitHub Release:** the job declares `contents: write`. It needs both other jobs; adjust its `needs` if you enable it alone.

### Changing the Python version

Update every place together:

- `requires-python` and the classifiers in `pyproject.toml`;
- `python_version` in `[tool.mypy]`;
- `PYTHON_VERSION` in the workflows and the `python-version` matrix in `ci.yml`;
- for Python 3.13 or older, `from __future__ import annotations` at the top of `core/logger.py`, which uses a type-checking-only import that relies on the deferred annotations of Python 3.14 (PEP 649);
- both images in `docker/Dockerfile` (builder and runtime must use the same Python version). A new tag also needs its digest: let Dependabot propose it, or look it up with `docker buildx imagetools inspect <image>:<tag>`;
- then run `uv lock` and commit `uv.lock`.

### Changing the license

Edit `LICENSE.md` and the `license` field in `pyproject.toml`.

---

## 10. Bootstrap Design

The bootstrap turns the template into your project in one workflow run, so no manual search-and-replace is needed.

### Workflow

`.github/workflows/bootstrap.yml` is started manually from `main` with a single input, the author and security-contact **email**. The description comes from the repository settings; if it is empty, a default sentence is used. The workflow:

1. refuses to run in the template repository itself, on a branch other than `main`, in an already bootstrapped repository or if a `bootstrap` branch already exists;
2. creates the `bootstrap` branch;
3. runs `.github/scripts/bootstrap.py` with uv's Python;
4. runs `uv lock` for the new project name and version;
5. commits as `github-actions[bot]` and pushes the branch;
6. writes a link for opening the pull request to the job summary.

You open the pull request yourself: pull requests created with `GITHUB_TOKEN` do not trigger other workflows, so the pull-request checks would not run.

### The script

`bootstrap.py` reads the repository, description and email from environment variables and derives the package name (snake_case) and distribution name (hyphenated). It then:

- replaces the placeholders in all text files outside `.git` and `.github/workflows`;
- renames `src/package_name`;
- replaces `README.md`, `LICENSE.md`, `docs/DOCUMENTATION.md`, `docs/CONTRIBUTING.md`, `docs/SECURITY.md` and `docs/CODE_OF_CONDUCT.md` with the `docs/PROJECT_*.md` versions;
- sets the project version to `0.1.0`;
- checks that `pyproject.toml` is valid and that no placeholder is left;
- deletes `bootstrap.yml`, `bootstrap.py` and `CHECKLIST.md`.

| Placeholder | Replaced with |
|:--|:--|
| `[[REPO_NAME]]` | Repository name |
| `[[DESCRIPTION]]` | Repository description (TOML-escaped in `.toml` files) |
| `[[USERNAME]]` | Repository owner |
| `[[EMAIL]]`, `AUTHOR@EXAMPLE.COM` | Email input |
| `[[YEAR]]` | Current year |
| `[[PACKAGE_NAME]]`, `package_name` | Python package name |
| `DISTRIBUTION-NAME`, `blueprint-docker` | Distribution name |

---

## 11. Updating from the Template

A repository created from a GitHub template has no link to it, so template changes are not applied automatically. `[tool.blueprint]` in `pyproject.toml` records which template state your project is based on:

- **`template-version`:** the release you started from or last updated to.
- **`template-commit`:** the template commit you last updated to. It is missing until the first update.

The maintainer's Claude Code skill `/adopt-blueprint` compares these values with the template's `main` and applies the changes. The skill is not part of the template. To update by hand, fetch the template first:

```bash
git remote add blueprint https://github.com/Pymetheus/python-project-blueprint.git
git fetch --no-tags blueprint
```

`--no-tags` keeps the template's version tags out of your project.

Use your `template-commit` as the base. If you have none, find the first commit with your `template-version` (here `0.1.1`) and use the first line of the output:

```bash
git log blueprint/main --reverse --format=%h -G '^template-version = .0.1.1.$' -- pyproject.toml
```

Then show what changed since that base:

```bash
git diff <base> blueprint/main
```

The diff uses the template's names: `src/package_name/` is your package, and the `docs/PROJECT_*.md` files are the source of your README, license and docs. Apply what fits your project. Then set `template-version` to the value in the template's `pyproject.toml` and `template-commit` to the output of `git rev-parse blueprint/main`.
