"""The public availability index, local policy and assignment map are distinct."""

import json

import pytest

from meridian_euid import (
    MERIDIAN_REGISTRY_REVISION,
    EUIDGovernanceError,
    EUIDIssuerAppCodeError,
    EUIDPrefixOwnershipError,
    assert_registered_domain,
    check_domain_availability,
    describe_domain_record,
    load_domain_registry,
    load_domain_registry_metadata,
    load_issuance_registry,
    load_meridian_registry_index,
    load_prefix_ownership_registry,
    validate_issuer_app_code,
)


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    monkeypatch.setenv("MERIDIAN_M_RESERVED_HOLDER", "Example Lab")
    # Only one pair in this synthetic policy has an allocator grant.
    domains = {
        site: {"status": "reserved", "reserved_for": "Example Lab"}
        for site in ("M", "L", "LA", "LAB", "LABS")
    }
    ownership = {"M": {"AA": {"issuer_app_code": "example.app"}}}
    return {
        "revision": MERIDIAN_REGISTRY_REVISION,
        "domain_registry_path": write_json(
            tmp_path / "policy.json", {"domains": domains}
        ),
        "prefix_ownership_registry_path": write_json(
            tmp_path / "owners.json", {"version": "1", "ownership": ownership}
        ),
    }


@pytest.mark.parametrize("holder", [None, "Another Lab"])
def test_m_requires_an_independently_configured_holder(inputs, monkeypatch, holder):
    if holder is None:
        monkeypatch.delenv("MERIDIAN_M_RESERVED_HOLDER")
    else:
        monkeypatch.setenv("MERIDIAN_M_RESERVED_HOLDER", holder)
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDGovernanceError, match="explicit reserved holder"):
        registry.require_grant(
            "M",
            "AA",
            "example.app",
            deployment_environment="production",
            reserved_for="Example Lab",
        )


@pytest.mark.parametrize("owner", ["example.app", "lab2", "org.example", "test_owner"])
def test_owner_tokens(owner):
    assert validate_issuer_app_code(owner) == owner


@pytest.mark.parametrize("owner", [None, "", "A", "a..b", "a-", " a", "a\n", "á"])
def test_invalid_owner_tokens(owner):
    with pytest.raises(EUIDIssuerAppCodeError):
        validate_issuer_app_code(owner)


def test_exact_assignment_and_snapshot(inputs):
    registry = load_issuance_registry(**inputs)
    assert registry.revision == MERIDIAN_REGISTRY_REVISION
    assert load_domain_registry(inputs["domain_registry_path"]) == set(registry.domains)
    assert (
        registry.require_grant(
            "M",
            "AA",
            "example.app",
            deployment_environment="production",
            reserved_for="Example Lab",
        )
        == "example.app"
    )
    with pytest.raises(TypeError):
        registry.assignments["M", "AA"] = "other"
    with pytest.raises(TypeError):
        registry.domains["M"]["status"] = "retired"


@pytest.mark.parametrize("site", ["L", "LA", "LAB", "LABS"])
def test_holds_do_not_inherit_m_assignments(site, inputs, public_index):
    status = check_domain_availability(site, registry_index_path=public_index)
    assert status["status"] == "reserved"
    assert status["available"] is False
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDPrefixOwnershipError):
        registry.require_grant(
            site,
            "AA",
            "example.app",
            deployment_environment="production",
            reserved_for="Example Lab",
        )


def test_wrong_allocator_or_missing_assignment_is_denied(inputs):
    registry = load_issuance_registry(**inputs)
    for app, owner in (("AA", "other.app"), ("AC", "example.app")):
        with pytest.raises(EUIDPrefixOwnershipError):
            registry.require_grant(
                "M",
                app,
                owner,
                deployment_environment="production",
                reserved_for="Example Lab",
            )


@pytest.mark.parametrize("owner", [None, "example lab", "other", "Example Lab "])
def test_reserved_domain_requires_exact_holder(inputs, owner):
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDGovernanceError):
        registry.require_grant(
            "M",
            "AA",
            "example.app",
            deployment_environment="production",
            reserved_for=owner,
        )


@pytest.mark.parametrize(
    "tokens",
    [(), ("one", "two"), ("one", "one", "three"), ("one", " ", "three"), "abc"],
)
def test_nonproduction_m_cannot_skip_distinct_approval_tokens(inputs, tokens):
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDGovernanceError):
        registry.require_grant(
            "M",
            "AA",
            "example.app",
            deployment_environment="development",
            reserved_for="Example Lab",
            approval_tokens=tokens,
        )


