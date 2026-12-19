"""Published arithmetic and position-weight guarantees, without allocating IDs."""

from itertools import combinations, product

import pytest

from meridian_euid import base23


def test_all_published_body_cases(vectors):
    assert vectors["alphabet"] == base23.ALPHABET
    assert vectors["spec_version"] == base23.SPEC_VERSION
    assert int(vectors["max_integer"]) == base23.BIGINT_MAX
    for row in vectors["body_cases"]:
        x = int(row["integer"])
        if row["result"] == "RANGE":
            with pytest.raises(base23.CodecError) as exc:
                base23.decode_body(row["body"])
            assert exc.value.code == "RANGE"
            continue
        assert row["result"] == "OK"
        assert base23.encode_body(x) == row["body"]
        assert base23.decode_body(row["body"]) == x


@pytest.mark.parametrize("power", range(1, 14))
def test_every_change_in_digit_count(power):
    boundary = 23**power
    assert base23.encode_body(boundary - 1) == "Z" * power
    assert base23.encode_body(boundary) == "B" + "A" * power
    assert base23.decode_body("B" + "A" * power) == boundary


def test_check_digits_and_residues(vectors):
    alphabet = vectors["alphabet"]
    for row in vectors["check_cases"]:
        site, app, body = (
            "".join(alphabet[d] for d in row[field])
            for field in ("site_digits", "app_digits", "body_digits")
        )
        assert base23.encode_body(int(row["integer"])) == body
        assert base23.check(site, app, body) == alphabet[row["check_digit"]]
        assert row["boundary"] == 4 * (len(site) - 1) + len(app) - 1
        digits = row["site_digits"] + row["app_digits"] + row["body_digits"]
        # Independent positional sum, including the final check weight.
        assert len(row["running_residues"]) == len(digits)
        for end, residue in enumerate(row["running_residues"], 1):
            total = sum(d * 5**i for i, d in enumerate(reversed(digits[:end])))
            assert total % 23 == residue
        weighted = sum(d * 5**i for i, d in enumerate(reversed(digits), 1))
        assert (weighted + row["check_digit"] + row["boundary"]) % 23 == 0


def test_all_sixteen_boundaries_are_distinct_with_same_letters():
    # Repartition one data stream using legal field lengths, without joining a key.
    letters = "B" * 9
    checks = {
        base23.check(letters[:s], letters[s : s + a], letters[s + a :])
        for s, a in product(range(1, 5), repeat=2)
    }
    assert len(checks) == 16


def test_published_boundary_move_changes_only_check_input(examples):
    left, right = examples["left"], examples["right"]
    assert left.site + left.app == right.site + right.app
    assert left.body == right.body
    assert left.check != right.check


def test_every_one_letter_substitution_on_worked_components(examples):
    case = examples["worked"]
    for field_index, field in enumerate((case.site, case.app, case.body)):
        for pos, original in enumerate(field):
            for replacement in base23.ALPHABET:
                if replacement == original:
                    continue
                fields = [case.site, case.app, case.body]
                fields[field_index] = field[:pos] + replacement + field[pos + 1 :]
                if field_index == 2 and fields[2][0] == "A":
                    with pytest.raises(base23.CodecError) as exc:
                        base23.check(*fields)
                    assert exc.value.code == "NONCANONICAL"
                else:
                    assert base23.check(*fields) != case.check


@pytest.mark.parametrize("body_length", range(1, 15))
def test_position_weights_across_all_token_lengths(body_length):
    # Work on components. Changing exactly one digit from B to C increments
    # its numeric value by one and keeps even a 14-letter BODY below BIGINT_MAX.
    for s, a in product(range(1, 5), repeat=2):
        digits = "B" * (s + a + body_length)

        def checksum(letters, s=s, a=a):
            check = base23.check(letters[:s], letters[s : s + a], letters[s + a :])
            return base23.ALPHABET.index(check)

        before = checksum(digits)
        weights = []
        for pos in range(len(digits)):
            after = checksum(digits[:pos] + "C" + digits[pos + 1 :])
            weights.append((before - after) % 23)
        weights.append(1)  # CHECK
        assert 0 not in weights
        repeated = {
            (i, j)
            for i, j in combinations(range(len(weights)), 2)
            if weights[i] == weights[j]
        }
        assert repeated == ({(0, 22)} if len(weights) == 23 else set())


def test_only_maximum_length_endpoint_swap_in_appendix_a(examples):
    original, swapped = examples["long"], examples["swapped"]
    assert original.text[0] != original.text[-1]
    assert original.text[0] == swapped.check
    assert swapped.text[0] == original.check
    assert original.text[1:-1] == swapped.text[1:-1]
    assert base23.is_valid(original.text)
    assert base23.is_valid(swapped.text)
