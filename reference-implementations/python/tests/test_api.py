"""Contract tests for the 2.0.0 public interface and strict input boundary."""

from dataclasses import FrozenInstanceError

import pytest

import meridian_euid as meridian
from meridian_euid import CodecError, EUIDError, base23


def test_wire_version_is_independent_of_package_patch():
    assert base23.require_version("2.0.0") == meridian.SPEC_VERSION == "2.0.0"
    assert meridian.ALPHABET == "ABCDEFGHJKLMNPQRSTVWXYZ"
    assert meridian.BIGINT_MIN == 1
    assert meridian.BIGINT_MAX == (1 << 63) - 1


@pytest.mark.parametrize(
    "version", [None, 2, 3, "2", "v2", "1.0.1", "2.0.1", "2.0.2", "2.0.0 "]
)
def test_version_is_never_inferred(version):
    with pytest.raises(CodecError) as error:
        base23.require_version(version)
    assert error.value.code == "VERSION"


def test_public_format_and_parse_are_exact_inverses(examples):
    for case in examples.values():
        assert meridian.format(case.site, case.app, case.x) == case.text
        assert meridian.validate(case.text) == case.text
        assert meridian.is_valid(case.text)
        parsed = meridian.parse(case.text)
        assert isinstance(parsed, meridian.Parts)
        assert parsed.canonical == case.text
        assert (parsed.site, parsed.app) == (case.site, case.app)
        assert (parsed.body, parsed.check, parsed.x) == (case.body, case.check, case.x)
        assert len(case.text) == len(case.site) + len(case.app) + len(case.body) + 3
        with pytest.raises(FrozenInstanceError):
            parsed.x = 0


def test_shortest_longest_and_check_zero(examples):
    assert len(examples["short"].text) == 6
    assert len(examples["maximum"].text) == 25
    assert base23.parse(examples["maximum"].text).x == (1 << 63) - 1
    assert base23.parse(examples["right"].text).check == "A"


@pytest.mark.parametrize("validate", [meridian.validate_site, meridian.validate_app])
@pytest.mark.parametrize("token", ["L", "LA", "LAB", "LABS", "A", "AXG", "Z"])
def test_allocation_token_boundaries(validate, token):
    assert validate(token) == token


@pytest.mark.parametrize("validate", [meridian.validate_site, meridian.validate_app])
@pytest.mark.parametrize(
    ("token", "error"),
    [
        ("", "STRUCTURE"),
        ("AAAAA", "STRUCTURE"),
        ("I", "CHARACTER"),
        ("O", "CHARACTER"),
        ("U", "CHARACTER"),
        ("0", "CHARACTER"),
        ("a", "CHARACTER"),
        ("A ", "CHARACTER"),
        ("A-", "CHARACTER"),
        ("Ａ", "CHARACTER"),
        (None, "CHARACTER"),
        (b"L", "CHARACTER"),
    ],
)
def test_strict_allocation_tokens(validate, token, error):
    with pytest.raises(CodecError) as exc:
        validate(token)
    assert exc.value.code == error


@pytest.mark.parametrize("number", [False, True, 0, -1, 2**63, 2**100, 1.0, "1", None])
def test_encoder_never_coerces_or_wraps(number):
    with pytest.raises(CodecError) as exc:
        base23.encode_body(number)
    assert exc.value.code == "RANGE"


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ("", "STRUCTURE"),
        ("B" * 15, "STRUCTURE"),
        ("A", "NONCANONICAL"),
        ("AB", "NONCANONICAL"),
        ("Z" * 14, "RANGE"),
        ("B\n", "CHARACTER"),
        ("B-", "CHARACTER"),
    ],
)
def test_body_errors(body, code):
    with pytest.raises(CodecError) as exc:
        base23.decode_body(body)
    assert exc.value.code == code


@pytest.mark.parametrize("value", [None, 12, b"", " ", "\x00", "\r", "O", "9", "–"])
def test_lexical_errors_precede_structure(value):
    with pytest.raises(CodecError) as exc:
        base23.validate(value)
    assert exc.value.code == "CHARACTER"
    assert isinstance(exc.value, EUIDError)
    assert not base23.is_valid(value)


def test_invalid_capture_is_never_repaired(examples):
    case = examples["worked"]
    original = case.text
    for damaged in (
        original + "\r\n",
        "\t" + original,
        original.lower(),
        original.replace("-", "−"),
        original.replace("-", ":"),
        original.replace("-", "_"),
        original + "\x00",
    ):
        with pytest.raises(CodecError) as exc:
            meridian.parse(damaged)
        assert exc.value.code == "CHARACTER"
        assert damaged not in str(exc.value)
        assert not meridian.is_valid(damaged)


def test_reject_bad_field_structure_and_earlier_layout(examples):
    case = examples["worked"]
    for invalid in (
        "",
        "-",
        case.text.replace("-", "", 1),
        case.text.replace("-", "--", 1),
        case.text[:-1] + "-" + case.check,
        case.text[: -len(case.body) - 1] + case.check,
        case.text[len(case.site) :],
        examples["maximum"].text + "B",
    ):
        with pytest.raises(CodecError) as exc:
            base23.parse(invalid)
        assert exc.value.code == "STRUCTURE"


def test_body_errors_precede_wrong_check(examples):
    short = examples["short"]
    maximum = examples["maximum"]
    leading_zero = short.text[:-2] + "A" + short.text[-2:]
    too_large = maximum.text[:-2] + "D" + maximum.check
    for invalid, code in ((leading_zero, "NONCANONICAL"), (too_large, "RANGE")):
        with pytest.raises(CodecError) as exc:
            base23.parse(invalid)
        assert exc.value.code == code


def test_changed_check_or_swapped_tail_is_rejected(examples):
    case = examples["worked"]
    for invalid in (
        case.text[:-1] + examples["right"].check,
        case.text[:-2] + case.text[-2:][::-1],
    ):
        with pytest.raises(CodecError) as exc:
            base23.validate(invalid)
        assert exc.value.code == "CHECK"
        assert not base23.is_valid(invalid)


@pytest.mark.parametrize(
    ("site", "app", "body", "code"),
    [
        ("", "A", "B", "STRUCTURE"),
        ("A", "ABCDE", "B", "STRUCTURE"),
        ("A", "A", "U", "CHARACTER"),
        ("A", "A", "A", "NONCANONICAL"),
        ("A", "A", "Z" * 14, "RANGE"),
    ],
)
def test_check_requires_three_legal_fields(site, app, body, code):
    with pytest.raises(CodecError) as exc:
        meridian.check(site, app, body)
    assert exc.value.code == code


def test_formatter_rejects_invalid_components_before_rendering():
    for site, app, x, code in (
        ("L", "I", 1, "CHARACTER"),
        ("", "A", 1, "STRUCTURE"),
        ("L", "A", 0, "RANGE"),
    ):
        with pytest.raises(CodecError) as exc:
            meridian.format(site, app, x)
        assert exc.value.code == code
