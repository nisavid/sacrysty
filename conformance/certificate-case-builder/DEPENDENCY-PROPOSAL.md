# Next builder and dependency decision

The next step is a conformance-only Rust test-data builder capable of
constructing the two prescribed disposable families and inspecting their
public artifacts. Retain the reviewed source and complete lock here, with
publishing disabled. This is a proposal; no Cargo manifest, source crate,
resolved dependency set, lockfile, executable, or approved build recipe is
present in this slice. This proposal leaves the root `Cargo.toml` and
`Cargo.lock` unchanged.

This proposal grounds the construction in `sequoia-openpgp` source at commit
`1c9458c45b802bc21f6c7cb357128d6e3d4f49ec`
([certificate builder](https://gitlab.com/sequoia-pgp/sequoia/-/blob/1c9458c45b802bc21f6c7cb357128d6e3d4f49ec/openpgp/src/cert/builder.rs)).
It proposes that exact source lineage for the owning review, rather than
selecting an unreviewed current release or inventing cryptographic primitives.
A source commit does not establish a crate archive, executable, backend, or
qualified dependency closure.

The next builder proposal must decide, or list as open:

1. Exact source/archive correspondence and dependency version; every selected
   backend, feature, transitive dependency, and source/patch must be explicit.
2. The helper's unpublished crate topology, CLI/specification seam, toolchain,
   target and build recipe, with any root integration requested from its owner.
3. A complete lock and provenance method: source identities, archive checksums,
   dependency graph, features and backend correspondence, retained review and
   source inventory. Never substitute a partial example lock or copied host
   inventory for resolution evidence.
4. Source implementation of key/signature/revocation construction and inspection
   with exact issuer, target, actual signer, time, capability, cross-signature,
   packet position, and one-packet isolation joins; accepted validity semantics
   remain fixed.
5. Exact record producers, inspector/validator joins, source tests and review
   on the same candidate, followed by separate build/material/runtime gates.
6. The OpenPGP key version of both families. RFC 9580 defines version 4 and
   version 6 keys, and this candidate chooses neither. The choice is not
   neutral. The review must check whether the standard allows a version 4
   certificate without a user ID, and `Ed25519` can mean algorithm 27 or, in
   version 4 only, the legacy algorithm 22. The inspection must record the key
   version and the algorithm number.
7. The lowest library version that any build may use. The source commit above
   is release 2.4.0. Seven vulnerabilities published since then affect it,
   RUSTSEC-2026-0609 to RUSTSEC-2026-0615. Release 2.5.0 fixes six of them, and
   [RUSTSEC-2026-0610](https://rustsec.org/advisories/RUSTSEC-2026-0610.html)
   gives 2.6.0 as the first fixed release. That commit grounds the construction
   only: no build may use it or any release without all seven fixes.

Cargo resolution, dependency fetch and lock generation are not permitted yet.
Preparing this proposal does not permit them. If a complete lock cannot be
produced from reviewed, fixed source inputs without them, say so and ask the
maintainer before doing any of them.

Do not infer a successful construction from these schemas or inert tests.
Signatures, certificates, private keys, fingerprints, build receipts, observed
sqv results, loading closure and cleanup receipts require later actual
evidence under specific authority. The broader source outcome stays incomplete
until the builder, complete lock, synchronized source/tests, current owning
reviews, compatibility decision and final normative approval exist.
