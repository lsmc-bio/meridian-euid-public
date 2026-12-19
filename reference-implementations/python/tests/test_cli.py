"""In-process CLI behavior using the approved Appendix A components."""

import json
from importlib.metadata import version

import pytest

from meridian_euid.cli import main


def test_package_version_is_the_installed_release(capsys):
    with pytest.raises(SystemExit) as exit_status:
        main(["--version"])
    assert exit_status.value.code == 0
    assert capsys.readouterr().out == f"meridian-euid {version('meridian-euid')}\n"


def test_validate_returns_exact_input(examples, capsys):
    case = examples["worked"]
    assert main(["validate", case.text]) == 0
    output = capsys.readouterr()
    assert output.out == case.text + "\n"
    assert output.err == ""


def test_parse_maximum_preserves_bigint_as_text(examples, capsys):
    case = examples["maximum"]
    assert main(["parse", case.text]) == 0
    parsed = json.loads(capsys.readouterr().out)
    assert parsed == {
        "spec_version": "2.0.0",
        "canonical": case.text,
        "site": case.site,
        "app": case.app,
        "body": case.body,
        "check": case.check,
        "x": "9223372036854775807",
    }


@pytest.mark.parametrize("case_name", ["short", "worked", "maximum", "right"])
def test_encode_and_compute_check(case_name, examples, capsys):
    case = examples[case_name]
    allocation = ["--site", case.site, "--app", case.app]
    assert main(["encode", str(case.x), *allocation]) == 0
    assert capsys.readouterr().out == case.text + "\n"
    assert main(["compute-check", case.body, *allocation]) == 0
    assert capsys.readouterr().out == case.check + "\n"


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (["validate", "abc"], "CHARACTER"),
        (["parse", ""], "STRUCTURE"),
        (["encode", "0", "--site", "L", "--app", "A"], "RANGE"),
        (["encode", str(2**63), "--site", "L", "--app", "A"], "RANGE"),
        (["compute-check", "AB", "--site", "L", "--app", "A"], "NONCANONICAL"),
    ],
)
def test_cli_rejection_has_stable_code_and_no_output(args, code, capsys):
    assert main(args) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert result.err.startswith(code + ":")


def test_cli_wrong_check_does_not_echo_the_key(examples, capsys):
    invalid = examples["worked"].text[:-1] + examples["right"].check
    assert main(["parse", invalid]) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert result.err.startswith("CHECK:")
    assert invalid not in result.err


@pytest.mark.parametrize(
    "args",
    [
        ["encode", "1"],
        ["encode", "1", "--domain-code", "L", "A"],
        ["encode", "1.0", "--site", "L", "--app", "A"],
        ["encode", "１", "--site", "L", "--app", "A"],
        ["compute-check", "ABC", "--format-version", "2"],
        ["domain-check", "LABS"],
    ],
)
def test_usage_errors_do_not_select_an_older_contract(args, capsys):
    with pytest.raises(SystemExit) as exit_status:
        main(args)
    assert exit_status.value.code == 2
    assert capsys.readouterr().out == ""


def test_availability_exit_codes(public_index, capsys):
    index = ["--registry-index", str(public_index)]
    assert main(["domain-check", "LABS", *index]) == 1
    assert capsys.readouterr().out == "LABS is reserved for Example Lab.\n"
    assert main(["domain-check", "Q", *index]) == 0
    assert capsys.readouterr().out == "Q is available in this index.\n"


def test_domain_check_rejects_terminal_control_sequences(tmp_path, capsys):
    path = tmp_path / "domains.json"
    path.write_text(
        json.dumps(
            {
                "registry_version": "0.1.1",
                "domains": [
                    {
                        "domain": "D",
                        "status": "assigned",
                        "holder": {
                            "visibility": "public",
                            "public_label": "holder\x1b]52;c;YQ==\x07",
                        },
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert main(["domain-check", "D", "--registry-index", str(path)]) == 2
    result = capsys.readouterr()
    assert result.out == ""
    assert (
        result.err == "REGISTRY: public holder label contains non-printing characters\n"
    )


def test_missing_index_is_configuration_error(tmp_path, capsys):
    args = ["domain-check", "L", "--registry-index", str(tmp_path / "absent")]
    assert main(args) == 2
    result = capsys.readouterr()
    assert result.out == ""
    assert result.err.startswith("REGISTRY:")


def test_bad_index_cannot_return_a_free_site(tmp_path, capsys):
    path = tmp_path / "domains.json"
    path.write_text(
        json.dumps(
            {
                "registry_version": "0.1.1",
                "domains": [{"domain": "D2", "status": "assigned"}],
            }
        ),
        encoding="utf-8",
    )
    assert main(["domain-check", "Q", "--registry-index", str(path)]) == 2
    result = capsys.readouterr()
    assert result.err.startswith("REGISTRY:")
    assert result.out == ""