def test_nonproduction_m_with_three_distinct_inputs(inputs):
    registry = load_issuance_registry(**inputs)
    owner = registry.require_grant(
        "M",
        "AA",
        "example.app",
        deployment_environment="development",
        reserved_for="Example Lab",
        approval_tokens=("one", "two", "three"),
    )
    assert owner == "example.app"


@pytest.mark.parametrize("status", ["retired", "disputed", "unknown", None])
def test_only_active_policy_is_eligible(status):
    with pytest.raises(EUIDGovernanceError):
        assert_registered_domain(
            "L",
            registry_metadata={"L": {"status": status}},
            deployment_environment="production",
        )


def test_assigned_domain_and_explicit_environment():
    policy = {"D": {"status": "assigned"}}
    assert (
        assert_registered_domain(
            "D", registry_metadata=policy, deployment_environment="production"
        )
        == "D"
    )
    for site, environment in (("D", ""), ("D", " prod"), ("F", "production")):
        with pytest.raises(EUIDGovernanceError):
            assert_registered_domain(
                site, registry_metadata=policy, deployment_environment=environment
            )


def test_public_list_is_not_local_authority(inputs, public_index):
    with pytest.raises(EUIDGovernanceError):
        load_domain_registry_metadata(public_index)
    with pytest.raises(EUIDGovernanceError):
        load_meridian_registry_index(inputs["domain_registry_path"])
    with pytest.raises(EUIDGovernanceError):
        load_prefix_ownership_registry(public_index)


def test_binding_requires_explicit_revision(inputs):
    inputs["revision"] = ""
    with pytest.raises(EUIDGovernanceError):
        load_issuance_registry(**inputs)


@pytest.mark.parametrize(
    "record",
    [
        {"status": "reserved"},
        {"status": "unknown"},
        {"status": "assigned", "non_production_policy": "guess"},
        {},
    ],
)
def test_incomplete_or_unsupported_local_policy(tmp_path, record):
    path = write_json(tmp_path / "policy.json", {"domains": {"M": record}})
    with pytest.raises(EUIDGovernanceError):
        load_domain_registry_metadata(path)


@pytest.mark.parametrize(
    "grant",
    [
        {},
        {"issuer_app_code": "example.app", "status": "reserved"},
        {"issuer_app_code": "UPPERCASE"},
        "example.app",
    ],
)
def test_assignment_export_rejects_raw_records(tmp_path, grant):
    data = {"version": "1", "ownership": {"L": {"AA": grant}}}
    with pytest.raises(EUIDGovernanceError):
        load_prefix_ownership_registry(write_json(tmp_path / "owners.json", data))


@pytest.mark.parametrize("token", ["I", "U", "O", "0", "ABCDE", "l", "L "])
def test_registry_rejects_noncanonical_tokens(tmp_path, token):
    owner = {"issuer_app_code": "example.app"}
    for site, app in (("M", token), (token, "AA")):
        data = {"version": "1", "ownership": {site: {app: owner}}}
        with pytest.raises(EUIDGovernanceError):
            load_prefix_ownership_registry(write_json(tmp_path / "owners.json", data))


@pytest.mark.parametrize("source", ["[", "[]", '{"domains": {}, "domains": {}}'])
def test_malformed_and_duplicate_policy_data(tmp_path, source):
    path = tmp_path / "policy.json"
    path.write_text(source, encoding="utf-8")
    with pytest.raises(EUIDGovernanceError):
        load_domain_registry_metadata(path)


def test_public_index_rejects_duplicate_domains_and_wrong_schema(tmp_path):
    record = {"domain": "M", "status": "reserved"}
    for data in (
        {"registry_version": "0.1.1", "domains": [record, record]},
        {"registry_version": "unknown", "domains": [record]},
        {"registry_version": "0.1.1", "domains": [{"domain": "M"}]},
    ):
        with pytest.raises(EUIDGovernanceError):
            load_meridian_registry_index(write_json(tmp_path / "domains.json", data))


def test_private_availability_display_does_not_expose_holder():
    record = {
        "domain": "D",
        "status": "assigned",
        "holder": {"visibility": "private", "public_label": "private-holder"},
    }
    assert describe_domain_record("D", record) == "D is assigned."
    with pytest.raises(EUIDGovernanceError):
        describe_domain_record("M", record)


