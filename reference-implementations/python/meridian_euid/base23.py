"""Explicit Meridian 2.0.0 codec. No allocation, lookup or format detection."""

from __future__ import annotations

from dataclasses import dataclass

from .exceptions import EUIDError

SPEC_VERSION = "2.0.0"
ALPHABET = "ABCDEFGHJKLMNPQRSTVWXYZ"
BIGINT_MIN = 1
BIGINT_MAX = 9_223_372_036_854_775_807
_RADIX = len(ALPHABET)
_VALUE = {letter: digit for digit, letter in enumerate(ALPHABET)}


class CodecError(EUIDError):
    """First failure in SPEC section 6. The diagnostic excludes the input."""

    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(f"{code}: {detail}")


@dataclass(frozen=True, slots=True)
class Parts:
    """Validated identity and arithmetic fields for inspection."""

    canonical: str
    site: str
    app: str
    body: str
    check: str
    x: int


def require_version(version: str) -> str:
    """Reject any declaration other than the exact external specification ID."""
    if not isinstance(version, str) or version != SPEC_VERSION:
        raise CodecError("VERSION", "this codec requires specification 2.0.0")
    return version


def _characters(text: str, *, allow_dash: bool = False) -> None:
    if not isinstance(text, str) or any(
        ch not in _VALUE and not (allow_dash and ch == "-") for ch in text
    ):
        raise CodecError("CHARACTER", "expected the exact Meridian alphabet")


def _prefix_lengths(site: str, app: str) -> None:
    if not (1 <= len(site) <= 4 and 1 <= len(app) <= 4):
        raise CodecError("STRUCTURE", "SITE and APP must each have 1 to 4 letters")


def validate_site(site: str) -> str:
    """Return an exact SITE token. This does not establish ownership."""
    _characters(site)
    if not 1 <= len(site) <= 4:
        raise CodecError("STRUCTURE", "SITE must have 1 to 4 letters")
    return site


def validate_app(app: str) -> str:
    """Return an exact APP token. This does not establish assignment."""
    _characters(app)
    if not 1 <= len(app) <= 4:
        raise CodecError("STRUCTURE", "APP must have 1 to 4 letters")
    return app


def encode_body(x: int) -> str:
    """Spell a positive signed 64-bit integer using the fewest letters."""
    if (
        isinstance(x, bool)
        or not isinstance(x, int)
        or not BIGINT_MIN <= x <= BIGINT_MAX
    ):
        raise CodecError("RANGE", "expected a positive BIGINT")
    digits = []
    while x:
        x, digit = divmod(x, _RADIX)
        digits.append(ALPHABET[digit])
    return "".join(reversed(digits))


def _decode_letters(body: str) -> int:
    if not 1 <= len(body) <= 14:
        raise CodecError("STRUCTURE", "BODY must have 1 to 14 letters")
    if body[0] == "A":
        raise CodecError("NONCANONICAL", "BODY starts with a zero digit")
    x = 0
    for letter in body:
        digit = _VALUE[letter]
        if x > (BIGINT_MAX - digit) // _RADIX:
            raise CodecError("RANGE", "BODY exceeds BIGINT")
        x = _RADIX * x + digit
    return x


def decode_body(body: str) -> int:
    """Recover the exact allocation value from a canonical BODY fragment."""
    _characters(body)
    return _decode_letters(body)


def _check_letter(site: str, app: str, body: str) -> str:
    boundary = 4 * (len(site) - 1) + len(app) - 1
    residue = 0
    for field in (site, app, body):
        for letter in field:
            residue = (5 * residue + _VALUE[letter]) % _RADIX
    return ALPHABET[-(5 * residue + boundary) % _RADIX]


def check(site: str, app: str, body: str) -> str:
    """Compute the letter for three legal fields with explicit boundaries."""
    for field in (site, app, body):
        _characters(field)
    _prefix_lengths(site, app)
    _decode_letters(body)
    return _check_letter(site, app, body)


def format(site: str, app: str, x: int) -> str:
    """Format an allocator's existing draw. This creates no binding."""
    _characters(site)
    _characters(app)
    _prefix_lengths(site, app)
    body = encode_body(x)
    return f"{site}-{app}-{body}{_check_letter(site, app, body)}"


def parse(text: str) -> Parts:
    """Parse a string already declared as 2.0.0. Never repair input."""
    _characters(text, allow_dash=True)
    if not 6 <= len(text) <= 25 or text.count("-") != 2:
        raise CodecError("STRUCTURE", "expected 6 to 25 bytes and two hyphens")
    site, app, tail = text.split("-")
    _prefix_lengths(site, app)
    if not 2 <= len(tail) <= 15:
        raise CodecError("STRUCTURE", "expected BODY followed by one check letter")
    body, supplied = tail[:-1], tail[-1]
    x = _decode_letters(body)
    if supplied != _check_letter(site, app, body):
        raise CodecError("CHECK", "check letter mismatch")
    return Parts(text, site, app, body, supplied, x)


def validate(text: str) -> str:
    """Return the original, unmodified text or raise CodecError."""
    return parse(text).canonical


def is_valid(text: str) -> bool:
    """Return whether the original text meets the 2.0.0 contract."""
    try:
        parse(text)
    except CodecError:
        return False
    return True
