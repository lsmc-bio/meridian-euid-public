# Meridian component vectors

## Specification 2.0.0

[base23-2.0.0.json](base23-2.0.0.json) gives the expected results for
[Appendix A](../SPEC.md#vectors). These are arithmetic components, without
issued identifiers, live grants or claims of executed tests.

| Data | Interpretation |
| --- | --- |
| `integer`, `max_integer` | Exact decimal strings, including the first out-of-range value in the rejection case |
| `body_cases` | Base23 spelling of each number and expected result. `RANGE` rejects the supplied fragment. |
| `site_digits`, `app_digits`, `body_digits` | Zero-based alphabet indices. Keep leading zeros in SITE and APP. |
| `boundary` | The value T for these two token lengths |
| `running_residues` | Value of r after each data digit in order, before the final multiplication and T |
| `check_digit` | Alphabet index of CHECK, including zero where applicable |
| `undetected_endpoint_swap` | The two maximum-length component sets have exchanged endpoints. Both have a valid check. |

A verifier can use the ordered letters including CHECK and add T to the
final residue, or compute the expected letter from the three data fields.
The [standard](../SPEC.md#parse) defines the result for malformed input.

The Python suite reads this same file via a repository symlink in its
test directory. The Python source archive carries the vector contents so
the tests also work independently of a Git checkout. Complete examples
exist only in memory for the Appendix A cases.
