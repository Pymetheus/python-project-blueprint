"""
Bootstrap the Python Project Blueprint into a standalone project.

Runs once from the bootstrap workflow and deletes itself together with the other bootstrap-only files.
"""

import json
import keyword
import os
import re
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path

BOOTSTRAP_ONLY_PATHS = (
    Path(".github/workflows/bootstrap.yml"),
    Path(".github/scripts/bootstrap.py"),
    Path("docs/CHECKLIST.md"),
)

WORKFLOW_DIRECTORY = Path(".github/workflows")

PROJECT_FILE_TEMPLATES = (
    (Path("docs/PROJECT_README.md"), Path("README.md")),
    (Path("docs/PROJECT_LICENSE.md"), Path("LICENSE.md")),
    (Path("docs/PROJECT_DOCUMENTATION.md"), Path("docs/DOCUMENTATION.md")),
    (Path("docs/PROJECT_CODE_OF_CONDUCT.md"), Path("docs/CODE_OF_CONDUCT.md")),
    (Path("docs/PROJECT_CONTRIBUTING.md"), Path("docs/CONTRIBUTING.md")),
    (Path("docs/PROJECT_SECURITY.md"), Path("docs/SECURITY.md")),
)

INITIAL_PROJECT_VERSION = "0.1.0"

PLACEHOLDER = re.compile(r"\[\[[A-Z_]+]]|DISTRIBUTION-NAME|package_name|blueprint-docker|AUTHOR@EXAMPLE\.COM")


class BootstrapError(Exception):
    """Raised when the template cannot be transformed safely."""


def log(message):
    print(f"[bootstrap] {message}", flush=True)


def get_env(variable):
    """Return a required environment variable set by the bootstrap workflow, stripped of whitespace."""

    value = os.environ.get(variable, "").strip()
    if not value:
        raise BootstrapError(f"{variable} is required.")
    return value


def package_metadata():
    """Read the repository, description and email from the workflow and derive the package names."""

    owner, repository = get_env("GITHUB_REPOSITORY").split("/", 1)

    package = re.sub(r"[^A-Za-z0-9]+", "_", repository).strip("_").lower()
    if not package.isidentifier() or keyword.iskeyword(package):
        raise BootstrapError(f"Repository name {repository!r} produces an invalid Python package name {package!r}.")

    return {
        "owner": owner,
        "repository": repository,
        "description": get_env("BOOTSTRAP_DESCRIPTION"),
        "email": validate_email(get_env("BOOTSTRAP_EMAIL")),
        "year": str(datetime.now(UTC).year),
        "package": package,
        "distribution": re.sub(r"[^A-Za-z0-9]+", "-", repository).strip("-").lower(),
    }


def validate_email(email):
    """Return the email if it has the form name@domain.tld."""

    if not re.fullmatch(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+", email):
        raise BootstrapError(f"Invalid author email address: {email!r}.")
    return email


def escape_description(description, path):
    """Collapse whitespace and escape quotes and backslashes for TOML; other files get plain text."""

    text = " ".join(description.split())
    if path.suffix == ".toml":
        return json.dumps(text, ensure_ascii=False)[1:-1]
    return text


def iter_text_files(root):
    """Yield the UTF-8 text files to rewrite, skipping .git, workflows and bootstrap-only files."""

    for path in root.rglob("*"):
        relative = path.relative_to(root)

        if not path.is_file() or path.is_symlink() or ".git" in relative.parts:
            continue
        if relative in BOOTSTRAP_ONLY_PATHS or relative.is_relative_to(WORKFLOW_DIRECTORY):
            continue

        try:
            path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        yield path


def replace_text(path, metadata):
    """Replace all placeholders in one file and return whether it changed."""

    original = path.read_text(encoding="utf-8")

    replacements = {
        "[[REPO_NAME]]": metadata["repository"],
        "[[DESCRIPTION]]": escape_description(metadata["description"], path),
        "[[PACKAGE_NAME]]": metadata["package"],
        "[[USERNAME]]": metadata["owner"],
        "[[EMAIL]]": metadata["email"],
        "[[YEAR]]": metadata["year"],
        "DISTRIBUTION-NAME": metadata["distribution"],
        "AUTHOR@EXAMPLE.COM": metadata["email"],
        "package_name": metadata["package"],
        "blueprint-docker": metadata["distribution"],
    }

    updated = PLACEHOLDER.sub(lambda match: replacements.get(match.group(), match.group()), original)

    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="")
        return True

    return False


def check_no_placeholders(root):
    """Fail if pyproject.toml is invalid or any placeholder is left in the project."""

    try:
        tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise BootstrapError(f"Invalid pyproject.toml: {exc}") from exc

    for path in iter_text_files(root):
        if PLACEHOLDER.search(path.read_text(encoding="utf-8")):
            raise BootstrapError(f"Unresolved template placeholder in {path.relative_to(root)}.")


def reset_project_version(root):
    """Start the generated project at INITIAL_PROJECT_VERSION instead of the template's release version."""

    pyproject = root / "pyproject.toml"
    original = pyproject.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'^version = "[^"]*"$', f'version = "{INITIAL_PROJECT_VERSION}"', original, count=1, flags=re.MULTILINE
    )
    if count != 1:
        raise BootstrapError("Could not find the [project] version in pyproject.toml.")

    pyproject.write_text(updated, encoding="utf-8", newline="")
    log(f"Set the project version to {INITIAL_PROJECT_VERSION}.")


def bootstrap(root):
    """Turn the template into the project, then delete the bootstrap-only files."""

    metadata = package_metadata()
    log(f"Preparing {metadata['owner']}/{metadata['repository']}.")

    changed = sum(replace_text(path, metadata) for path in iter_text_files(root))
    log(f"Updated {changed} text files.")

    if metadata["package"] != "package_name":
        (root / "src/package_name").rename(root / "src" / metadata["package"])

    for template, destination in PROJECT_FILE_TEMPLATES:
        (root / destination).unlink(missing_ok=True)
        (root / template).rename(root / destination)
        log(f"Replaced {destination} with {template}.")

    reset_project_version(root)
    check_no_placeholders(root)

    log("Removing bootstrap-only files.")
    for relative in BOOTSTRAP_ONLY_PATHS:
        (root / relative).unlink(missing_ok=True)

    scripts = root / ".github/scripts"
    if scripts.is_dir() and not any(scripts.iterdir()):
        scripts.rmdir()
    log("Bootstrap complete.")


def main():
    try:
        bootstrap(Path(__file__).resolve().parents[2])
    except (BootstrapError, OSError) as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
