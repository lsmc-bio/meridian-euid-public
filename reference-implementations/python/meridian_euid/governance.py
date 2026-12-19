"""Explicit local allocation policy and assigned APP ownership for provisioners."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from .base23 import CodecError, validate_app, validate_site
from .domain_registry import STATUSES, _read_object, _registry_site
from .exceptions import (
    EUIDGovernanceError,
    EUIDIssuerAppCodeError,
    EUIDPrefixOwnershipError,
)

_ISSUER = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


def validate_issuer_app_code(issuer_app_code: str) -> str:
    """Validate the allocator's owner token without changing it."""
    if not isinstance(issuer_app_code, str) or not _ISSUER.fullmatch(issuer_app_code):
        raise EUIDIssuerAppCodeError("invalid issuer_app_code")
    return issuer_app_code


def _required(value: object, field: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise EUIDGovernanceError(f"{field} requires an explicit nonblank string")
    return value


def load_domain_registry_metadata(path: str | Path) -> dict[str, dict[str, object]]:
    """Read the holder's local policy map, separate from the public domain list."""
    entries = _read_object(path).get("domains")
    if not isinstance(entries, dict):
        raise EUIDGovernanceError("local domain policy requires a domains object")
    result: dict[str, dict[str, object]] = {}
    for site, policy in entries.items():
        _registry_site(site)
        if not isinstance(policy, dict) or policy.get("status") not in STATUSES:
            raise EUIDGovernanceError(f"missing or invalid policy status for {site!r}")
        if policy["status"] == "reserved":
            _required(policy.get("reserved_for"), "reserved_for")
        if "non_production_policy" in policy and (
            policy["non_production_policy"] != "triple_approval_required"
        ):
            raise EUIDGovernanceError("unknown non_production_policy")
        result[site] = policy
    return result


def load_domain_registry(path: str | Path) -> frozenset[str]:
    """List configured sites. Membership alone conveys no authority."""
    return frozenset(load_domain_registry_metadata(path))


def load_prefix_ownership_registry(path: str | Path) -> dict[tuple[str, str], str]:
    """Load the assigned-only ownership export, never raw reservation records."""
    data = _read_object(path)
    ownership = data.get("ownership")
    if data.get("version") != "1" or not isinstance(ownership, dict):
        raise EUIDGovernanceError("expected a version 1 assigned ownership export")
    result: dict[tuple[str, str], str] = {}
    for site, entries in ownership.items():
        _registry_site(site)
        if not isinstance(entries, dict):
            raise EUIDGovernanceError(f"invalid APP map for {site!r}")
        for app, grant in entries.items():
            try:
                validate_app(app)
            except CodecError as exc:
                raise EUIDGovernanceError("invalid registry APP") from exc
            if not isinstance(grant, dict) or set(grant) != {"issuer_app_code"}:
                raise EUIDGovernanceError("expected an assigned-only owner entry")
            result[site, app] = validate_issuer_app_code(grant["issuer_app_code"])
    return result


def assert_historical_copy(
    *,
    source_site: str,
    source_issuer: str,
    target_site: str,
    target_issuer: str,
) -> None:
    """Check preserved provenance only. No allocator or APP grant is returned.

    Both pairs describe the same persisted namespace, independent of where
    the database is hosted. The storage engine authenticates the source,
    verifies the stored records and enforces the non-issuing destination.
    """
    validate_site(source_site)
    validate_site(target_site)
    validate_issuer_app_code(source_issuer)
    validate_issuer_app_code(target_issuer)
    if (source_site, source_issuer) != (target_site, target_issuer):
        raise EUIDGovernanceError("historical copy must preserve SITE and issuer")


def _require_approvals(tokens: Sequence[str]) -> None:
    if not isinstance(tokens, (list, tuple)) or len(tokens) != 3:
        raise EUIDGovernanceError("three explicit approval tokens are required")
    distinct = {_required(token, "approval token") for token in tokens}
    if len(distinct) != 3:
        raise EUIDGovernanceError("approval tokens must be distinct")


def assert_registered_domain(
    site: str,
    *,
    registry_metadata: Mapping[str, Mapping[str, object]],
    deployment_environment: str,
    reserved_for: str | None = None,
    approval_tokens: Sequence[str] = (),
) -> str:
    """Apply holder policy before considering any APP assignment."""
    validate_site(site)
    environment = _required(deployment_environment, "deployment_environment")
    policy = registry_metadata.get(site)
    if not isinstance(policy, Mapping) or policy.get("status") not in (
        "reserved",
        "assigned",
    ):
        raise EUIDGovernanceError("SITE has no active issuance policy")
    if policy["status"] == "reserved":
        holder = _required(policy.get("reserved_for"), "policy reserved_for")
        if holder.casefold() == "none" or holder != reserved_for:
            raise EUIDGovernanceError("reserved SITE requires its authorized holder")
    if "non_production_policy" in policy and (
        policy["non_production_policy"] != "triple_approval_required"
    ):
        raise EUIDGovernanceError("unknown non_production_policy")
    # Keep the installation’s reserved holder independent of caller-supplied metadata.
    if site == "M" and (
        policy["status"] != "reserved"
        or reserved_for != os.environ.get("MERIDIAN_M_RESERVED_HOLDER")
    ):
        raise EUIDGovernanceError(
            "M requires the installation’s explicit reserved holder"
        )
    if environment.casefold() not in ("prod", "production") and (
        site == "M" or policy.get("non_production_policy") == "triple_approval_required"
    ):
        _require_approvals(approval_tokens)
    return site


@dataclass(frozen=True, slots=True)
class IssuanceRegistry:
    """One explicitly provisioned revision. Load with load_issuance_registry."""

    revision: str
    domains: Mapping[str, Mapping[str, object]]
    assignments: Mapping[tuple[str, str], str]

    def require_grant(
        self,
        site: str,
        app: str,
        issuer_app_code: str,
        *,
        deployment_environment: str,
        reserved_for: str | None = None,
        approval_tokens: Sequence[str] = (),
    ) -> str:
        """Require the exact allocator's grant. Never infer a record's owner."""
        assert_registered_domain(
            site,
            registry_metadata=self.domains,
            deployment_environment=deployment_environment,
            reserved_for=reserved_for,
            approval_tokens=approval_tokens,
        )
        validate_app(app)
        owner = validate_issuer_app_code(issuer_app_code)
        if self.assignments.get((site, app)) != owner:
            raise EUIDPrefixOwnershipError("no matching assigned SITE and APP grant")
        return owner


def load_issuance_registry(
    *,
    revision: str,
    domain_registry_path: str | Path,
    prefix_ownership_registry_path: str | Path,
) -> IssuanceRegistry:
    """Bind explicit local policy and assignments to caller-supplied provenance."""
    _required(revision, "registry revision")
    domains = load_domain_registry_metadata(domain_registry_path)
    grants = load_prefix_ownership_registry(prefix_ownership_registry_path)
    return IssuanceRegistry(
        revision,
        MappingProxyType({s: MappingProxyType(p) for s, p in domains.items()}),
        MappingProxyType(grants),
    )
