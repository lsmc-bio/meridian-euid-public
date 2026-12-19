# Integrating Meridian 2.0.0

[Specification](../SPEC.md) · [Python API](../reference-implementations/python/README.md) · [Component vectors](../test-vectors/README.md)

Meridian is a portable identity contract. An issuer owns durable allocation
and an authoritative binding. A reader can work without the issuer’s registry
or sequence. The API boundary supplies the version and authorization context.

## What changes in a SQL-backed issuer

| Layer | Durable fact | Contract for a new allocation |
| --- | --- | --- |
| Sequence | Existing positive BIGINT draws and high-water position | Draw once from the authorized allocator. Preserve the integer. |
| Formatter | Exact spelling at the time of issuance | Encode the draw in Base23 and append the check to BODY. |
| Binding | Immutable complete key, owner, record and original contract | Persist before exposure and enforce exact uniqueness. |
| Retry | Original creation request and its committed result | Recover the same binding across app, site and version changes. |
| Authentication | Principal, tenant, authorized record scope | Keep access scope independent of the active issuance SITE. |
| Exchange | Whole string and declaration of its format | Retain exact bytes through queues, labels, filenames and typed references. |

A SQL trigger can be the issuer. For example, TapDB 14.2.8 contains both a
[Base32 codec and formatter](https://github.com/Daylily-Informatics/daylily-tapdb/blob/14.2.8/schema/tapdb_schema.sql#L745-L920)
and [insert triggers](https://github.com/Daylily-Informatics/daylily-tapdb/blob/14.2.8/schema/tapdb_schema.sql#L1096-L1322).
A Python package update alone leaves those installed functions unchanged.
A database using these routines needs an installation of the new SQL behavior
before it can issue 2.0.0 keys. New databases need the corresponding definitions
in their initial schema. A registry reservation needs neither operation.

No conversion of existing EUIDs, sequence reset, replacement object or label
reprint follows from this standard. Keep the original contract on a durable
binding, an explicitly scoped field or an authoritative import manifest.
Do not overwrite the old decoder in place if callers still rely on its semantics.
A database can retain one integer column and a separate text key. A text
column for multiple contracts must retain the longest value that it already
supports, with at least 25 bytes for new keys. Use exact comparison and
retain 64-bit precision when exposing a number separately.

## Protocol and codec

| Input to the boundary | Contract |
| --- | --- |
| Version | A declared schema, field or binding identifies 2.0.0. An unsupported declaration fails with `VERSION`. |
| Key | Exactly the persisted ASCII string. Adapter framing is separate. |
| Authority | The caller, authorized task and explicit lookup scope. Never inferred from characters. |
| Components | Available to the formatter, parser and allocation policy. Keep them out of workflow decisions. |
| Results | Separate malformed input, missing binding, ambiguous scope, denial and unavailable owner. Avoid leaking denied objects. |

Use [Section 6](../SPEC.md#parse) for error order. Reject malformed text
before looking for spelling alternatives. Never feed it to free-text search.
For foreign references, retain the issuing authority and complete key on a
typed external reference, with an authoritative relationship to the local
object. Copied string fields and labels have no independent relationship authority.

## Event identity

Use an EUID when the issuing system commits to keeping a record independently
addressable over its lifetime. A durable event can meet this requirement.
Publishing a message about that event does not, by itself, create a new
governed object. This guidance applies [Section 1](../SPEC.md#1--scope-and-conformance)
and the [allocation and retry rules](../SPEC.md#allocation).

| What needs an identity? | Which identity to keep | What happens on retry? |
| --- | --- | --- |
| Physical item or governed digital record | Its persisted EUID and declared format | Recover the committed binding for the same creation request. |
| Durable event that the owner must retrieve, cite or audit independently | Its own EUID if the owner governs it as a first-class record. Link the affected object through the authoritative relationship. | Replaying the same event retains its binding. A distinct event gets its own identity even when it concerns the same object. |
| Notification or queue message | The producer's message ID and an explicit reference to the subject | Preserve the logical message identity across redelivery. Two different messages can refer to the same subject. |
| Attempt, acknowledgment or receipt | The transport's attempt or receipt ID | The transport can record another attempt or receipt without allocating another subject EUID. |
| Label request or reprint | The print system's job ID and the original object's full EUID | A new print job uses the original object key on the label. |

For example, a lab records one transfer and publishes it to two destinations.
One destination acknowledges immediately. The other acknowledges after a retry.
The record still describes one transfer. The two deliveries have separate
outcomes, and the retry changes neither the transfer identity nor its subject.

```mermaid
flowchart LR
    O["Existing object"] --- E["One recorded transfer"]
    E --> M["Logical notification"]
    M --> A["Destination A · delivered"]
    M --> B["Destination B · first attempt"]
    B --> C["Destination B · retry acknowledged"]
```

The diagram shows delivery activity. Only the owning system records durable
relationships. Preserve the complete key, its source and its declared format
when crossing a protocol boundary. An EUID alone is a poor deduplication key
for messages because one object can have many events.

An event protocol may choose UUIDv7 or another machine identifier. It owns
the representation, storage, indexes, ordering and replay semantics. Meridian
defines no UUID conversion or second wire format. An independently supplied
UUID has no effect on EUID validation, ownership or authorization.

## Existing and new identities in one service

```mermaid
flowchart TD
  C["Authenticated caller and task"] --> D{"Format declared?"}
  D -->|Yes| V["Use that exact contract"]
  D -->|No| I["Scoped exact-key index for a stored declaration"]
  I -->|One binding| V
  I -->|Absent or ambiguous| U["Unresolved"]
  V -->|Rejected| U
  V -->|Valid| K["Resolve the complete key in that scope"]
  K -->|Record and permission| A["Use record facts and lineage"]
  K -->|Unavailable or denied| U
```

An index that supplies a declaration is a separately provisioned authority.
A consumer without that index or a field contract cannot infer the version.
This matters because one historical format and 2.0.0 both have two dashes.
A field declared as 2.0.0 always uses exactly that algorithm, even on failure.

When new issuance is paused, retain the ability to read and reprint every
key already exposed. A writer may remain disabled while lookup is available.
A reader limited to the old format cannot safely replace a reader responsible
for new labels. Keep the committed binding, allocator state and access policy
intact throughout recovery.

## Copies and migrations

A historical copy keeps the stored SITE, issuer, identifier and declared
version when a database moves. Use [the namespace comparison](../reference-implementations/python/README.md#restoring-existing-identities)
on the authenticated source and destination metadata. The storage owner
retains lineage and keeps the copy isolated from allocation.

Moving a writer is a separate operation. Fence the old writer, preserve
reservations and allocation high-water marks, and apply the current grants
at the destination. An independent writer needs its own assignments.

## Registry boundary

A SITE record identifies the namespace holder. An APP grant binds the
specific pair to the authorized allocator. Provision the accepted registry
revision, exact pair, owner and holder policy outside the codec. The
[Python reference guide](../reference-implementations/python/README.md#provisioning-and-ownership)
defines the assignment input. A valid letter, a domain reservation,
a same-named token in a different SITE or an example shipped in a library
cannot establish that grant.

### Select the three inputs

| Input | Source | Decision it supports |
| --- | --- | --- |
| Public SITE index | A `domains` list with `registry_version` equal to `"0.1.1"`. | Which SITE names are held or unavailable in that revision? |
| Local holder policy | The operator provisions a `domains` map keyed by SITE with an explicit state, holder and applicable environment restrictions. | Is this allocator permitted to use the selected SITE here? |
| Assigned APP export | A version `"1"` ownership map from the accepted revision or an explicitly authorized private export. | Which continuing allocator holds this exact SITE and APP grant? |

The file formats follow registry 0.3.2.
Record the actual approved revision with the installation. No code fetches
it automatically. The index reports SITE availability. A writer needs
both a local policy decision and a matching assignment. Absence from the
assignment export can mean reserved, retired, disputed or privately managed.
Only the holder can settle a claim.

## Public label handling

Public labels must contain printable characters. The reader rejects an
entire index when any public holder label contains a character that fails
Python's `str.isprintable()`. A failed query supplies no availability
decision. The [command-line contract](../reference-implementations/python/README.md#command-line)
distinguishes that error from an available or occupied site.
