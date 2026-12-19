# Meridian changes

## 3.0.0

The wire specification remains **2.0.0**. The Python implementation builds on
the 2.1.0 reference package. These changes do not reassign sites or alter
previously issued identifiers.

* Retain `assert_historical_copy` and the 0.3.2 reference revision from
  the 2.1.0 package. A namespace comparison cannot grant allocation rights.
* Public holder labels must pass Python’s `str.isprintable()`. The registry
  loader rejects an invalid index before answering any query. The formatter
  applies the same rule to records supplied directly by a caller.
* Provision the index and ownership files for the chosen revision. This
  edition omits hosted URLs and the site-specific reservation annex. The
  index schema version remains `0.1.1`.
* Set `MERIDIAN_M_RESERVED_HOLDER` independently when provisioning an
  allocator for the reserved M site. The request and policy must match
  that holder. Reading an existing identifier requires no allocator setting.

The [specification](SPEC.md), [component vectors](test-vectors/README.md),
[laboratory profile](meridian_clinical_lab_profile.md) and
[integration guide](docs/integration.md) describe the corresponding contract.
