"""Meridian EUID 2.0.0. The public codec accepts one declared format."""

from importlib.metadata import version as _version

from . import base23
from .base23 import (
    ALPHABET,
    BIGINT_MAX,
    BIGINT_MIN,
    SPEC_VERSION,
    CodecError,
    Parts,
    check,
    decode_body,
    encode_body,
    format,
    is_valid,
    parse,
    require_version,
    validate,
    validate_app,
    validate_site,
)
from .domain_registry import (
    MERIDIAN_REGISTRY_REVISION,
    MERIDIAN_REGISTRY_VERSION,
    check_domain_availability,
    describe_domain_record,
    load_meridian_registry_index,
)
from .exceptions import (
    EUIDError,
    EUIDGovernanceError,
    EUIDIssuerAppCodeError,
    EUIDPrefixOwnershipError,
)
from .governance import (
    IssuanceRegistry,
    assert_historical_copy,
    assert_registered_domain,
    load_domain_registry,
    load_domain_registry_metadata,
    load_issuance_registry,
    load_prefix_ownership_registry,
    validate_issuer_app_code,
)

__version__ = _version("meridian-euid")

__all__ = [
    "ALPHABET",
    "BIGINT_MAX",
    "BIGINT_MIN",
    "MERIDIAN_REGISTRY_REVISION",
    "MERIDIAN_REGISTRY_VERSION",
    "SPEC_VERSION",
    "CodecError",
    "EUIDError",
    "EUIDGovernanceError",
    "EUIDIssuerAppCodeError",
    "EUIDPrefixOwnershipError",
    "IssuanceRegistry",
    "Parts",
    "__version__",
    "assert_historical_copy",
    "assert_registered_domain",
    "base23",
    "check",
    "check_domain_availability",
    "decode_body",
    "describe_domain_record",
    "encode_body",
    "format",
    "is_valid",
    "load_domain_registry",
    "load_domain_registry_metadata",
    "load_issuance_registry",
    "load_meridian_registry_index",
    "load_prefix_ownership_registry",
    "parse",
    "require_version",
    "validate",
    "validate_app",
    "validate_issuer_app_code",
    "validate_site",
]
