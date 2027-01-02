# Certificate-case evidence compatibility proposal

The source candidate proposes separate inert certificate-case record families
while preserving the current signing contract. [ADR 0007](../adr/0007-certificate-case-evidence.md)
records the accepted rule, and the specification schema fixes the six cases.
The schemas remain proposals pending their owning review and normative
maintainer approval.

## Existing consumers

`signing-result` v1 and the public-record envelope retain their existing
shapes. The new families do not silently extend either consumer. A consumer
must explicitly adopt the reviewed certificate-case family and verify its
classification and typed source/lifecycle joins before relying on it. This
slice's checker accepts only authored `inert-source-proposal` records; it supplies no
observational record support or migration evidence for runtime consumers.

The direct-check limits and the record joins bound only the inert
certificate-case v1 proposal inputs: the bundle and its seven schemas. No
accepted record exists, so nothing migrates, and the identifiers stay at v1.
Those v1 identifiers are for inert records only; an observed record gets a new
identifier.
Changing a limit renews the affected reviews.

The umbrella `revoked-or-expired-certificate` row remains reserved, without
expected/evidence fields. The six proposed rows do not activate that umbrella.
`support_commitment` stays `none`. Proposed exits, counts, and rejection
categories are expectations, not results from named binaries.

This candidate changes no shared profile registry, cases manifest, or
conformance entrypoint, and adds no index entry. `contracts/README.md` and
`profiles/README.md` say only that its files there are proposals. The root
Cargo files and the FIDO custody adapter's files are unchanged.

## Builder and evidence adoption

Repository retention of reviewed builder source and its complete dependency
lock is an accepted direction. The allocated
`conformance/certificate-case-builder/` directory chooses neither package
structure nor dependencies, features, toolchain, lock-generation method, or
runtime closure. The first slice has no completed builder or lock. Those
choices require a precise later proposal and owning review before the broader
source outcome can be accepted.

The candidate preserves two independent certificate families, the six ordered
cases, the exact public payload, hard revocation without re-legitimation, and
the whole-second UTC instants/window in the
[profile](../../profiles/certificate-case-evidence-v1.md). Signatures made
before status change, soft-revocation recovery, verification-time eligibility,
and boundary comparisons require later separately reviewed increments.

## Acceptance and later consumers

The source checks exercise only source and inert records. They establish neither
cryptographic nor process compatibility.

The blocking review requirements in ADR 0007 remain open. Source completion
requires synchronized schemas,
producer/inspector/validator/profile/registry/manifest/test/document sources,
complete inventory, the broader builder/lock work, authorized receipts, clean
current implementation and affected specialist reviews, a compatibility
decision, and explicit normative maintainer approval. Changes to source or
evidence dependencies renew affected passes.

Later builds, material generation, signing, sqv observations, process/cleanup
runs, genesis, admission, qualification, and publication require separate
authority and their own evidence. No private deployment lock or accepted
adopter state is changed by this proposal.
