"""Public errors raised by the codec and allocation policy."""


class EUIDError(ValueError):
    """Base class for validation and provisioning failures."""


class EUIDGovernanceError(EUIDError):
    """The supplied registry or allocation authority is invalid."""


class EUIDIssuerAppCodeError(EUIDGovernanceError):
    """The allocator token is malformed."""


class EUIDPrefixOwnershipError(EUIDGovernanceError):
    """No exact assignment authorizes this allocator for the requested pair."""
