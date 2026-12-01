<div align="center">

# Python Project Blueprint

[![CI][ci-badge]](https://github.com/Pymetheus/python-project-blueprint/actions/workflows/ci.yml)
[![Security][security-badge]](https://github.com/Pymetheus/python-project-blueprint/actions/workflows/security.yml)
[![Codecov][codecov-badge]](https://codecov.io/github/Pymetheus/python-project-blueprint)
[![Python Version][python-badge]](https://www.python.org/)
[![License][license-badge]](LICENSE.md)
[![Template][use-template-badge]](https://github.com/new?template_name=python-project-blueprint&template_owner=Pymetheus)

</div>

[ci-badge]: https://github.com/Pymetheus/python-project-blueprint/actions/workflows/ci.yml/badge.svg
[security-badge]: https://github.com/Pymetheus/python-project-blueprint/actions/workflows/security.yml/badge.svg
[codecov-badge]: https://codecov.io/github/Pymetheus/python-project-blueprint/graph/badge.svg?token=Y4K5R5F457
[python-badge]: https://img.shields.io/badge/python-3.14%2B-blue?color=4180b1
[license-badge]: https://img.shields.io/github/license/Pymetheus/python-project-blueprint?color=4180b1
[use-template-badge]: https://img.shields.io/badge/Use%20this%20template-006222


A **production-oriented starting point for Python projects**, with the setup work already done.

The **Python Project Blueprint** gives new applications and packages a working foundation from the first commit:
typed configuration, structured logging, tests with enforced coverage, strict linting and type checking, security scanning,
a container build and GitHub automation, all configured and working together.
A one-time bootstrap workflow personalizes the repository for you, so you can start on your actual product right away.

**Tooling:** uv · Ruff · Mypy · pytest · Codecov · prek · gitleaks · actionlint · TruffleHog · Snyk · Dependabot · Docker

---

## What's Included

- **Packaging and dependencies**
  - `pyproject.toml` as the single place for metadata, dependency groups and tool configuration
  - `src/` layout, setuptools build backend and a committed `uv.lock` for reproducible installs
  - Built for uv, also installable with pip and Poetry

- **Configuration**
  - Typed, frozen settings with pydantic-settings
  - Layered sources: environment variables over `.env.<env>` over `config.<env>.toml` over defaults
  - `APP_ENV` selects the environment when the settings are loaded; a missing configuration file fails with a clear error

- **Structured logging**
  - structlog integrated with standard logging, so library logs look the same as your own
  - JSON output for machines, readable console output for development, colors only on a terminal
  - Optional rotating file logs and automatic masking of sensitive fields, including nested values

- **Quality and testing**
  - Ruff for linting and formatting, Mypy in strict mode for source and tests
  - pytest in strict mode with branch coverage and an 80% minimum
  - Coverage reports and pull-request comments with Codecov

- **Security**
  - Local hooks block insecure code patterns (Ruff `S` rules) and committed secrets (gitleaks)
  - TruffleHog scans pull requests and the full history for verified secrets
  - Snyk fails the security scan on high or critical dependency vulnerabilities and on medium or high code findings
  - GitHub Actions pinned to commit SHAs; Dependabot keeps actions, hooks, Docker images and Python dependencies current

- **Containers**
  - Multi-stage `Dockerfile` following uv's recommended pattern, with locked dependencies and a non-root user
  - Minimal Docker Compose service to extend with your own services

- **GitHub automation**
  - Pull-request checks for titles, descriptions, lint, types, tests, merge conflicts and file sizes
  - CI on Ubuntu and Windows with Python 3.14 and 3.15, plus distribution and Docker smoke tests
  - Weekly and pull-request security scans
  - CD workflow with prepared jobs for GitHub Container Registry, TestPyPI and GitHub Releases

- **Governance**
  - Issue and pull-request templates, `CODEOWNERS` and synchronized labels
  - Contributing guide, security policy and code of conduct, personalized for your project


## Requirements and Trade-offs

The blueprint makes deliberate choices. Check that they fit your project:

- **Python 3.14 or newer.** The CI matrix also tests 3.15.
- **GitHub-centric.** Automation is built on GitHub Actions and Dependabot.
- **Codecov and Snyk are enabled by default.** Both need an account and repository secrets. Either can be removed; the [documentation](docs/DOCUMENTATION.md#9-adapting-the-template) lists the steps.
- **Publishing is prepared, not active.** The CD jobs for container images, TestPyPI and releases are commented out until you configure them.
- **A foundation, not a framework.** It provides the development setup and a small example entry point; application architecture, services and infrastructure are yours to design.


## Project Structure

```text
python-project-blueprint/
├── .config/             # Environment-specific settings and a dotenv example
├── .github/             # Workflows, bootstrap script, templates, labels, Dependabot
├── data/                # Local raw and processed data (ignored by Git)
├── docker/              # Dockerfile and Docker Compose configuration
├── docs/                # Checklist, documentation, policies and project templates
├── notebooks/           # Exploratory notebooks
├── res/                 # Optional static resources
├── src/
│   └── package_name/    # Importable Python package
│       ├── core/        # Configuration and logging
│       ├── __init__.py
│       └── main.py
├── tests/               # pytest suite
├── .dockerignore
├── .gitignore
├── .pre-commit-config.yaml
├── codecov.yml
├── LICENSE.md
├── pyproject.toml
└── uv.lock              # Locked dependency versions
```


## Quick Start

### How it works

1. **[Use this template](https://github.com/new?template_name=python-project-blueprint&template_owner=Pymetheus)** to create your repository.
2. **Add the Codecov and Snyk secrets** to the repository settings.
3. **Run the Bootstrap Template workflow** from the Actions tab and enter your email.
4. **Open and merge the bootstrap pull request** once its checks pass.

The bootstrap workflow takes care of the personalization:

- derives the package and distribution names from your repository name and renames the package;
- fills in the repository owner, your email, the repository name and description across the project;
- replaces this README, the license, the documentation, the contributing guide, the security policy and the code of conduct with project versions;
- resets the version to `0.1.0` and updates `uv.lock`;
- removes the template-only files, including itself.

The [Checklist](docs/CHECKLIST.md) walks you through every step, including optional ones such as publishing and repository rules.

> [!NOTE]
> The [example project](https://github.com/Pymetheus/python-project-blueprint-example) shows a repository generated from this template.

### Install and run

Clone your repository and install the project with its development dependencies:

```bash
# with uv (reference)
uv sync

# with pip >= 25.1, inside a virtual environment
pip install -e . --group dev

# with Poetry >= 2.3
poetry install
```

> [!NOTE]
> uv is the reference package manager: CI and Docker use it.

Activate the local Git hooks:

```bash
uv run prek install
```

Run the application:

```bash
uv run python -m package_name.main
```

> [!NOTE]
> Locally and in Docker, the project runs with `APP_ENV=dev` and `.config/config.dev.toml` by default. The [documentation](docs/DOCUMENTATION.md#adding-a-production-environment) shows how to add a production environment.


## Documentation

### [Checklist](docs/CHECKLIST.md)

Step-by-step onboarding: creating the repository, adding the secrets, running the bootstrap and the optional extras. This is the recommended starting point.

### [Documentation](docs/DOCUMENTATION.md)

How the template is built and why: configuration, logging, quality tools, security, automation, containers, packaging and how to adapt each part.


## Contributing

Contributions are welcome.

- For questions and general ideas, use [GitHub Discussions](https://github.com/Pymetheus/python-project-blueprint/discussions).
- For bugs or concrete changes, open an [issue](https://github.com/Pymetheus/python-project-blueprint/issues) or [pull request](https://github.com/Pymetheus/python-project-blueprint/pulls).
- See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for contribution guidance.


## License

The template itself is licensed under the MIT License, see [LICENSE.md](LICENSE.md).
Projects generated with the bootstrap workflow receive their own MIT license for the repository owner (`docs/PROJECT_LICENSE.md`), which you can change.
