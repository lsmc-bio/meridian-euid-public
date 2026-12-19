"""Restoring an existing namespace cannot authorize a new allocation."""

import pytest

from meridian_euid import (
    EUIDError,
    EUIDGovernanceError,
    assert_historical_copy,
    assert_registered_domain,
)


def test_historical_copy_confers_no_authority(monkeypatch):
    monkeypatch.setenv("MERIDIAN_M_RESERVED_HOLDER", "Lab")
    assert (
        assert_historical_copy(
            source_site="M",
            source_issuer="lab",
            target_site="M",
            target_issuer="lab",
        )
        is None
    )
    with pytest.raises(EUIDGovernanceError, match="three explicit"):
        assert_registered_domain(
            "M",
            registry_metadata={"M": {"status": "reserved", "reserved_for": "Lab"}},
            deployment_environment="test",
            reserved_for="Lab",
        )


@pytest.mark.parametrize(
    ("site", "owner"),
    [("MT", "lab"), ("M", "print"), (" M", "lab"), ("M", "Lab")],
)
def test_copy_does_not_relabel(site, owner):
    with pytest.raises(EUIDError):
        assert_historical_copy(
            source_site="M",
            source_issuer="lab",
            target_site=site,
            target_issuer=owner,
        )


@pytest.mark.parametrize(
    ("site", "owner"), [("", "valid"), ("M", ""), ("M", "invalid ")]
)
def test_equal_invalid_metadata_is_still_invalid(site, owner):
    with pytest.raises(EUIDError):
        assert_historical_copy(
            source_site=site, source_issuer=owner, target_site=site, target_issuer=owner
        )