@pytest.mark.parametrize(
    "control",
    ["\n", "\r", "\x07", "\x1b", "\x7f", "\x85", "\u200b"],
)
def test_public_index_rejects_nonprinting_holder_labels(tmp_path, control):
    path = write_json(
        tmp_path / "index.json",
        {
            "registry_version": "0.1.1",
            "domains": [
                {
                    "domain": "D",
                    "status": "assigned",
                    "holder": {
                        "visibility": "public",
                        "public_label": f"holder{control}forged",
                    },
                }
            ],
        },
    )
    with pytest.raises(EUIDGovernanceError, match="non-printing"):
        load_meridian_registry_index(path)


def test_description_rejects_nonprinting_public_label():
    record = {
        "domain": "D",
        "status": "assigned",
        "holder": {"visibility": "public", "public_label": "holder\nD is available"},
    }
    with pytest.raises(EUIDGovernanceError, match="non-printing"):
        describe_domain_record("D", record)


@pytest.mark.parametrize("site", ["D2", "l", "L\n", "LO", "LＳ", "ABCDE"])
def test_invalid_site_anywhere_in_index_prevents_availability(tmp_path, site):
    path = write_json(
        tmp_path / "index.json",
        {
            "registry_version": "0.1.1",
            "domains": [
                {"domain": "M", "status": "reserved"},
                {"domain": site, "status": "assigned"},
            ],
        },
    )
    with pytest.raises(EUIDGovernanceError, match="registry SITE"):
        check_domain_availability("Q", registry_index_path=path)


@pytest.mark.parametrize("state", ["assigned", "retired", "disputed"])
def test_recorded_site_is_unavailable_even_without_an_owner_label(tmp_path, state):
    path = write_json(
        tmp_path / "index.json",
        {"registry_version": "0.1.1", "domains": [{"domain": "D", "status": state}]},
    )
    result = check_domain_availability("D", registry_index_path=path)
    assert not result["available"]
    assert result["status"] == state
    assert result["description"] == f"D is {state}."


def test_archived_ownership_version_cannot_supply_a_current_grant(tmp_path):
    # Even if the individual tokens happen to be valid under both alphabets.
    owners = {"M": {"AA": {"issuer_app_code": "example.app"}}}
    path = write_json(
        tmp_path / "owners.json", {"version": "0.4.0", "ownership": owners}
    )
    with pytest.raises(EUIDGovernanceError, match="version 1"):
        load_prefix_ownership_registry(path)


def test_duplicate_assignment_does_not_select_the_last_owner(tmp_path):
    path = tmp_path / "owners.json"
    path.write_text(
        '{"version":"1","ownership":{"M":{"AA":{"issuer_app_code":"example.app"},'
        '"AA":{"issuer_app_code":"lab2"}}}}',
        encoding="utf-8",
    )
    with pytest.raises(EUIDGovernanceError, match="duplicate JSON key"):
        load_prefix_ownership_registry(path)


@pytest.mark.parametrize("state", [None, "retired", "disputed"])
def test_assignment_cannot_replace_missing_or_inactive_local_policy(inputs, state):
    domains = {} if state is None else {"M": {"status": state}}
    write_json(inputs["domain_registry_path"], {"domains": domains})
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDGovernanceError, match="no active issuance policy"):
        registry.require_grant(
            "M",
            "AA",
            "example.app",
            deployment_environment="prod",
            reserved_for="Example Lab",
        )


def test_explicit_nonproduction_policy_is_scoped_to_the_selected_site(inputs):
    policy = {"status": "assigned", "non_production_policy": "triple_approval_required"}
    write_json(inputs["domain_registry_path"], {"domains": {"LQ": policy}})
    owners = {"LQ": {"ALL": {"issuer_app_code": "lab2"}}}
    write_json(
        inputs["prefix_ownership_registry_path"], {"version": "1", "ownership": owners}
    )
    registry = load_issuance_registry(**inputs)
    with pytest.raises(EUIDGovernanceError, match="approval tokens"):
        registry.require_grant("LQ", "ALL", "lab2", deployment_environment="test")
    assert (
        registry.require_grant(
            "LQ",
            "ALL",
            "lab2",
            deployment_environment="test",
            approval_tokens=("one", "two", "three"),
        )
        == "lab2"
    )
    assert (
        registry.require_grant("LQ", "ALL", "lab2", deployment_environment="prod")
        == "lab2"
    )
