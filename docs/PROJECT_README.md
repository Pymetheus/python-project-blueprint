# [[REPO_NAME]]

> [[DESCRIPTION]]

## Table of Contents

- [Overview](#overview)
- [Requirements](#requirements)
- [Getting started](#getting-started)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Usage](#usage)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## Overview

Describe the purpose of this project, the problem it solves and its main capabilities. Replace this guidance with a concise project-specific overview.

## Requirements

- Python 3.14 or newer.
- [uv](https://docs.astral.sh/uv/) (recommended), pip 25.1 or newer, or Poetry 2.3 or newer.

Add any application-specific requirements here.

## Getting started

### Installation

Clone the repository and change into the project directory:

```bash
git clone https://github.com/[[USERNAME]]/[[REPO_NAME]].git
cd [[REPO_NAME]]
```

Create a virtual environment and install the project with its development dependencies.

Using uv (reference; CI and Docker use it):

```bash
uv sync
```

After changing dependencies, run `uv lock` and commit `uv.lock`: CI and Docker install with `uv sync --locked`.

Using pip:

```bash
python -m venv .venv
# Activate the environment using the command appropriate for your shell.
python -m pip install -e . --group dev   # pip 25.1 or newer
```

Using Poetry 2.3 or newer: `poetry install`. pip and Poetry do not read `uv.lock`.

### Configuration

The application reads environment-specific settings from `.config/` by default:

- `config.dev.toml` contains non-secret development settings (console logging). It is used locally and by the Docker image by default.
- `config.<env>.toml` files for further environments, such as `config.prod.toml`, can be added next to it; they are committed and included in the Docker image.
- `.env.<env>` (optional) can contain local secrets and environment-variable overrides.

Copy `.config/.env.example` to `.config/.env.dev` and update its values if your application needs them. Do not commit real credentials.

Set `APP_ENV` (default `dev`) to select another environment and `APP_CONFIG_DIR` to use another directory. Both are read when the settings are loaded. If `config.<env>.toml` does not exist, the application stops with exit code 1 and a log line that names the expected path.
Environment variables override the files, for example `DATABASE__HOST=db.local` or `LOGGING__LEVEL=DEBUG`.

### Usage

Run the application as a Python module:

```bash
uv run python -m package_name.main
```

The package also exposes the installed console command:

```bash
DISTRIBUTION-NAME
```

Replace the example behavior in `src/package_name/main.py` with your application's entry-point logic.

## Roadmap

Outline planned features, improvements or releases. Use checkboxes to track progress where useful.

- [ ] Add project-specific roadmap item.
- [ ] Add project-specific roadmap item.

## Contributing

Contributions are welcome. Please open an issue to discuss substantial changes or submit a pull request.

For details, see [the contributing guide](docs/CONTRIBUTING.md). Project documentation lives in [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md).

## License

This project is licensed under the terms in [LICENSE.md](LICENSE.md). Review that file for the applicable permissions and conditions.
