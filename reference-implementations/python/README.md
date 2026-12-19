# Meridian EUID for Python

Meridian identifies a laboratory object or digital record with one short,
permanent lookup key. This package implements the [2.0.0 specification](../../SPEC.md).
It works offline on Python 3.10 or newer. The codec has no runtime dependencies
outside the standard library.

Install this edition from a Git checkout. Set `MERIDIAN_ROOT` to the absolute
path of that checkout. The package derives its version from Git metadata.

```sh
python -m pip install "${MERIDIAN_ROOT:?Set MERIDIAN_ROOT}/reference-implementations/python"
```

This edition combines the 2.1.0 interface with the public label fix. Use `"2.0.0"` as the
wire declaration when calling `require_version`. The distribution version
and wire declaration advance independently.

An independently governed event may have its own EUID. Keep the message,
attempt, receipt and print-job identities in the owning protocol. Retries
and reprints retain the committed subject key. See the
[event identity decision table](../../docs/integration.md#event-identity).

## Read an identifier

The caller supplies a field, protocol or task that already declares 2.0.0.
Choose the reader from that contract. Send the original text to the codec after
the input adapter has separated any explicitly configured scanner framing.

```python
from meridian_euid import base23

def read_key(declared_version: str, text: str) -> str:
    base23.require_version(declared_version)
    return base23.validate(text)
```

Use the entire returned string in the caller’s authorized lookup context.
A valid string can still be unissued, attached to the wrong item or outside
the caller’s authority. Decide what to do from the retrieved record and its
relationships. Never select a service, tenant or workflow using an EUID field.

## Format an allocated integer

```text
<SITE>-<APP>-<BODY><CHECK>
```

The angle brackets mark fields. Each allocation token is 1–4 letters.
The 1–14 letter BODY directly encodes a positive integer through
9,223,372,036,854,775,807. The final letter checks the complete data
and both boundaries. The only punctuation is two ASCII hyphens. Every
field uses `ABCDEFGHJKLMNPQRSTVWXYZ`. L is legal. I, O, U and digits
are excluded. A is the zero digit and cannot begin BODY.

```python
from meridian_euid import base23

def render_allocation(site: str, app: str, draw: int) -> str:
    return base23.format(site, app, draw)
```

The caller owns allocation, uniqueness, idempotency and durable storage.
Only expose the committed key. A reprint reads that saved key. A sequence
value is recoverable and predictable. This format offers no confidentiality.
The check detects every single-letter substitution and every unequal swap
with fixed boundaries through 24 printed bytes. At 25 bytes the first SITE
letter and CHECK can trade places without detection.

## Python interface

The following names are public in `meridian_euid.base23` and re-exported
by `meridian_euid`. All text arguments are Python strings.

| Operation or type | Result |
| --- | --- |
| `require_version(version)` | Accepts exactly the string `2.0.0` |
| `validate_site(site)`, `validate_app(app)` | Original token on success. Syntax alone gives no allocation authority. |
| `format(site, app, x)` | Canonical full text for an integer already allocated by its owner |
| `check(site, app, body)` | Single check letter from the three separate fields |
| `validate(text)` | Unmodified input string or a typed error |
| `parse(text)` | Frozen `Parts(canonical, site, app, body, check, x)`, including the exact Python integer |
| `is_valid(text)` | Boolean result for the 2.0.0 codec |
| `encode_body(x)`, `decode_body(body)` | Reversible, unpadded Base23 component conversion |
| `SPEC_VERSION`, `ALPHABET`, `BIGINT_MIN`, `BIGINT_MAX` | Wire contract and bounds |

Use `parse` directly when inspecting fields. It performs full validation.
`meridian_euid.__version__` reports the installed distribution version.

### Errors

Catch `meridian_euid.EUIDError` for library input and policy errors.
For a `CodecError`, branch on `.code` without interpreting the message.
The first failing stage controls the result.

| Code | Cause |
| --- | --- |
| `VERSION` | The supplied external declaration differs from 2.0.0 |
| `CHARACTER` | Non-string input, forbidden character, whitespace or non-ASCII text |
| `STRUCTURE` | Incorrect length, separators or field sizes |
| `NONCANONICAL` | A leading zero digit in BODY |
| `RANGE` | Invalid numeric input or integer outside the positive BIGINT range |
| `CHECK` | Check letter mismatch |

No trimming, alternate alphabets, automatic corrections or second decoder.
An unknown record after successful validation is a separate lookup outcome.

## Command line

Each command uses the 2.0.0 contract. The environment variables below stand
for caller-supplied values. No example requires inventing an issued label.

```sh
meridian-euid --version
meridian-euid validate "$PERSISTED_EUID"
meridian-euid parse "$PERSISTED_EUID"
meridian-euid encode "$ALLOCATED_INTEGER" --site "$SITE" --app "$APP"
meridian-euid compute-check "$BODY" --site "$SITE" --app "$APP"
meridian-euid domain-check "$SITE" --registry-index "$DOMAIN_INDEX"
```

Validation prints the original text. Parsing emits JSON with `spec_version`,
`canonical`, `site`, `app`, `body`, `check` and `x`. JSON uses a decimal
string for `x` to preserve full integer precision. The encoder and check
commands each print one string. Diagnostics go to standard error.

| Exit | Meaning |
| --- | --- |
| 0 | Success, or a site absent from the supplied index |
| 1 | Invalid codec input, or a site already listed in the index |
| 2 | Command usage or registry error |

The index loader checks every public holder label before answering a query.
A nonprinting character in one label rejects the whole index, even for a
different site. This includes terminal controls, nonbreaking spaces, thin
spaces and zero-width joiners. The CLI writes the error to standard error and
leaves standard output empty. Correct the label in the source registry and
provision its new export. A private label stays out of the description.

## Restoring existing identities

Pass the recorded namespace metadata on both sides of the copy.

```python
from meridian_euid import assert_historical_copy

def compare_copy(source, target):
    assert_historical_copy(
        source_site=source.site,
        source_issuer=source.issuer,
        target_site=target.site,
        target_issuer=target.issuer,
    )
```

An exact match returns `None`. A malformed or changed pair raises an
`EUIDError`. The caller remains responsible for authenticating the source,
preserving records and keeping the copy from issuing new keys. A writer
requires its own [migration and grant decision](../../docs/integration.md#copies-and-migrations).

## Provisioning and ownership

An availability query needs a public index. Allocation needs a local policy
and an assignment export. Reading a key requires none of these. The package
uses the files its caller supplies.

| Input | Shape and use |
| --- | --- |
| Public site index | A `domains` list. `check_domain_availability(site, registry_index_path=path)` reports availability in that snapshot. |
| Local domain policy | A `domains` object keyed by SITE with an explicit `status`. Reserved sites require `reserved_for`. Retired, disputed, missing or unknown authority cannot issue. |
| Assigned APP export | A version `"1"` object. Each `ownership[site][app]` entry contains only `issuer_app_code`. The selected export contains assignments alone. |

Choose and provision the public index and assignment export for the same accepted registry revision. The index format version and the revision are separate. This distribution has no hosted registry URL.

```python
from meridian_euid import load_issuance_registry

def provision(config):
    registry = load_issuance_registry(
        revision=config.accepted_revision,
        domain_registry_path=config.local_policy_path,
        prefix_ownership_registry_path=config.assigned_ownership_path,
    )
    registry.require_grant(
        config.site, config.app, config.issuer_app_code,
        deployment_environment=config.environment,
        reserved_for=config.reserved_for,
        approval_tokens=config.approval_tokens,
    )
    return registry
```

Provision the exact authority and both files together. The revision records
caller-supplied provenance. The library cannot authenticate a local file or
verify a token’s origin. An `IssuanceRegistry` binds the supplied snapshot.
A new revision requires explicit provisioning. A holder can supply an
authorized private assignment map in the same format. No prefix is inherited
from another SITE, even for the same owner. Use the grant check during
provisioning, never to choose a route from a scanned label.

`validate_issuer_app_code` requires a full lowercase ASCII match for
`[a-z0-9]+(?:[._-][a-z0-9]+)*`. Reserved SITE holders must match the
explicit local holder spelling. For M, configure `MERIDIAN_M_RESERVED_HOLDER` with the exact authorized holder independently of the registry input. The grant fails if it is absent or different. Production is declared as `prod` or `production`. Non-production M
requires three distinct, explicitly supplied approval tokens under the existing
policy. A local policy can also specify
`non_production_policy: triple_approval_required` for a site.

`load_meridian_registry_index` and `describe_domain_record` support public
availability displays. `load_domain_registry`, `load_domain_registry_metadata`
and `load_prefix_ownership_registry` read explicit local inputs.
`assert_registered_domain` applies only site policy. A complete grant
requires `IssuanceRegistry.require_grant`. Catch `EUIDGovernanceError`
for policy and registry failures. Its specializations are
`EUIDIssuerAppCodeError` and `EUIDPrefixOwnershipError`.

## Conformance suite

The source distribution includes the Python tests and published numerical
vectors. The suite exercises the public and CLI interfaces, positive BIGINT
bounds, error order, position weights, reservation behavior and provisioned
authority. Complete codec examples are assembled in memory only from
Appendix A. They have no issuance, lookup or object-record meaning.
The wheel contains the library and command-line entry point.

## Moving from 1.x

Moving from 1.x to 2.x changes the wire format and Python interface.
Migrate a client only when it supports the following contract.

| Earlier interface | 2.0.0 |
| --- | --- |
| `encode(integer, prefix, domain_code=...)` | `base23.format(site, app, x)` |
| `compute_check_character(payload, format_version=...)` | `base23.check(site, app, body)` |
| `validate_domain_code` and `validate_prefix` | `validate_site` and `validate_app` |
| Parse dictionary with `domain_code`, `prefix`, `checksum`, `integer` | Typed fields `site`, `app`, `check`, `x` |
| Numeric wire version 2 or 3 | External specification declaration `2.0.0` |
| Package defaults and standalone prefix lookups | Explicitly provisioned registry and exact allocator grant |

Keep historical records with their original contract and owner. The historical
two-hyphen layout is ambiguous with 2.0.0. Never select a codec by dash count,
a leading L, or a checksum attempt. SQL-backed writers also need the matching
server functions before changing issuance. Preserve all prior keys, sequence
state, retries and reprints.

[Integration contract](../../docs/integration.md) ·
[Component arithmetic](../../test-vectors/base23-2.0.0.json) ·
[Laboratory profile](../../meridian_clinical_lab_profile.md) ·
[MIT license](../../reference-implementations/python/LICENSE)
