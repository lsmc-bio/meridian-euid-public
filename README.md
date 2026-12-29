# Meridian EUID

The [2.0.0 specification](SPEC.md) defines a laboratory identifier and its wire format. The [Python reference implementation](reference-implementations/python/README.md) includes the codec, command line tools and local grant checks. The [integration guide](docs/integration.md) explains ownership at system boundaries. [Conformance vectors](test-vectors/README.md) cover component arithmetic.

See [Reader and issuer responsibilities](docs/dayhoff-guide.md) to distinguish the wire version, implementation release and registry inputs for your task.

## Using this edition

Check out the `3.0.0` Git tag and follow the [Python installation guide](reference-implementations/python/README.md).
The Python package takes its version from Git. The identifier format remains
at 2.0.0. See the [release notes](CHANGELOG.md) for the registry label rule
and the installation settings.

## Deployment

Readers can parse identifiers offline. Issuers need an approved registry revision, a local holder policy and an exact application grant. For issuance at the reserved M site, the installation must also supply the authorized holder via `MERIDIAN_M_RESERVED_HOLDER`. The Python grant check compares it with both the request and the local policy. The test fixtures grant no real authority.

## Attribution and changes

Adapted from the work of the Meridian contributors, specification 2.0.0 and Python reference implementation 2.1.0. The public edition includes the public label fix and omits the site-specific annex and hosted registry URL constants. Its examples use a synthetic policy. It retains the original component arithmetic, reservation checks and approval requirements.

[CC BY 4.0](LICENSE-SPEC) covers the specification and vectors. The [MIT license](reference-implementations/python/LICENSE) covers the Python implementation.
