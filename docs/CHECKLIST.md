# Checklist for using the Python Project Blueprint
Follow this checklist to set up your own Python project with the Python Project Blueprint.

The **Required** steps take a few minutes, plus a one-time setup of the Codecov and Snyk accounts and
their repository secrets (the CI and security workflows need them). The **Optional** steps can be done
later, when your project needs them.

**Legend**
- **USER:** Manual action performed by you.
- **BOOTSTRAP:** Automatically handled by the bootstrap workflow.


## Required

### 1. [Use this template](https://github.com/new?template_name=python-project-blueprint&template_owner=Pymetheus)
- [ ] **USER:** Click **Use this template** and **Create a new repository**.
- [ ] **USER:** Set the **Repository name** and **Description**, and choose the visibility.

> [!NOTE]
> The bootstrap workflow derives the package and distribution names from the repository name and uses
> the description for the README and `pyproject.toml`. A lowercase, hyphen-separated name such as `my-python-project`
> is recommended. See [Bootstrap workflow](#bootstrap-workflow) for details.

### 2. GitHub repository secrets
#### Snyk
- [ ] **USER:** Create a [Snyk account](https://app.snyk.io/login) if not already present.
- [ ] **USER:** Add `SNYK_TOKEN` under **Settings** → **Secrets and variables** → **Actions** and again under **Dependabot**. (Found under <https://app.snyk.io/account> → **Auth Token**.)
- [ ] **USER:** Add `SNYK_ORG_ID` under **Settings** → **Secrets and variables** → **Actions** and again under **Dependabot**. (Found under `https://app.snyk.io/org/<your-org>/manage/settings` → **Organization ID**.)

> [!NOTE]
> The security workflow runs Snyk Open Source and Snyk Code. The job fails on high or critical dependency
> vulnerabilities, on medium or high code findings and on scanner errors; both SARIF reports are uploaded as an artifact.
> Dependabot pull requests only receive Dependabot secrets, which is why the secrets are added twice.
> To use the template without Snyk, delete the `snyk-security-scan` job in `.github/workflows/security.yml`.

#### Codecov
- [ ] **USER:** Create a [Codecov account](https://app.codecov.io/login) if not already present.
- [ ] **USER:** Add `CODECOV_TOKEN` under **Settings** → **Secrets and variables** → **Actions** and again under **Dependabot**. (Found under `https://app.codecov.io/gh/<your-org>/<your-repo>/new` → **Step 3: add token**.)
- [ ] **USER:** Install the Codecov app on your GitHub account or organization and give it access to the repository (**Only select repositories**).

> [!NOTE]
> To use the template without Codecov, delete `codecov.yml` and the `Upload coverage reports to Codecov`
> steps in `.github/workflows/ci.yml` and `.github/workflows/pr-checks.yml`. The 60% coverage minimum is still enforced by pytest.

### 3. Bootstrap your project
- [ ] **USER:** Optionally adjust `docs/PROJECT_README.md` first. The bootstrap replaces `README.md` with it.
- [ ] **USER:** Go to **Actions** → **Bootstrap Template** → **Run workflow**, keep **Use workflow from** on `main`,
  enter your **email** (used as author and security contact) and run the workflow.
- [ ] **USER:** Open the **compare & open pull request** link from the workflow's job summary.
  The title `ci: bootstrap project from template` is prefilled; create the pull request.
- [ ] **USER:** Once all checks have passed, merge the pull request and delete the `bootstrap` branch.
- [ ] **USER:** Check that the CI workflow runs successfully on `main` after the merge.

> [!NOTE]
> The workflow pushes the `bootstrap` branch itself and stops if that branch already exists.
> It does not open the pull request, because pull requests created by a workflow do not trigger the pull-request checks.

### 4. Local installation
After cloning the new repository to your machine, install the project and its development dependencies:

- [ ] **USER:** Install the dependencies with **uv** (reference), **pip** 25.1 or newer, or **Poetry** 2.3 or newer:
  - `uv sync`
  - `pip install -e . --group dev` (inside a virtual environment)
  - `poetry install`
- [ ] **USER:** Activate the Git hooks with `uv run prek install` (or `prek install` in an activated environment).
- [ ] **USER:** Run the application with `uv run python -m <your_package_name>.main`.

> [!NOTE]
> Git must be installed, and the commands must run inside the cloned repository.
> After changing dependencies, run `uv lock` and commit `uv.lock`: CI and Docker install with `uv sync --locked`.

The project is now initialized and ready for development.

> [!NOTE]
> Locally and in Docker, the project runs with `APP_ENV=dev` and `.config/config.dev.toml` by default.

### 5. Configuration
- [ ] **USER:** Copy `.config/.env.example` to `.config/.env.dev` if you need local secrets, and update the values.
- [ ] **USER:** Update the application settings in `.config/config.dev.toml`.
- [ ] **USER:** Update the settings models in `src/<your_package_name>/core/config.py` to match your settings.

> [!NOTE]
> Environment variables override the files, for example `DATABASE__HOST=db.local` or `LOGGING__LEVEL=DEBUG`.
> Dotenv files are ignored by Git and by the Docker build.


## Optional

### Production environment
- [ ] **USER:** Create `.config/config.prod.toml` with the same structure as `config.dev.toml` (typically `json_output = true`).
- [ ] **USER:** Select it with `APP_ENV=prod`: in `docker/docker-compose.yml`, as `--build-arg APP_ENV=prod` or as a runtime variable.
- [ ] **USER:** Provide production secrets through environment variables of your platform, not through a dotenv file.

### Publishing (CD)
The CD workflow downloads and verifies the distribution after every successful CI run on `main`.
Its publishing jobs are commented out in `.github/workflows/cd.yml`; enable only the ones you need.

#### TestPyPI
- [ ] **USER:** Create a [TestPyPI account](https://test.pypi.org/account/register/) if not already present.
- [ ] **USER:** Add a [pending trusted publisher](https://test.pypi.org/manage/account/publishing/) for your repository, the workflow `cd.yml` and the environment `testpypi`.
- [ ] **USER:** Add `testpypi` as a new environment under **Settings** → **Environments**.
- [ ] **USER:** Replace the environment URL marked `TODO` in `.github/workflows/cd.yml` with `https://test.pypi.org/p/<your-distribution-name>`.
- [ ] **USER:** Uncomment the `publish-test-pypi` job.

#### GitHub Container Registry and GitHub Releases
- [ ] **USER:** Uncomment the `publish-docker` job to publish the image for `linux/amd64` and `linux/arm64` (it uses `GITHUB_TOKEN`; no secret needed).
- [ ] **USER:** Uncomment the `github-release` job to create a release with the distribution files. It runs after both publishing jobs; adjust its `needs` if you enable it alone.

> [!NOTE]
> Once release tags exist, every push to `main` needs a new `version` in `pyproject.toml`;
> the CI `verify-version` job fails if `v<version>` already exists as a tag.

### GitHub security features
Free for public repositories. Under **Settings** → **Advanced Security**:
- [ ] **USER:** Enable **Private vulnerability reporting**.
- [ ] **USER:** Enable **Dependency graph**, **Dependabot alerts** and **Dependabot security updates**.
- [ ] **USER:** Enable **Secret Protection** (secret scanning) and **Push protection**.
- [ ] **USER:** Enable the CodeQL **default setup** under **Code scanning**. The template does not include a CodeQL workflow.

### Repository rules
Set branch protections with Repository Rules under **Settings** → **Rules**:
- [ ] **USER:** Adjust the **Bypass list**.
   - [ ] **USER:** Add **Repository admin** to the bypass list with **Exempt** allowance.
   - [ ] **USER:** Add **Dependabot** to the bypass list.
- [ ] **USER:** Tick **Restrict updates**.
- [ ] **USER:** Tick **Restrict deletions**.
- [ ] **USER:** Tick **Require a pull request before merging**.
   - [ ] **USER:** Tick **Require review from Code Owners**.
   - [ ] **USER:** Tick **Require approval of latest reviewable push**.
   - [ ] **USER:** Tick **Require conversation resolution before merging**.
- [ ] **USER:** Tick **Require status checks to pass** and add `PR Checks Summary` as a required check.
   - [ ] **USER:** Tick **Require branches to be up to date before merging**.
- [ ] **USER:** Tick **Block force pushes**.

Set the Actions settings under **Settings** → **Actions** → **General**:
- [ ] **USER:** Tick **Allow all actions and reusable workflows**.
- [ ] **USER:** Tick `Require actions to be pinned to a full-length commit SHA`.
- [ ] **USER:** Tick **Require approval for all external contributors**.
- [ ] **USER:** Under **Workflow permissions**, select **Read repository contents and packages permissions**.

> [!NOTE]
> The template already pins every action to a full-length commit SHA, so the SHA requirement passes as is
> and blocks unpinned actions added later. Restricting the policy to your own actions would also block `actions/checkout`
> and the third-party actions the workflows use.

### Git Flow branching strategy
To switch the branching strategy, uncomment the additional branch filters in:
- [ ] **USER:** `.github/workflows/pr-checks.yml`.
- [ ] **USER:** `.github/workflows/ci.yml`.
- [ ] **USER:** `.github/workflows/security.yml`.

Otherwise, delete the commented-out lines.

### Project documents
- [ ] **USER:** Remove `.gitkeep` from `data/`, `notebooks/` or `res/` once you add real contents to those directories.
- [ ] **USER:** Fill in `docs/DOCUMENTATION.md`, the skeleton the bootstrap created for your project (the `Documentation` URL in `pyproject.toml` points to it).
- [ ] **USER:** Review `docs/SECURITY.md`: adjust the response-time wording and the supported-versions table.
- [ ] **USER:** Update the license in `LICENSE.md` and `pyproject.toml` if you do not want MIT.
- [ ] **USER:** Update the dependencies and `[dependency-groups]` in `pyproject.toml` for your project.


## Bootstrap workflow
The bootstrap workflow (`.github/workflows/bootstrap.yml`) configures, rebrands and initializes your project
from the repository metadata and your email. It cannot run in the template repository itself.

You start it from `main`. It checks that the project has not been bootstrapped yet and that no `bootstrap` branch exists,
creates the `bootstrap` branch and runs `uv run --no-project python .github/scripts/bootstrap.py`.
Afterwards it runs `uv lock`, commits the result as `github-actions[bot]`, pushes the branch and writes a link
for opening the pull request to the job summary. The email and the repository description reach the script only
through environment variables.

The script derives the package name (for example `my_python_project`) and the distribution name (for example `my-python-project`)
from the repository name and stops with a clear error if the name does not produce a valid Python package name.
It skips the files in `.github/workflows/`, because a workflow token cannot change workflow files.
The `[tool.blueprint] template-version` entry in `pyproject.toml` is kept, so the project records the template release it started from.

The workflow automatically updates the following sections:

### Setting up `.config/`
- [x] **BOOTSTRAP:** Update [[REPO_NAME]] in `.config/config.dev.toml`.

### Setting up `.github/`
- [x] **BOOTSTRAP:** Update [[USERNAME]] in `.github/CODEOWNERS` to make the repository owner the code owner.
- [x] **BOOTSTRAP:** Update [[USERNAME]] in `.github/dependabot.yml` to assign Python dependency updates to the repository owner.

> [!NOTE]
> If ownership or assignees differ from the repository owner, update these files manually.
> Review requests come from `CODEOWNERS`. Workflow files are not changed; the TestPyPI URL in `cd.yml` is marked `TODO`
> for you to complete when you enable publishing.

### Setting up `docker/`
- [x] **BOOTSTRAP:** Update [[PACKAGE_NAME]] in `docker/Dockerfile` and `docker/docker-compose.yml`.
- [x] **BOOTSTRAP:** Update `DISTRIBUTION-NAME` in `docker/Dockerfile` to run the correct console command.
- [x] **BOOTSTRAP:** Update `blueprint-docker` in `docker/docker-compose.yml` to name the image and container.

### Setting up `src/`
- [x] **BOOTSTRAP:** Rename the `src/package_name` directory.
- [x] **BOOTSTRAP:** Update `package_name` in `core/config.py`, `core/logger.py` and `main.py`.
- [x] **BOOTSTRAP:** Update `DISTRIBUTION-NAME` in `__init__.py`, so `__version__` reads the installed distribution.

### Setting up `tests/`
- [x] **BOOTSTRAP:** Update `package_name`, `DISTRIBUTION-NAME` and [[REPO_NAME]] in `tests/`.

### Setting up `pyproject.toml`
- [x] **BOOTSTRAP:** Update the `[project]` metadata: name, description (TOML-escaped), author and email.
- [x] **BOOTSTRAP:** Reset `version` to `0.1.0`, so the project starts its own release history.
- [x] **BOOTSTRAP:** Update `[project.urls]` and `[project.scripts]`.
- [x] **BOOTSTRAP:** Update the package path in `files` of `[tool.mypy]`.

### Replacing template files
- [x] **BOOTSTRAP:** Replace `README.md` with `docs/PROJECT_README.md`.
- [x] **BOOTSTRAP:** Replace `LICENSE.md` (the template's own license) with `docs/PROJECT_LICENSE.md`, using [[YEAR]] and [[USERNAME]].
- [x] **BOOTSTRAP:** Replace `docs/DOCUMENTATION.md` (the template documentation) with `docs/PROJECT_DOCUMENTATION.md`.
- [x] **BOOTSTRAP:** Replace `docs/CODE_OF_CONDUCT.md` with `docs/PROJECT_CODE_OF_CONDUCT.md`, using [[EMAIL]] as the contact address.
- [x] **BOOTSTRAP:** Replace `docs/CONTRIBUTING.md` with `docs/PROJECT_CONTRIBUTING.md`, using [[REPO_NAME]], [[USERNAME]] and [[EMAIL]].
- [x] **BOOTSTRAP:** Replace `docs/SECURITY.md` with `docs/PROJECT_SECURITY.md`, using [[REPO_NAME]] and [[EMAIL]].
- [x] **BOOTSTRAP:** Update `uv.lock` for the project name and version with `uv lock`; the dependency versions are kept.

### Deleting bootstrap-only files
- [x] **BOOTSTRAP:** Delete `.github/workflows/bootstrap.yml`.
- [x] **BOOTSTRAP:** Delete `.github/scripts/bootstrap.py`.
- [x] **BOOTSTRAP:** Delete `docs/CHECKLIST.md`.
