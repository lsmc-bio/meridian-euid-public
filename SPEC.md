# Meridian EUID Specification 2.0.0

**Public adaptation by Meridian contributors**  
The deployment reservation annex and installation-specific links have been omitted. This edition conveys no prefix assignments. See [license](LICENSE-SPEC).

**Laboratory identity standard · 13 December 2026**  
Specification revision 2.0.0 · Breaking format change · Software release tracked separately

Scan a tube, read its identifier aloud, write it on a worksheet and find the same record again. The same short string must survive a label printer, barcode scanner, filename, URL, message queue and database without losing a character.

Meridian binds one permanent Enterprise Unique Identifier (EUID) to one identity. The scanner transports the complete key. The receiving system looks up that key in an authorized context and uses the returned record to decide what to do.

```text
<SITE>-<APP>-<BODY><CHECK>
```

Angle brackets mark fields. The printed form contains only uppercase letters and two ASCII hyphens. The final letter is the check.

## Status and scope

**Version 2.0.0** changes the wire contract for new issuers. Meridian 1.0.1 is the preceding release. Adopting this document creates no grant and changes no existing identifier.

**Design decisions** — Use the 23 uppercase letters other than I, O and U. Carry one check letter. Cover the entire positive signed 64-bit range in 1–14 BODY letters. Preserve the exact identifier throughout its life.

**Sequence encoding** uses the shortest Base23 spelling of the allocated integer. The same number can have different spellings in different bases. For instance, decimal `23` has the BODY fragment `Q` in Crockford Base32 and `BA` in this specification. Section 9 explains what an observer can recover.

## Reading guide

| Reader | Start here |
| --- | --- |
| Implementers | Sections 1–6 define conformance, bytes, algorithms and failure results. |
| System owners | Sections 7–11 cover allocation, recovery, privacy, lookup and exchange. |
| Lab teams | Sections 12–13 cover printing, scanning, read-back and exceptions. |
| Reviewers | Section 14 and Appendices A–E cover change control, worked cases, evidence and alternatives. |

[Grammar](#grammar) · [Integer](#integer) · [Checksum](#check) · [Limits](#errors) · [Parsing](#parse) · [Issuance](#issue) · [Lookup](#lookup) · [Printing](#printing) · [Versioning](#version) · [Component vectors](#vectors) · [Label sizing](#fit) · [Alternatives](#alternatives) · [Review](#review)

## 1 · Scope and conformance

Meridian defines the bytes on the label, how to recognize a valid string, who may mint one and which claims a receiving application can make. It applies to physical objects and persistent digital records, including containers, plates, templates, events and relationships.

The terms MUST, MUST NOT, SHOULD, SHOULD NOT and MAY have the meanings in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119.html) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174.html) only when capitalized. Sections 1–14 are normative except for notes, examples and explicitly informative material. Appendix A specifies expected arithmetic results. Appendices B through F are informative.

### Conformance is role-specific

| Role | Required behavior | Cannot establish alone |
| --- | --- | --- |
| Codec | Encode and parse the exact bytes. Enforce field bounds, range and CHECK. | Issuance or record existence |
| Issuer | Hold explicit authority. Allocate once and persist the binding before exposing it. | Permission to act on an object |
| Carrier | Render or transport the complete persisted key, byte for byte. | That the label is on the right item |
| Consumer | Use explicit context and full-key lookup. Act on the authorized record. | An object’s meaning from its spelling |

**CORE-1**  A product claiming conformance MUST state the version, the roles it implements and its supported carriers. A single service can perform several roles. Each role’s requirements apply at its boundary.

**CORE-2**  A conforming codec MUST work offline. A registry, database, issuer secret and network lookup are unnecessary for lexical, range and checksum validation.

**CORE-3**  A consumer MUST treat the whole identifier as opaque. A caller supplies the protocol and task context. A validator may inspect fields to check the contract. An allocator may inspect them to govern issuance. Neither exception grants business meaning.

Outside scope are specimen acceptance criteria, a mandated database layout, network discovery, regulatory identifiers and replacement of partner IDs.

```mermaid
flowchart LR
    G["Provisioned grant"] --> I["Issuer"]
    S["Positive sequence draw"] --> I
    I --> P["Persist key and record"]
    P --> T["Label or message"]
    T --> C["Validate in a declared format"]
    V["Field contract"] --> C
    C --> K["Exact whole-key lookup"]
    A["Caller and task context"] --> K
    P --> K
    K --> R["Authorized record and relationships"]
    R --> W["Workflow decision"]
```

The provisioning path ends at the issuer. A consumer can resolve the key without the registry, an allocator connection or a table of prefix meanings.

<a id="grammar"></a>

## 2 · Alphabet and wire grammar

**FMT-1**  Encode exactly one ASCII string. Its byte length equals its printed character count. The value contains no quotes, terminator, byte-order mark, whitespace, brackets or hidden formatting. The separator is hyphen-minus, byte 0x2D.

