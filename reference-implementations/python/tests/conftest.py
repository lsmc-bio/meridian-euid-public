"""The only complete test strings come from the published Appendix A arithmetic."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pytest

VECTORS = json.loads(
    Path(__file__).with_name("base23-2.0.0.json").read_text(encoding="utf-8")
)


def letters(digits: list[int]) -> str:
    return "".join(VECTORS["alphabet"][d] for d in digits)


@dataclass(frozen=True)
class Example:
    site: str
    app: str
    body: str
    check: str
    x: int
    text: str = field(repr=False)


def _example(row: dict) -> Example:
    site = letters(row["site_digits"])
    app = letters(row["app_digits"])
    body = letters(row["body_digits"])
    check = VECTORS["alphabet"][row["check_digit"]]
    return Example(
        site, app, body, check, int(row["integer"]), f"{site}-{app}-{body}{check}"
    )


@pytest.fixture(scope="session")
def examples() -> dict[str, Example]:
    rows = VECTORS["check_cases"]
    # A.1, the five A.2 rows and the A.2 endpoint exception. Do not issue or log.
    return {
        "worked": _example(rows[3]),
        "short": _example(rows[0]),
        "left": _example(rows[1]),
        "right": _example(rows[2]),
        "long": _example(rows[4]),
        "maximum": _example(rows[6]),
        "swapped": _example(VECTORS["undetected_endpoint_swap"]["swapped"]),
    }


@pytest.fixture(scope="session")
def vectors():
    return VECTORS


@pytest.fixture
def public_index(tmp_path):
    data = {
        "registry_version": "0.1.1",
        "domains": [
            {
                "domain": site,
                "status": "reserved",
                "holder": {"visibility": "public", "public_label": "Example Lab"},
            }
            for site in ("M", "L", "LA", "LAB", "LABS")
        ],
    }
    path = tmp_path / "domains.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path
