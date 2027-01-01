# Next builder and dependency decision

The next source horizon is a conformance-only Rust test-data builder capable
of constructing the two prescribed disposable families and inspecting their
public artifacts. Retain the reviewed source and complete lock here, with
publishing disabled. This is a proposal; no Cargo manifest, source crate,
resolved dependency set, lockfile, executable, or approved build recipe is
present in this slice. Root Cargo.toml/Cargo.lock remain FIDO-reserved.

The accepted construction plan grounds its operations in `sequoia-openpgp`
source at commit `1c9458c45b802bc21f6c7cb357128d6e3d4f49ec`
([certificate builder](https://gitlab.com/sequoia-pgp/sequoia/-/blob/1c9458c45b802bc21f6c7cb357128d6e3d4f49ec/openpgp/src/cert/builder.rs)).
Propose that exact source lineage for the owning review, rather than selecting
an unreviewed current release or inventing cryptographic primitives. A source
commit does not establish a crate archive, executable, backend, or qualified
dependency closure.

The next specialist bundle must decide or return explicit open gates for:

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
   and one-packet isolation joins; accepted validity semantics remain fixed.
5. Exact record producers, inspector/validator joins, source tests and review
   on the same candidate, followed by separate build/material/runtime gates.

Cargo resolution, dependency fetch and lock generation are held. Preparing
this proposal does not permit them. If a complete lock cannot be obtained from
reviewed frozen source inputs without those operations, return the necessary
bounded generation/fetch request before acting. New specialist setup, status,
probe or transfer also requires its existing separate gates; this slice
prepares a local review packet and transfers nothing.

Do not infer a successful construction from these schemas or inert tests.
Signatures, certificates, private keys, fingerprints, build receipts, observed
sqv results, loading closure and cleanup receipts require later actual
evidence under specific authority. The broader approved source outcome stays
incomplete until the builder, complete lock, synchronized source/tests, current
owning reviews, compatibility decision and final normative approval exist.
