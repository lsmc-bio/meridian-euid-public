# Meridian 2.0.0 laboratory label profile

[Sections 12 and 13](SPEC.md#printing) govern printing, capture and human
handling. The [physical sizing appendix](SPEC.md#fit) gives the assumptions
behind these estimates. A label communicates an identity. Clinical status,
custody and permission come from the authorized record.

## Choose the carrier for the station

| Decision | Linear path | Area-imager path |
| --- | --- | --- |
| Symbology | Code 128 Set B, plain data | Square Data Matrix ECC 200, plain data |
| Zebra ZPL | `^BC` with Set B | `^BX` with quality 200 |
| Quiet zone | At least 10 narrow modules at each end | At least 1 module on each side |
| Reader | Code 128 scanner or imager | Data Matrix imager |
| Sizing | N bytes use 11N + 55 modules including margins | Use the actual rendered symbol dimensions plus the clear border |

The carrier encodes the saved ASCII bytes, including both dashes and CHECK.
Do not use GS1 framing or print a carrier’s internal check as another letter.
For both carriers on one label, use the same committed key. Keep other
identifiers in distinct fields and declare which field a station captures.

At 12 dots/mm, two dots per linear module and three per matrix module, an
11-byte key needs about 29.3 mm of linear width or 4.5 mm per side for a
square symbol. A 25-byte key needs about 55 mm or 6 mm respectively.
Those figures exclude the human-readable line. A 30 mm edge cannot carry
every valid linear payload at those settings. A queue configured only for
a linear reader cannot silently substitute a square barcode.

Record the selected template, usable print area, head density, module size,
media, ribbon, font and scanner mode as part of the station configuration.
Account for cap and label overlap, curvature and glare on tubes. Allow for
plate rims and adjacent labels. A PDF rendering does not establish scan
performance on the physical stock. Report a fit problem without cropping,
wrapping or abbreviating the key.

## Make the visible line usable

Use one upright uppercase line. Start with resident Zebra scalable Font 0
or an installed, licensed monospaced face such as DejaVu Sans Mono.
Look for a foot on L, a tail on Q, a crossbar on G and space between
neighboring strokes. C/G, P/R, F/E and V/Y may be difficult at low
resolution. Disable ligatures and avoid tightly condensed lettering.
The alphabet excludes I, O, U and digits. No font eliminates every ambiguity.

For dictation, say each letter and both dashes. Include the check at the end
of the last group without adding a pause that sounds like another separator.
Use the team’s phonetic spelling convention for uncertain sounds. Read back
the entire key. A partial phrase can help a conversation but cannot select
a record.

## What to do at the bench

| Observation | Response |
| --- | --- |
| Scanner sends a configured prefix or terminator | Remove exactly that message framing in the device adapter. Preserve every payload byte. |
| Invalid, clipped or uncertain input | Rescan or re-enter the full line. Leave unresolved if it still fails. Avoid trimming, autocorrection and fallback to search. |
| Both symbols decode but disagree | Keep both observations and stop the affected handoff. Resolve the discrepancy with the owner. |
| Correctly spelled key, unexpected record | Use the authorized object, lineage and task context. Do not silently substitute the expected item. |
| Owner is unavailable | Keep an unresolved capture only where the existing process permits it. No custody transition follows from a local checksum. |
| Printer retry or damaged label | Reprint from the committed binding. Preserve the previous key and spelling even after a format change. |
| Replacement physical item | Allocate a distinct identity through the owner and preserve the relationship to the earlier item. |
