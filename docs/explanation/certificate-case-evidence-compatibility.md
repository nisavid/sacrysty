# Certificate-case evidence compatibility proposal

The source candidate proposes separate inert certificate-case record families
while preserving the current signing contract. [ADR 0007](../adr/0007-certificate-case-evidence.md)
fixes the accepted rule and matrix; the exact new schemas remain proposals
pending their owning review and normative maintainer approval.

## Existing consumers

`signing-result` v1 and the public-record envelope retain their existing
shapes. The new families do not silently extend either consumer. A consumer
must explicitly adopt the reviewed certificate-case family and verify its
classification and typed source/lifecycle joins before relying on it. This
slice admits only authored `inert-source-proposal` records; it supplies no
observational record support or migration evidence for runtime consumers.

The direct-check limits and the record joins bound only the inert
certificate-case v1 proposal inputs: the bundle and its seven schemas. An
earlier draft of those records, with flat construction members or inspection
rows without `family`, `subject`, `control`, and `capability`, no longer
validates. No accepted record used that shape, so nothing migrates, and the
identifiers stay at v1. Changing a limit renews the affected reviews.

The umbrella `revoked-or-expired-certificate` row remains reserved, without
expected/evidence fields. The six proposed rows do not activate that umbrella.
`support_commitment` stays `none`. Proposed exits, counts, and rejection
categories are expectations, not results from named binaries.

Shared profile registries, cases manifest, indexes, and conformance entrypoint
receive coordinator-owned integration patches. This candidate does not
independently modify or activate them. Root Cargo files and FIDO's assigned
surfaces remain outside the certificate allocation.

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
the whole-second UTC instants/window in ADR 0007. Signatures made before status
change, soft-revocation recovery, verification-time eligibility, and boundary
comparisons require later separately reviewed increments.

## Acceptance and later consumers

The seven owner-authorized source-check families exercise only source and
inert records. A receipt must identify exactly what ran, its inputs, sources,
effects, output, and exit status. It establishes neither cryptographic nor
process compatibility. Authored tests with no execution supply no receipt.

All nine blockers remain. Source completion requires synchronized schemas,
producer/inspector/validator/profile/registry/manifest/test/document sources,
complete inventory, the broader builder/lock work, authorized receipts, clean
current implementation and affected specialist reviews, a compatibility
decision, and explicit normative maintainer approval. Changes to source or
evidence dependencies renew affected passes.

Before dependent use, `capturing-agent-procedures` requires loading the exact
accepted plan and answers, facts/errata, source inventory/revision, current
reviews, actual authority, and maintained procedure sources. Later builds,
material generation, signing, sqv observations, process/cleanup runs, genesis,
admission, qualification, and publication require separate authority and
their own evidence. No private deployment lock or accepted adopter state is
changed by this proposal.