This [ABNF](https://www.rfc-editor.org/rfc/rfc5234.html) uses numeric octets to make uppercase mandatory. Unquoted rule names are grammar symbols. The match consumes the entire input.

```abnf
euid    = site %x2D app %x2D body check
site    = 1*4letter
app     = 1*4letter
body    = nonzero *13letter
check   = letter
letter  = %x41-48 / %x4A-4E / %x50-54 / %x56-5A
nonzero = %x42-48 / %x4A-4E / %x50-54 / %x56-5A
```

**FMT-2**  The alphabet below supplies both the legal letters and their numeric values. Positions run from zero on the left through 22 on the right. No alias, digit or lowercase form is valid.

```text
ABCDEFGHJKLMNPQRSTVWXYZ
A  B  C  D  E  F  G  H  J  K  L  M  N  P  Q  R  S  T  V  W  X  Y  Z
0  1  2  3  4  5  6  7  8  9  10 11 12 13 14 15 16 17 18 19 20 21 22
```

| Field | Letters | Meaning at the format boundary |
| --- | --- | --- |
| SITE | 1–4 | Registered allocation namespace. Called DOMAIN in the registry. A may occur first. |
| APP | 1–4 | Owned prefix within a SITE. Called PREFIX in the registry. A may occur first. |
| BODY | 1–14 | Shortest big-endian Base23 spelling of a positive integer. A is valid only after the first letter. |
| CHECK | 1 | Final letter of the third group. A is a legal check value. |

**FMT-3**  The third group MUST contain 2–15 letters. Remove exactly its final letter to obtain BODY. With field lengths s, a and b, the printed length is s + a + b + 3, or 6–25 bytes. A structural match alone does not prove the integer range or check.

Both fields must be present. SITE identifies an allocation namespace. APP identifies an allocation within that namespace. Anyone holding the entire key can use it without knowing who registered either token. A consumer must never assume a physical location, type or application from them.

<a id="integer"></a>

## 3 · Integer encoding and range

Let x be the positive integer drawn from the issuer’s sequence. Encode x directly in Base23. Decoding BODY MUST recover that exact integer. The complete EUID is the external key. A sequence value alone need not be unique across issuers or allocation scopes.

**NUM-1**  The input to the encoder MUST be an exact integer from 1 through 9,223,372,036,854,775,807 inclusive. This is the positive range of [PostgreSQL bigint](https://www.postgresql.org/docs/current/datatype-numeric.html). Reject zero, negative values, fractions, booleans and out-of-range input. No rounding or wrapping.

### Encoding x

```text
MAX = 9223372036854775807
ALPHABET = "ABCDEFGHJKLMNPQRSTVWXYZ"
require 1 <= x <= MAX
out = empty sequence
while x > 0:
    x, d = divmod(x, 23)
    append ALPHABET[d] to out
return reverse(out)
```

### Decoding without signed overflow

```text
require 1 <= length(body) <= 14 and body[0] != 'A'
x = 0
for letter in body:
    d = index of letter in ALPHABET, or reject
    if x > floor((MAX - d) / 23): reject RANGE
    x = 23*x + d
return x
```

**NUM-2**  Use integer division. The bound precedes multiplication so it works even with fixed-width signed arithmetic. Fourteen legal letters can exceed MAX. An implementation MUST reject that result even when the checksum matches.

**NUM-3**  Encode and decode MUST be inverses on the permitted domain. Leading A creates a second spelling and is invalid. An internal A has value zero and MUST be retained.

For example, x = 1,000 gives digits 1, 20, 11 because 1 × 23² + 20 × 23 + 11 = 1,000. The BODY fragment is BXM. Worked fragments in this document are arithmetic examples, never issued labels.

**Representation at rest** — The sequence supplies a number. The formatter produces text. A database can keep both that number and the complete text. Changing the formatter for future allocations does not require re-encoding old keys or resetting a sequence. A SQL routine that generates or validates identifiers is itself a codec and must follow the selected contract.

<a id="check"></a>

## 4 · Check letter algorithm

**CHK-1**  For a valid SITE, APP and BODY, compute one CHECK over all three fields and both boundary locations. Use the same alphabet as the body. A validator MUST compare the presented final letter with the computed letter and reject a mismatch.

Let s and a be the lengths of SITE and APP. The term T encodes one of 16 ordered length pairs. The letters alone determine the running value r. Hyphens do not advance it. Their positions are protected by T.

```text
T = 4 * (s - 1) + (a - 1)
r = 0
for field in [SITE, APP, BODY]:
    for letter in field, left to right:
        d = index of letter in ALPHABET
        r = (5*r + d) mod 23
c = (23 - ((5*r + T) mod 23)) mod 23
CHECK = ALPHABET[c]
```

**CHK-2**  All residues are nonnegative. The final multiplication by 5 is mandatory. It reserves the units position for CHECK. Do not include CHECK in the data loop, multiply T by 5 or map the hyphens to zero-valued letters.

### Boundary term T

| SITE length | APP 1 | APP 2 | APP 3 | APP 4 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0 | 1 | 2 | 3 |
| 2 | 4 | 5 | 6 | 7 |
| 3 | 8 | 9 | 10 | 11 |
| 4 | 12 | 13 | 14 | 15 |

**CHK-3**  An equivalent verifier may process all letters including CHECK in the loop, add T once and require a residue of zero. Use one method. The equivalence follows from 5r + c + T ≡ 0 (mod 23).

**Cost** — The data loop runs at most 22 times and needs one running integer. The largest unreduced loop value is 5 × 22 + 22 = 132. Implementations need no floating point, large tables, network calls or secret for the check.

<a id="errors"></a>

## 5 · Error model and limits

These are guarantees for a change to an otherwise conforming string. Substitutions and swaps refer to letter positions, including CHECK, with the two hyphens fixed. Equal-letter swaps leave the input unchanged.

| Change | Required result or limitation |
| --- | --- |
| Single substitution | Every changed letter is detected. An illegal symbol fails lexical or syntax validation. |
| Adjacent unequal letters | Always detected, including the last BODY letter and CHECK. |
| Any two unequal letters | Through 24 printed bytes, every swap is detected. At 25 bytes only the two endpoints share a weight. |
| Repeated letter read twice as a different repeated letter | Always detected for adjacent letters. Their weights sum to 6 times a nonzero weight modulo 23. |
| Only the hyphens move | Bad grammar fails. If both resulting boundaries are legal and the letters stay in order, T changes. |
| Deletion, insertion, multiple edits or a different valid label | Some pass. The checksum gives no general guarantee for these events. A valid label can be on the wrong item. |

### Why the exception is exact

Number letter positions from right to left with CHECK at position zero. Position i has weight 5^i modulo 23. Since 5¹¹ ≡ −1 and 5² ≡ 2, the order of 5 is 22. All 22 [nonzero weights](https://nms.kcl.ac.uk/simon.salamon/DM/allnotes.pdf#page=89) occur before the first repeats.

A substitution changes the residue by a nonzero difference times its weight. Swapping values u and v at weights a and b changes it by (v − u)(a − b). A product of nonzero residues modulo 23 cannot vanish.

Only 4 + 4 + 14 + 1 yields 23 letters. The first SITE letter and CHECK then both have weight 1. The check detects 252 of the 253 distinct position pairs. That fraction describes pairs. It does not estimate real scanner accuracy. An implementation MUST NOT reject an otherwise valid key simply because it has this length.

A uniform, independent random guess of CHECK for fixed legal data passes with probability 1/23. A deliberate editor can recompute CHECK. Neither figure measures real transcription risk.

**How to interpret 23 positions** — At 23 printed bytes there are 21 letters. At 24 printed bytes there are 22 letters. Both lengths have full unequal-swap coverage. The sole repeated weight appears at 25 printed bytes, when there are 23 letters. The exception concerns a swap between two letters, never a single-letter substitution.

<a id="parse"></a>

## 6 · Parsing and rejection

**VAL-1**  Select the agreed version before reading a value. Validate in the following order. Stop at the first failing stage. Names in the result column are portable diagnostic categories. Libraries may use equivalent typed errors.

| Step | Result on failure | Rule |
| --- | --- | --- |
| 1 | `VERSION` | No supported external version or field contract. Do not infer one from the text. |
| 2 | `CHARACTER` | Require a string or defined ASCII byte sequence. Reject non-ASCII, whitespace, controls, lowercase, digits and all punctuation except ASCII hyphens. Reject I, O and U. |
| 3 | `STRUCTURE` | Require 6–25 bytes, exactly two hyphens, SITE and APP of 1–4 letters, and a final group of 2–15 letters. |
| 4 | `NONCANONICAL` | Separate the final letter. Reject BODY beginning with A, including A alone. |
| 5 | `RANGE` | Decode the entire BODY with the integer bound in Section 3. |
| 6 | `CHECK` | Compute the check from Section 4 and compare it with the final letter. |

**VAL-2**  On success, return the original unmodified string. An inspection API may expose SITE, APP, BODY, CHECK and the decoded integer x. The integer is the allocation value. Consumers MUST use the complete key for lookup and the authorized record for decisions.

**VAL-3**  Do not trim, case-fold, normalize Unicode, replace lookalikes, insert separators, drop scanner bytes by guessing or retry another checksum. The input adapter may remove only explicitly configured transport framing before the codec receives the payload.

### Failure at the bench

If the payload is invalid, keep the field unresolved and allow a rescan or full re-entry. An application MUST NOT turn a rejected scan into a partial match, suggested identity or free-text search. A well-formed key absent from the selected service is a different outcome, covered in Section 10.

<a id="interface"></a>

### 6.1 · Codec interface and cost

These operations define interoperable results. Languages may choose their own names and types. Issuance, owner lookup and scanner framing remain separate from the codec.

| Operation | Result |
| --- | --- |
| `format(site, app, x)` | Validate tokens and integer, encode x, compute CHECK, then join the fields exactly once. This is a pure formatting operation. It creates no issued identity. |
| `parse(text)` | Return the original key, the four parsed fields and exact integer x after every rule passes. Otherwise give the first failure from Section 6. |
| `validate(text)` | Return the original text or a failure. Never return a corrected candidate. |
| `check(site, app, body)` | Accept three legal field values and return one letter. A bare substring with no field boundaries is insufficient. |

### Equivalent structural expression

Where an implementation supports a case-sensitive full-string match, the following expression captures SITE, APP, BODY and CHECK. Use ASCII semantics. A search match or an end anchor that allows a trailing newline is insufficient.

```regex
([A-HJ-NP-TV-Z]{1,4})-([A-HJ-NP-TV-Z]{1,4})-([B-HJ-NP-TV-Z][A-HJ-NP-TV-Z]{0,13})([A-HJ-NP-TV-Z])
```

The expression is a single logical line. Sections 2–4 control if a transcription differs. Range and checksum remain necessary.

### Throughput model, informative

With at most 22 data letters, 10,000 maximum-length checksum calculations per second require 220,000 loop iterations per second plus finalization. Each iteration is a table lookup and small integer arithmetic. Formatting also needs at most 14 divisions. These counts do not estimate server capacity.

Durable writes, allocator contention and network calls can dominate issuance time. Distinguish codec cost, issuance latency and end-to-end scan response when quoting performance.

<a id="issue"></a>

## 7 · Issuance authority

A SITE names an allocation namespace. Its holder manages APP codes within it. An APP belongs to exactly one continuing allocation authority in that SITE. A product name alone does not coordinate independent counters.

**GOV-1**  When using the public registry, take SITE ownership from an explicitly accepted revision of the Meridian registry. A holder may maintain an explicit private APP registry or use hosted prefix records. A public absence does not void a private grant.

**GOV-2**  The owner token `issuer_app_code` is governance metadata. It MUST be a full ASCII match for the expression below. It never appears as a fourth identity field. An issuer may hold many APP codes. Each pair needs its own grant.

```regex
[a-z0-9]+(?:[._-][a-z0-9]+)*
```

| State | SITE consequence | APP consequence |
| --- | --- | --- |
| reserved | Held for its holder. Local policy must explicitly authorize the holder and any issuance. | Holds the pair only. No issuance. |
| assigned | Designated holder can govern APPs under its explicit policy. | Only the named authorized allocator may issue. |
| retired | Close new issuance and preserve history. | No new issuance or reuse. |
| disputed | Suspend new issuance affected by the dispute. | Suspend issuance for the pair. |
| Missing or unknown | No provable authority. Refuse new issuance. | No inferred or inherited right. |

**GOV-3**  Provision the accepted revision, holder policy, exact APP grants and allocator identity explicitly. The public domain list describes availability. The hosted ownership export contains assigned APPs only. Neither replaces local authority. Package examples cannot supply a missing grant.

**GOV-4**  Only a holder-approved registry change merged to main makes a hosted reservation effective. Existing identifiers remain valid after retirement or policy change. Issuers MUST NOT discover or silently update issuance policy during a scan. The existing Z testing reservation stays separate from production.

<a id="allocation"></a>

## 8 · Allocation, durability and recovery

An allocation authority coordinates all writers for a pair. The reference model uses PostgreSQL sequences, as in the [TapDB allocator](https://github.com/Daylily-Informatics/daylily-tapdb/blob/14.2.8/schema/allocator_functions.sql#L138-L167). An equivalent storage engine can conform if it supplies the same uniqueness, persistence and recovery behavior.

| Boundary | Required result |
| --- | --- |
| Authorize | Load the approved SITE, APP and allocator identity. Reject a missing or conflicting authority before issuance. |
| Allocate | Draw one fresh positive integer x from the coordinated sequence. Encode x directly as BODY, then compute CHECK. |
| Bind | Persist the complete key and identity with uniqueness enforced in its authority. Make retry handling part of the same durable decision. |
| Expose | Return, publish or print only the committed identity. Reprints read the saved key. A failed print creates no new identity. |

**ISS-1**  A sequence can be shared across pairs. One pair MUST NOT have independent writers that can emit the same value. Coordinate writers through one allocator or provably disjoint allocations with one ownership history. Enforce exact full-key uniqueness in the authoritative store.

**ISS-2**  Use a durable, positive, [non-cycling sequence](https://www.postgresql.org/docs/18/sql-createsequence.html). [PostgreSQL nextval](https://www.postgresql.org/docs/18/functions-sequence.html) gives concurrent callers distinct draws. Rollbacks and caching can leave gaps. Sequence order is neither a row count nor a commit order. An exhausted range MUST end issuance for that allocator.

**ISS-3**  A retry of the same creation request MUST return its already committed binding when one exists. Use a stable request identity or the owner’s equivalent mechanism. After an uncertain commit, resolve the original operation before allocating again. A conflicting key never overwrites its former object.

**ISS-4**  Backups and failover MUST preserve the namespace, high-water state, retained allocations and idempotency history. If a restore may overlap exposed IDs, suspend issuance for the affected pair until its authority reconciles the ranges. Never reset a counter into issued space.

**Recovery across a format change** — Recover the original key using the durable request binding before applying the current issuance policy to a new draw. A retry after changing the SITE, APP or contract MUST NOT mint a second identity. Old records keep their original provenance. When a service cannot issue safely, it can still resolve previously committed records under its ordinary access policy.

Retiring, voiding or deleting an object cannot release its key. Retain an identity tombstone or equivalent non-reuse record. A replacement object receives a distinct identity with a recorded relationship.

<a id="visibility"></a>

## 9 · Sequence visibility

**ORD-1**  The issuer MUST encode the allocated integer directly using Section 3. It MUST NOT shuffle, encrypt, hash or otherwise remap that value before encoding. For every permitted draw x, decoding the resulting BODY returns x.

**ORD-2**  The encoding is public and reversible. An observer can compute the BODY for the next integer and, given SITE and APP, its check letter. A candidate calculated this way establishes neither issuance nor existence.

**ORD-3**  The sequence value MUST NOT drive routing, access, workflow or interpretation. A gap, an observed high value or a comparison between two values does not establish the number, type or order of committed objects. Use the owner’s records for those facts.

### What adjacent values look like

These examples show BODY fragments only. For successive draws the rightmost digit often advances one letter. The change from N to P skips O. A carry can also increase the printed length.

```text
Sequence value        BODY
         1,000        BXM
         1,001        BXN
         1,002        BXP
       528 → 529      ZZ → BAA
```

**Why direct encoding** — A private permutation could make nearby values harder to predict. It would leave the barcode length and checksum coverage unchanged while adding a key or a stored shuffle to coordinate and recover. The lab’s goal is a compact, speakable identifier without a visible decimal counter.

**Practical limit** — A single busy allocator with few gaps can reveal approximate activity and relative allocation order. Changing the radix cannot hide that information. The owner must authorize every lookup even if the caller supplies a valid EUID.

If a public workflow needs an unguessable link, use a separate access mechanism for that workflow. Preserve the original EUID on the object and in the owner’s records.

<a id="lookup"></a>

## 10 · Lookup and authority

**RES-1**  The service or authorized task selects the lookup context before reading the identifier. A consumer MUST NOT select a system, tenant, workflow, object class, retention policy or access rule from SITE, APP, BODY, CHECK or the decoded number.

| Phase | Input | Action | Output |
| --- | --- | --- | --- |
| Provision | Holder policy | Grant an exact pair | Allocator scope |
| Issue | New request or retry | Bind one complete EUID | Stored object and key |
| Transport | Saved key | Print, scan or transfer | Identical bytes |
| Resolve | Context and full key | Exact lookup under caller authority | Record or explicit failure |
| Act | Authorized record | Use type, state and relationships | Permitted operation |

**RES-2**  A shared directory MAY index the complete EUID to locate an owner. If several sources are possible, use explicit caller context or an exact directory entry. Never derive a partial search key from a token. If no unambiguous route exists, return unresolved.

**RES-3**  Successful validation establishes spelling and check consistency only. Separate unknown, unavailable, unauthorized, ambiguous and resolved results internally. A public endpoint may mask a denial as absence under its access policy. Do not reveal the existence of restricted objects through diagnostics.

**RES-4**  Use the retrieved record for object type and the owner’s authoritative relationships for lineage. A tube and the plate containing it keep their own keys. A well position, copied identifier or shared APP is insufficient evidence of containment or identity.

### If the service is offline

A scanner can validate locally. It can record an unresolved capture if the application permits. It cannot confirm custody, status or authority from spelling. Resume using the original bytes and caller context when the owner is available.

<a id="exchange"></a>

## 11 · Exchange and secondary systems

The canonical value consists entirely of ASCII letters and hyphen-minus. Treat it as a single case-sensitive text value. Preserve it across storage, display, export and re-entry.

| Surface | Transport contract |
| --- | --- |
| SQL and indexes | Use an exact text comparison with capacity for all 25 bytes. Avoid fixed-width space padding, case folding and truncation. Store the complete key. Enforce uniqueness in the relevant identity domain. |
| JSON and APIs | Carry the EUID as a string. Declare 2.0.0 in the field, endpoint, schema or envelope contract. If x must travel separately, use decimal text or a type guaranteed to preserve 64-bit integers. |
| URLs | Use the whole value as one path segment or query value. Decode URI framing once in the transport layer. Pass the exact resulting text to the codec. |
| Filenames | Use the complete key as a basename or delimited field. Keep extensions outside it. Declare a field boundary instead of splitting the filename on every hyphen. |
| CSV and sheets | Use a text column. Use the container’s normal quoting. No leading apostrophe, formula, formatting, line ending or quoting character is part of the value. |
| Messages and logs | Preserve the payload and version context through queues and retries. Limit visibility to authorized recipients. Stable IDs can link records across datasets. |
| Partner references | Store the partner’s namespace and external value separately. Link them through an explicit, typed relationship. Never infer an association from matching substrings. |

**INT-1**  URI letters and hyphen are unreserved under [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986.html). Application frameworks still impose their own routing or case rules. [JSON numbers](https://www.rfc-editor.org/rfc/rfc8259.html) can lose exactness above 2⁵³ − 1 in common implementations. Passing the EUID as text avoids this issue.

**INT-2**  Meridian is an enterprise key. Raw Code 128 or Data Matrix carrying it MUST NOT be described as a [GS1 identification key](https://ref.gs1.org/standards/genspecs/) or GS1 carrier. Preserve external GS1 identifiers, their application identifiers and original meaning independently.

### 11.1 · Privacy and failure boundaries

**SEC-1**  An EUID MUST NOT contain a patient identifier, accession, date, assay, destination, priority, workflow status or other operational metadata. Do not derive its integer from personal or vendor identifiers. SITE and APP can reveal which authority reserved a namespace.

**SEC-2**  Possession of a key is insufficient to authorize access or prove origin. An attacker or typist can supply a different valid value. Authenticate the actor and authorize the operation using the owner’s record and normal access policy. CHECK supplies no signature or confidentiality.

**SEC-3**  BODY exposes the allocated integer. Observers may estimate activity or predict nearby values. Readers MUST NOT infer object count, chronology or priority from the identifier. Gaps, shared counters and commit order can all affect those inferences.

**SEC-4**  Treat a persistent key as linkable. A stable filename can connect two exports even when no personal attribute is encoded. Keep sensitive context out of public registry records. Apply the owning system’s existing data-handling rules to logs, scans, filenames and exports.

### Four separate questions

| Question | Who can answer it? | What a positive result means |
| --- | --- | --- |
| Is the text valid? | Local codec | Syntax, integer and check agree. |
| May this writer issue? | Holder policy and provisioned allocator | This specific authority controls the allocation. |
| Does it exist? | Exact authorized lookup | The owner has a binding for this complete key. |
| May this action proceed? | Workflow and object owner | The actor, record and relationships meet the task requirements. |

For example, a package may resolve correctly while a receiving task expects a tube. Keep the package identity. Determine whether the requested action applies from the record and its relationships.

<a id="printing"></a>

## 12 · Printing and barcode carriers

**LAB-1**  A printed label MUST use the full committed EUID. The decoded symbol and visible line MUST contain identical characters, including both hyphens and CHECK. If several symbols carry this EUID they must agree. Keep framing, other identifiers and descriptive text outside the payload.

**LAB-2**  The laboratory profile supports Code 128 Set B for linear readers and Data Matrix ECC 200 for area imagers. A deployment MUST declare which it can produce and consume. Select a carrier by usable space, reader capability and media. Never shorten the key to fit.

| Parameter | Code 128 B | Data Matrix ECC 200 |
| --- | --- | --- |
| Zebra ZPL | ^BC with Set B and plain data. Avoid GS1 and automatic numeric semantics. | ^BX with quality 200. Use square, whole-dot modules and raw data. |
| Payload | One symbol character per Meridian byte, plus carrier overhead. | ASCII mode can use one data codeword per Meridian byte. Other encodings must recover the same bytes. |
| Clear space | At least ten narrow modules at each end. | At least one module on all four sides. |
| Reader | Compatible linear scanner or imager. | A reader that decodes Data Matrix. A linear-only reader cannot substitute. |

The printer’s [Code 128 symbol check](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-zpl-zpl-commands/r-zpl-bc.html) and [Data Matrix error correction](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-zpl-zpl-commands/r-zpl-bx.html) serve the carrier. Neither replaces CHECK, which also protects manual entry. A printer’s own check symbol must never appear as an extra displayed letter.

**LAB-3**  Keep text and other marks out of quiet zones. Preserve an unclipped, unbroken line of text. Report a fit failure if the selected template is too small. A different layout requires explicit selection. Do not shrink bars below the supported module size.

Physical design. On a tube, account for curvature, overlap, caps, glare and the reader’s line of sight. On a plate, account for the short edge, rim and neighboring labels. Ribbon, temperature, moisture and handling affect contrast. Appendix B shows why the character limit alone cannot establish fit.

<a id="human"></a>

## 13 · Human use and exceptions

The normal path is a scanner. Occasional conversation, handwriting and keyboard entry must preserve the same key without requiring a person to understand how it was allocated.

### Readable and speakable labels

**LAB-4**  Use uppercase, upright text with open counters, a visible foot on L, a visible tail on Q and a distinct crossbar on G. Disable ligatures. Use modest positive spacing and keep hyphens visible. Avoid condensed text when it closes openings or joins strokes.

On Zebra devices, resident scalable [Font 0](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-zpl-font-barcodes-fonts-andbar-codes/r-zpl-font-barcodes-font-matrices.html) is a starting point. Where a licensed, installed font is available, compare an upright monospaced face such as DejaVu Sans Mono. Inspect C/G, P/R, F/E, V/Y, Q and the spacing of adjacent strokes on the actual media. Font names alone do not establish legibility.

**LAB-5**  When staff must dictate an ID, say one letter at a time, say “dash” at both printed separators and read the final check letter in the last group. For an uncertain sound, spell it with the team’s agreed phonetic words. The receiver should read the entire key back, including CHECK. Never infer an omitted letter.

### Exception handling

| Observed condition | Expected response |
| --- | --- |
| Scanner adds a terminator | The configured adapter splits one framed message. A terminator inside the payload is invalid. Never call a generic trim function. |
| Unclear written letter or failed check | Rescan the original or re-enter the full visible line. If it remains uncertain, leave the item unresolved. No nearest-match substitution. |
| Valid ID, unexpected object | Keep the scanned value. Stop the affected action and consult the authoritative record and physical context. Do not substitute a key suggested by the task. |
| Damaged or misapplied label | Establish the correct identity through the owner’s existing process. Reprint the persisted key for that same object. A replacement physical object keeps a distinct identity. |

### 13.1 · Instrument and reprint behavior

A scan adapter separates the device protocol from the identifier. Configure its payload framing and the expected input family explicitly. A single station may accept several types of identifier through distinct tasks.

| Input source | Adapter responsibility | Consumer responsibility |
| --- | --- | --- |
| Keyboard wedge | Capture one complete framed message. A configured Enter key may end the event. | Validate the raw field. Disable automatic case conversion and fuzzy selection. |
| Serial or USB imager | Remove a declared symbology header or line terminator only as framing. | Keep the same payload bytes. Reject a missing or ambiguous frame. |
| Camera or OCR | Present a complete candidate without substituting similar glyphs. | Treat uncertainty as unresolved. A check is not a spelling autocorrector. |
| Manual dictation | Read the two boundaries, all letters and the attached check. | Use exactly the same validator as the scanner. |
| Multi-code label | Select the expected carrier or explicit task. | If two representations of one key disagree, do not choose by guessing. |

### Label lifecycle

**LAB-6**  Bind a print request to the committed identity. Print failures are delivery failures. A retry or replacement label for that same object MUST use the original EUID even if the owner’s APP assignments have changed.

**LAB-7**  For a physical handoff, use the actual record and its established relationships. A screen showing a plausible object type cannot resolve a conflicting label. Preserve both observations and refer the discrepancy to the owner.

An instrument profile should identify its supported media, head density, usable width and height, module size, visible font and scanner mode. The dimensions in Appendix B are design estimates. No physical performance claim is made here.

<a id="version"></a>

## 14 · Versioning and change control

**VER-1**  Bind a reader to an explicit format contract. An API schema version, dedicated column, import manifest or selected task can supply it. A naked scan shared across versions with no declared context is unresolved. Reader selection MUST NOT depend on the leading letter or a successful checksum guess.

| Contract | Printed organization | Checksum and handling |
| --- | --- | --- |
| Earlier v2 wire form | Two hyphens. CHECK attached. | Crockford Base32. Earlier MOD 32 omitted boundaries. Preserve original spelling. |
| 1.0.0 and 1.0.1 v3 issuance | Three hyphens. Separate CHECK. | Each hyphen has value zero and consumes an alternating factor. The 1.0.1 reader also accepts historical v2. |
| Specification 2.0.0 | Two hyphens. CHECK attached. | Letters only. Use the entire field-length-aware MOD 23 rule. No legacy decoding path. |

**VER-2**  The historical term “v2” names an older wire shape. It does not mean specification 2.0.0. Two hyphens are insufficient to identify either. Do not rewrite, strip or insert a separator in a persisted key. Existing systems keep their records and readers.

**Mixed collections** — A system may use an externally scoped, exact full-key index to retrieve a stored format declaration before invoking the corresponding validator. Such an index lookup is a metadata operation. It establishes no action authority. Reject an ambiguous result. A system with neither a declared contract nor an authoritative binding returns unresolved. Never probe multiple algorithms to see which succeeds.

**VER-3**  When several issuers share a lookup domain, grants and persisted keys MUST remain unambiguous across generations. Use disjoint pairs or explicit external scope. The first letter of a SITE never selects a version. Even a disjoint allocation does not make prefix routing permissible.

**VER-4**  Changes to accepted bytes, alphabet order, token bounds, BODY range, checksum inputs, arithmetic or interpretation of persisted keys require a new major version. Compatible additions may use a minor version. Corrections that change no accepted value may use a patch.

**VER-5**  A published revision MUST identify a matching grammar, component vectors, carrier profile and change history. Record the governing registry revision independently. Adopting the specification, releasing software and making a grant are separate events.

**Release boundary** — This contract specifies behavior. It makes no claim about which package, service, printer configuration or production issuer has adopted it.

<a id="vectors"></a>

## A · Worked conformance cases

These examples describe values and arithmetic, without creating live identifiers. They give independent implementers expected results. They do not report executed tests. Indices are zero-based and the running residue excludes CHECK. The [machine-readable component vectors](test-vectors/base23-2.0.0.json) use decimal strings for integers so that a JSON number parser cannot round the largest values.

### A.1 · One complete calculation

Take length 2 for SITE and 3 for APP. Use numeric digits [10, 11] and [0, 20, 6]. The input integer 1,000 encodes to [1, 20, 11]. The boundary term is 4 × (2 − 1) + (3 − 1) = 6.

| Field | Digits | Running r after each | End r |
| --- | --- | --- | --- |
| SITE | 10, 11 | 10, 15 | 15 |
| APP | 0, 20, 6 | 6, 4, 3 | 3 |
| BODY | 1, 20, 11 | 16, 8, 5 | 5 |

```text
5 × 5 + 6 = 31       31 mod 23 = 8
c = 23 − 8 = 15      ALPHABET[15] = R
(5 × 5 + 15 + 6) mod 23 = 0
```

The check protects the two allocation fields as well as BODY. Swapping the final BODY digit 11 and CHECK value 15 changes the residue by (15 − 11) × (5 − 1) = 16 modulo 23. Reject the swap.

### A.2 · Boundary and limit cases

| SITE digits | APP digits | x | T | r | CHECK |
| --- | --- | --- | --- | --- | --- |
| [0] | [0] | 1 | 0 | 1 | 18 → V |
| [0] | [1, 2] | 1 | 1 | 13 | 3 → D |
| [0, 1] | [2] | 1 | 4 | 13 | 0 → A |
| Four zeros | Four zeros | 23¹³ | 15 | 21 | 18 → V |
| Four zeros | Four zeros | MAX | 15 | 19 | 5 → F |

Rows two and three contain the same ordered letters. Moving one boundary changes only T. In the fourth row, exchanging the first zero with the final 18 preserves the check because their weights are identical. The resulting structural value still says nothing about a registered pair.

For the fourth row, the swap changes SITE digits from `[0,0,0,0]` to `[18,0,0,0]` and changes the check from 18 to 0. BODY is untouched. Both residues are zero after finalization. This is a concrete limit of the one-letter check, independent of namespace availability.

### A.3 · Canonical values and rejection

| Integer x | BODY fragment | Length |
| --- | --- | --- |
| 1 | `B` | 1 |
| 22 | `Z` | 1 |
| 23 | `BA` | 2 |
| 528 | `ZZ` | 2 |
| 529 | `BAA` | 3 |
| 1,000 | `BXM` | 3 |
| 1,000,000 | `DPEJG` | 5 |
| 1,000,000,000 | `GTJLNDX` | 7 |
| 2,147,483,647 | `QMQYRKF` | 7 |
| 504,036,361,936,467,382 | `ZZZZZZZZZZZZZ` | 13 |
| 504,036,361,936,467,383 | `BAAAAAAAAAAAAA` | 14 |
| 9,223,372,036,854,775,807 | `VGXEEJNREBKCNC` | 14 |
| 9,223,372,036,854,775,808 | `VGXEEJNREBKCND` | Reject RANGE |

The final row is MAX + 1. Its apparent 14-letter spelling has a legal first digit but cannot be accepted. An internal zero digit is ordinary data. A leading zero digit is never padding.

### A.4 · Failure examples

| Change to a valid input | First failed stage | Action |
| --- | --- | --- |
| Insert a lower-case letter, digit, space or Unicode dash | CHARACTER | Reject exact payload |
| Remove one hyphen or supply a one-letter tail | STRUCTURE | Request intact value |
| Prepend A to a short BODY | NONCANONICAL | Reject redundant spelling |
| Change only CHECK to a different allowed letter | CHECK | Rescan or re-enter |
| Keep all bytes, but remove the binding in the lookup context | Lookup, after validation | Return unresolved |
| Leave the pair reserved and request new issuance | Issuer authority | Decline issuance |

A shape can remain valid after editing. Neither a structural match nor a check result authorizes a record change. No real laboratory EUID is implied by these fragments.

<a id="fit"></a>

## B · Capacity and physical fit

A b-letter BODY starts at 23^(b−1) and ends at the smaller of 23^b − 1 and MAX. The upper endpoint counts all positive values that fit in b letters or fewer. The final column counts only the values of exactly that length.

| Letters | First value | Last value | Values at length |
| --- | ---: | ---: | ---: |
| 1 | 1 | 22 | 22 |
| 2 | 23 | 528 | 506 |
| 3 | 529 | 12,166 | 11,638 |
| 4 | 12,167 | 279,840 | 267,674 |
| 5 | 279,841 | 6,436,342 | 6,156,502 |
| 6 | 6,436,343 | 148,035,888 | 141,599,546 |
| 7 | 148,035,889 | 3,404,825,446 | 3,256,789,558 |
| 8 | 3,404,825,447 | 78,310,985,280 | 74,906,159,834 |
| 9 | 78,310,985,281 | 1,801,152,661,462 | 1,722,841,676,182 |
| 10 | 1,801,152,661,463 | 41,426,511,213,648 | 39,625,358,552,186 |
| 11 | 41,426,511,213,649 | 952,809,757,913,926 | 911,383,246,700,278 |
| 12 | 952,809,757,913,927 | 21,914,624,432,020,320 | 20,961,814,674,106,394 |
| 13 | 21,914,624,432,020,321 | 504,036,361,936,467,382 | 482,121,737,504,447,062 |
| 14 | 504,036,361,936,467,383 | 9,223,372,036,854,775,807 | 8,719,335,674,918,308,425 |

The 14th letter becomes necessary at 504,036,361,936,467,383. The upper bound comes from the integer domain. It is independent of barcode hardware. A four-letter BODY can represent positive values through 279,840. Value 279,841 takes five letters.

### B.1 · Two-letter SITE and three-letter APP

For the illustrative SITE length of LM and APP length of AXG, add eight characters to BODY. Neither token is reserved by this example. The lengths below follow directly from the sequence value.

| Sequence value | BODY | BODY + CHECK | Full label |
| --- | ---: | ---: | ---: |
| 1,000 | 3 | 4 | 11 |
| 1,000,000 | 5 | 6 | 13 |
| 1,000,000,000 | 7 | 8 | 15 |
| 9,223,372,036,854,775,807 | 14 | 15 | 22 |

### B.2 · Sizing a Zebra label

Use the printable area after accounting for edges, curvature, text and any other fields. These calculations use 8 and 12 dots/mm, common [Zebra head densities](https://www.zebra.com/content/dam/zebra_dam/en/tech-specs/zd621-tech-specs-en-us.pdf#page=2). They model the symbol and its quiet zones only. They are not measurements of a particular printer or stock.

**Linear symbol** — For [Code 128 B](https://standards.iteh.ai/catalog/standards/iso/a1e82dff-aac7-4291-9f42-5240550125b5/iso-iec-15417-2007), each of N data characters, the start and the symbol check take 11 modules each. The stop takes 13. Add ten quiet modules at each end. With d dots per module and density ρ dots/mm, the width is (11N + 55) × d / ρ mm.

**Square symbol** — For [Data Matrix ECC 200](https://gs1ca.org/documents/standards/GS1-DataMatrix-Introduction-and-technical-overview-v.pdf#page=12) in ASCII mode, choose capacity for N data codewords. A 16, 18, 20 or 22 module square holds 12, 18, 22 or 30 data codewords respectively. Add a one-module clear border on each side. Use the actual encoded dimensions if the renderer selects another mode.

| Printed bytes | 128 B at 8 dots/mm | 128 B at 12 dots/mm | Matrix modules | Matrix at 12 dots/mm |
| --- | ---: | ---: | ---: | ---: |
| 11 | 44.0 mm | 29.3 mm | 16 × 16 | 4.5 mm |
| 12 | 46.8 mm | 31.2 mm | 16 × 16 | 4.5 mm |
| 13 | 49.5 mm | 33.0 mm | 18 × 18 | 5.0 mm |
| 15 | 55.0 mm | 36.7 mm | 18 × 18 | 5.0 mm |
| 22 | 74.3 mm | 49.5 mm | 20 × 20 | 5.5 mm |
| 25 | 82.5 mm | 55.0 mm | 22 × 22 | 6.0 mm |

Assumptions are two dots per linear module and three dots per matrix module. Widths are rounded to 0.1 mm. The matrix column gives one side including the border. Quiet zones on the linear symbol are included in both widths.

### A 30 mm edge

At 12 dots/mm, the linear example fits 11 bytes and exceeds 30 mm at 12. For a one-letter SITE and three-letter APP, that change occurs when BODY grows from four letters to five. A square symbol may fit well before its human-readable line does. A 2D imager and enough text space are both needed.

Each saved linear byte removes 11 modules, about 1.83 mm in this example. Matrix sizes change in steps, so deleting one hyphen may save no matrix area.

<a id="history"></a>

## C · Why the contract changed

The design keeps the useful parts of the original Meridian model. An allocator has a durable sequence, the public identifier is compact and the owner retains business facts. The principal changes affect how people read a key, how software detects damage and how a consumer finds the owner.

| Milestone | Problem addressed | Consequence for 2.0.0 |
| --- | --- | --- |
| Early CATEGORY field | A descriptive category invites consumers to interpret a code as object type. | APP is an owned allocation token. The record determines type. |
| 0.4.x | Strict uppercase and a common alphabet made canonical storage possible. A checksum over joined letters lost boundary information. | Keep strict input. Include a length term for both variable-width fields. |
| 1.0.0 | The third hyphen gave readers a separate shape and advanced the MOD 32 weights at all three separators. | Return to two dashes only because the version is supplied externally and T distinguishes all legal partitions. |
| 1.0.1 | A public registry and a holder-controlled APP list separated namespace authority from allocation. Prefix routing remained permitted. | Retain explicit grants. Move every consumer routing choice outside the text. |
| Earlier Base30 idea | Letters plus 3, 4, 7 and 9 retained 13-letter capacity and removed selected digit conflicts. | Drop digits entirely. Prefer simpler dictation and stronger swap coverage with prime-field arithmetic. |

The 0.4.8 contract, release history and 1.0.0 checksum explanation document the earlier behaviors. The alphabet choices in Appendix D explain why this revision chose letters only.

### Why the last swap matters

In the v3 Luhn-style calculation, the final hyphen takes factor 2 and contributes zero. The preceding BODY letter then has weight 1, as does the check. Swapping those letters can pass. Meridian 2.0.0 gives them weights 5 and 1. Its only repeated position weight lies at opposite ends of the longest form.

<a id="alternatives"></a>

## D · Alternatives and tradeoffs

All sizes below use unpadded positional encoding of a positive integer. “Four” and “Five” give the largest values that fit in that many BODY letters or symbols. The maximum length assumes a four-letter SITE, four-letter APP, two dashes and one check.

| Radix | Alphabet choice | Four | Five | Max BODY | Max label |
| --- | ---: | ---: | ---: | ---: | ---: |
| 23 | A–Z except I, O, U | 279,840 | 6,436,342 | 14 | 25 |
| 24 | Remove both members of all six mixed pairs | 331,775 | 7,962,623 | 14 | 25 |
| 25 | A–Z except I | 390,624 | 9,765,624 | 14 | 25 |
| 26 | All uppercase letters | 456,975 | 11,881,375 | 14 | 25 |
| 29 | Letters plus 3 digits | 707,280 | 20,511,148 | 13 | 24 |
| 30 | Letters plus 3, 4, 7, 9 | 809,999 | 24,299,999 | 13 | 24 |
| 32 | Crockford | 1,048,575 | 33,554,431 | 13 | 24 |
| 34 | Crockford plus L, U | 1,336,335 | 45,435,423 | 13 | 24 |

The six mixed pairs were 0/O, 1/I, 2/Z, 5/S, 6/G and 8/B. Removing both members of each from 36 symbols leaves 24, including U and the four digits 3, 4, 7 and 9. It also removes G and B, which existing APP allocations use. Dropping all digits eliminates those six conflicts and preserves B, G, S and Z. Excluding I, O and U leaves 23 letters, including L.

[Crockford Base32](https://www.crockford.com/base32.html) can save a character before the maximum. At a million, four Base32 digits suffice and five Base23 letters are needed. Crockford’s rules tolerate alternate input spellings. Its U exclusion addressed accidental words. Meridian rejects aliases and keeps U out as a deliberate alphabet choice.

The two separators also affect the comparison with the released four-group form. With SITE and APP held constant, a 1,000,000 draw takes an extra BODY letter in Base23 but saves a hyphen. At the signed 64-bit limit, the old 13-symbol BODY and three hyphens occupy the same space as the new 14-letter BODY and two hyphens. Neither comparison implies that all intermediate lengths tie.

### Why choose 23 over 25 or 26?

A field of 25 elements can provide 24 distinct nonzero weights and cover every position. GF(25) requires [extension-field arithmetic](https://webspace.maths.qmul.ac.uk/p.j.cameron/class_gps/cg.pdf#page=5). Ordinary integer remainder modulo 25 has zero divisors. The 25-letter proposal would also restore O and U. Base26 has no corresponding field of 26 elements.

Base29 offers simple prime arithmetic and one less letter at MAX, but reintroduces digits. Base23 keeps all six digit–letter conflicts out and catches every unequal swap for every permitted length except one position pair. Primality alone does not select a good check. The weights matter.

One letter leaves 23 possible check values. In a field of order 23, a linear check has 22 distinct nonzero coefficients. Reusing a coefficient is unavoidable for this family at 23 positions. An extra printed check would cost one more byte on every label, including the shortest. The chosen trade accepts one distant swap at maximum size and protects every adjacent unequal pair.

### D.1 · Legibility and punctuation

### Human factors

Uppercase makes letter height consistent and removes case changes during dictation. It cannot prevent every error. B, D and P can sound alike. A damaged G can look like C. Removing digits removes an entire class of mixed-symbol questions before the user starts spelling.

A published [uppercase identification study](https://pubmed.ncbi.nlm.nih.gov/6238125/) used six observers and brief presentations of single letters. Its confusion matrix describes those conditions. It cannot establish how often a Zebra label, handwriting or a spoken handoff will confuse O with U or I with L.

The 2.0.0 alphabet retains L, excludes I and O, and keeps U excluded by choice. The earlier clinical label profile explains why print settings and context matter. No universal ordering of confusing pairs is assumed.

### Why two dashes

| Option considered | Practical consequence |
| --- | --- |
| Three hyphens | Separates the check visually but costs another character and spoken pause. |
| One hyphen or none | Joining SITE and APP loses their boundary. Distinct pairs can spell the same joined letters. A length mark restores some of the cost. |
| Colon or semicolon | Colon restricts filenames on common platforms. Semicolons complicate delimited text and command handling. |
| Underscore, period or tilde | Underscore can be heard as a dash and can act as an escape in Data Matrix ZPL. Periods can disappear on a label. Tilde has printer command uses. |
| At sign, plus, equals or exclamation | “At” can sound like letters. Plus can become a space in form decoding. More punctuation increases the number of conventions people must remember. |

A conventional [UUID text form](https://www.rfc-editor.org/rfc/rfc9562.html) takes 36 characters. It offers decentralized generation. Meridian chooses coordinated allocation for shorter spoken and printed keys. A plain decimal counter is compact but exposes order. Neither a checksum nor a different radix hides a counter.

<a id="review"></a>

## E · Architecture review and gaps

The following findings concern the 1.0.1 source and the integration boundaries it exposes. They distinguish design risks from operational incidents.

| Assessment | Evidence at the reviewed revision | Effect on the design |
| --- | --- | --- |
| Exceptional | A persisted identity can outlive its issuer’s APP allocation or the application itself. Earlier keys can remain usable without reprinting. | Use a stable full-key binding and permanent non-reuse. Preserve the issuing contract separately. |
| Strengths | The Python codec separates validation from allocation. A local sequence avoids a central call for every ID. | Keep the pure codec and provision registry policy independently. |
| Unremarkable | Integer conversion and typed exceptions are conventional. One parse path decodes BODY twice. | A single pass is sufficient. No measured bottleneck was established. |
| Weaknesses | A dashed layout alone cannot distinguish the old two-hyphen contract from this one. The earlier arithmetic also left an adjacent swap at the tail. | Select the version explicitly and give the two tail letters different weights. |
| Integration gaps | Search, print and scan adapters can normalize input, drop a letter or accept an unexpected carrier before the codec sees it. | Require declared framing, exact transport and an unresolved outcome for invalid captures. |
| Governance gap | The reviewed helper could accept incomplete metadata. A string could be treated as a collection of approval tokens. | Grant membership alone is insufficient. Require explicit ownership and the applicable authorization policy. |

Source anchors include the released Python parser, governance helpers and historical vector notes. A filename containing “v3” identifies a vector-set revision in that history. An implementation must bind its examples to the actual format.

### Emergency conditions

No active incident was established by the prior review. If two objects share a key, a label resolves to a different object or an integration silently changes an identity, stop the affected operation, retain the original evidence and reconcile with the issuing authority. Do not reassign a printed key.

**What remains deployment-specific** — Printer geometry, instrument framing, the source of task context, grants, lookup availability and access controls belong to the deploying organization. A compatible codec cannot certify these properties.
