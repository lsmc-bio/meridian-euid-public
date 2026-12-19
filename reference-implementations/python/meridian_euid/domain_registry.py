"""Offline availability queries against a provisioned public domain index."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .base23 import CodecError, validate_site
from .exceptions import EUIDGovernanceError

# The export schema identifier is distinct from the operator's chosen Git revision.
MERIDIAN_REGISTRY_VERSION = "0.1.1"
MERIDIAN_REGISTRY_REVISION = "7b27175b07422362afbf7d01d63184710c9ba24d"

STATUSES = ("assigned", "reserved", "retired", "disputed")


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise EUIDGovernanceError("duplicate JSON key in registry")
        result[key] = value
    return result


def _read_object(path: str | Path) -> dict[str, Any]:
    if not isinstance(path, (str, Path)) or not str(path):
        raise EUIDGovernanceError("an explicit registry file is required")
    try:
        data = json.loads(
            Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_keys
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EUIDGovernanceError(f"cannot load registry {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise EUIDGovernanceError("registry root must be a JSON object")
    return data


def _registry_site(value: Any) -> str:
    try:
        return validate_site(value)
    except CodecError as exc:
        raise EUIDGovernanceError("invalid registry SITE") from exc


def _public_holder_label(record: Mapping[str, Any]) -> str | None:
    holder = record.get("holder")
    if not isinstance(holder, Mapping) or holder.get("visibility") != "public":
        return None
    label = holder.get("public_label")
    if not isinstance(label, str) or not label:
        return None
    # Intentionally require broadly printable text so terminal controls cannot
    # reach CLI output. This also rejects nonbreaking/thin spaces and emoji
    # zero-width joiners; ingestion rejects the whole registry if any public
    # label contains one, even when the operator queries another domain.
    if not label.isprintable():
        raise EUIDGovernanceError(
            "public holder label contains non-printing characters"
        )
    return label


def load_meridian_registry_index(path: str | Path) -> dict[str, dict[str, Any]]:
    """Read the generated domain list. Availability never grants issuance."""
    data = _read_object(path)
    if data.get("registry_version") != MERIDIAN_REGISTRY_VERSION:
        raise EUIDGovernanceError("unsupported public domain index version")
    entries = data.get("domains")
    if not isinstance(entries, list):
        raise EUIDGovernanceError("public domain index requires a domains list")

    records: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("status") not in STATUSES:
            raise EUIDGovernanceError("invalid public domain record or status")
        site = _registry_site(entry.get("domain"))
        _public_holder_label(entry)
        if site in records:
            raise EUIDGovernanceError(f"duplicate registry SITE {site!r}")
        records[site] = entry
    return records


def describe_domain_record(site: str, record: Mapping[str, Any] | None) -> str:
    """Describe the public status without exposing private holder details."""
    validate_site(site)
    if record is None:
        return f"{site} is available in this index."
    status = record.get("status")
    if record.get("domain") != site or status not in STATUSES:
        raise EUIDGovernanceError("invalid domain record or status")
    label = _public_holder_label(record)
    if label is not None and status in ("assigned", "reserved"):
        preposition = "to" if status == "assigned" else "for"
        return f"{site} is {status} {preposition} {label}."
    return f"{site} is {status}."


def check_domain_availability(
    site: str, *, registry_index_path: str | Path
) -> dict[str, Any]:
    """Query one exact SITE in the supplied public export."""
    validate_site(site)
    record = load_meridian_registry_index(registry_index_path).get(site)
    return {
        "domain": site,
        "available": record is None,
        "status": "available" if record is None else record["status"],
        "record": record,
        "description": describe_domain_record(site, record),
    }
