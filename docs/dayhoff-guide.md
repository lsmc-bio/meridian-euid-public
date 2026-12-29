# Reader and issuer responsibilities

When a service receives a stored identifier, it needs the declared wire contract and a way to ask the record owner about that exact key. A service that creates new identifiers also needs allocation authority. The public edition provides a codec and local policy checks for these distinct tasks.

## Which version goes where?

| Value | Where it belongs |
| --- | --- |
| 2.0.0 | The wire specification for an identifier in this edition. Supply this declaration from the field or protocol. |
| 3.0.0 | The public reference implementation release described in the [release notes](../CHANGELOG.md). |
| Selected registry revision | A provisioning record that identifies the operator’s approved data files. |
| JSON schema version | The format of an individual input file. Several registry revisions can share that format. |

Do not choose a reader by trial decoding. A typed field can declare a contract for every entry, or a mixed collection can provide the declaration for each original binding.

## Which operation is the caller performing?

| Task | Inputs and result |
| --- | --- |
| Read an existing key | Use the declared version and the exact text. The codec can validate the format offline without the allocation files. |
| Resolve a record | The application supplies the owner and authorized task. A valid key may have no binding or may identify a record outside that scope. |
| Carry a reference between systems | Retain the original identifier, issuing authority and version together. Preserve the relationship in the receiving application. |
| Copy existing records | `assert_historical_copy` compares the recorded SITE and issuer across the copy. The storage system protects the original bindings and prevents new issuance in the copy. |
| Allocate a new identifier | The issuer needs the holder policy, authority for the exact SITE and APP, durable allocation state and a stored binding. |

For a reserved M installation, the reference implementation also takes the holder from `MERIDIAN_M_RESERVED_HOLDER`. That setting applies to issuance. A reader of existing records does not need the issuer’s configuration.

## What does a retry recover?

If the issuer committed a record but the caller lost the response, the original creation request identifies the binding to recover. A second transmission of the response can have its own message identifier. The record keeps its existing key.

When a reader reports a malformed value, preserve the distinction between missing version information, invalid text and an unresolved record. Correct the relevant input at its source rather than rewriting an existing key.

[Wire specification](../SPEC.md) · [Integration and event identity](integration.md) · [Python API](../reference-implementations/python/README.md) · [Policy functions](../reference-implementations/python/meridian_euid/governance.py)
