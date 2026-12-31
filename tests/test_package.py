"""Basic checks that the package is set up consistently."""

import tomllib
from pathlib import Path

import phytocast

ROOT = Path(__file__).resolve().parents[1]


def test_package_imports_and_has_a_version():
    assert isinstance(phytocast.__version__, str)
    assert phytocast.__version__


def test_version_matches_pyproject():
    """The version is written in two places; they must not drift apart."""
    with open(ROOT / "pyproject.toml", "rb") as file:
        project = tomllib.load(file)["project"]

    assert project["name"] == "phytocast"
    assert project["version"] == phytocast.__version__
