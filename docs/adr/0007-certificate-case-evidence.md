# ADR 0007: Certificate-case evidence source candidate

- **Status:** proposed; schema, security, cryptographic, and method review and
  explicit normative maintainer approval remain pending
- **Owning issue:** [Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3)
- **Scope:** inert evidence records and source validation; no constructed
  certificate, signature, tool observation, or accepted implementation

## Proposed capability

Give reviewers an exact source grammar for the six certificate-status cases
without treating authored records as execution evidence. The candidate proposes
separate versioned specification, result, inspection, diagnostic, provenance,
and lifecycle families under
`io.nisavid.sacrysty.certificate-case-{specification,result,inspection,diagnostic,provenance,lifecycle}/v1`.
In this slice every record is an `inert-source-proposal`. Result-shaped and
inspection-shaped records describe constraints to review; they report no
observation and support no admission.

Schema sources are allocated under
`conformance/certificate-case-builder/schemas/` as
`definitions-v1.schema.json`, `specification-v1.schema.json`,
`result-v1.schema.json`, `inspection-v1.schema.json`,
`diagnostic-v1.schema.json`, `provenance-v1.schema.json`, and
`lifecycle-v1.schema.json`. The authored bundle is
`fixtures/certificate-case-evidence/inert-bundle-v1.json`. The proposed
standard-library validator exposes strict byte loading, canonical serialization,
single-record validation, and bundle joins through `load_record(bytes)`,
`canonical_bytes(value)`, `EvidenceValidator.validate_document(record)`, and
`validate_bundle(bundle)`; `check_bundle(path, schema_directory)` runs them on
one file within the direct-check limits below. These seams require implementation review; naming
them does not accept the schema or validator design.

The candidate contract is `contracts/certificate-case-evidence-v1.md`, with a
certificate-specific profile in `profiles/certificate-case-evidence-v1.md`,
authored inert fixtures in `fixtures/certificate-case-evidence/`, and focused
validation and tests in `conformance/check-certificate-case-evidence.py` and
`conformance/test-certificate-case-evidence.py`. Final family shapes and joins
require their owning review. The existing public-record envelope and
`signing-result` v1 remain unchanged.

## Accepted direction retained

The owner selected a reusable Sacrysty validity rule plus tool observations;
expiry and revocation separately; certificate and signing-subkey status
separately; hard revocation without re-legitimation; and repository retention
of reviewed builder source and its complete lock. Signing capability applies
only to the actual signing key. The bounded input/time plan and rule are fixed:

Verification must satisfy the existing exact-byte/supplied-certificate contract
and succeed in sqv. At embedded signature time the certificate and actual
signing key must be live, not disqualifyingly revoked, and policy-permitted;
the actual signing key must be signing-capable. At reference time `20260910`
the signature must be live and inside the accepted creation-time window.
Later certificate expiry alone does not disqualify a signature made while
eligible. This candidate does not add verification-time key eligibility.

The ordered proposed observations are:

| Case | Control | Proposed exit; good/total/threshold |
| --- | --- | --- |
| `certificate-live-control` | itself | 0; 1/1/1 |
| `certificate-expired-at-signature` | `certificate-live-control` | 1; 0/1/1 |
| `certificate-hard-revoked-at-signature` | `certificate-live-control` | 1; 0/1/1 |
| `signing-subkey-live-control` | itself | 0; 1/1/1 |
| `signing-subkey-expired-at-signature` | `signing-subkey-live-control` | 1; 0/1/1 |
| `signing-subkey-hard-revoked-at-signature` | `signing-subkey-live-control` | 1; 0/1/1 |

Each later observation receives one complete public certificate carrying its
applicable status material. The target is disqualified at signature time;
the other subject's independent metadata remains eligible. A disqualified
certificate can still make its subkey unusable. Counts are telemetry, not a
diagnosis of rejection.

The payload is `fixtures/signing/message.bin` at revision
`6157b9171539ddfa7d181b9bc13d539346f9e23d`: 46 bytes, SHA-256
`9b8c59996b1e0f73e21a021ec440532c83e651eba8c71ec3ba4578fea292e5ee`.
Whole-second UTC instants are C=`2026-09-01T00:00:00Z`,
U=`2026-09-01T00:00:01Z`, E=R=`2026-09-05T00:00:00Z`,
S=`2026-09-06T00:00:00Z`, T=`2026-09-10T00:00:00Z`, and
L=`2026-09-20T00:00:00Z`. Expiry durations from C are 345600 and
1641600 seconds. The signature has no expiry. Both window flags are omitted:
there is no lower bound and the upper bound is exact T. A date-only
`--not-after` would widen that upper bound to 23:59:59Z and is excluded.

The planned families use an Ed25519 certification-only primary and signing-only
subkey created at C, no user ID, live bindings through L, valid embedded
primary-key binding, SHA-512 signatures, and one detached binary signature at
S. Certificate expiry adds a primary-issued direct-key update at U ending at
E; subkey expiry adds a primary-issued subkey-binding update at U ending at E
with signing capability and embedded binding retained. Hard revocation adds a
primary-issued KeyRevocation or SubkeyRevocation at R with KeyCompromised.
Each negative adds exactly its prescribed top-level packet to its control;
common packets, payload, and detached signature remain byte-identical within
that family. No packet bytes or cryptographic validity are established here.

## Construction shape and join ownership

The specification record is the only source for the six cases and the
construction. Its `construction` object groups the signature in
`signature_form`, the two common packets in `common_control_lifetimes`, and
the revocation rules in `status_policy`. These groups replace the earlier flat
members for signature time, expiry and hash, key capabilities, embedded
binding, status material, and revocation, so each value has one place. The
checker derives the time plan from the specification and rejects a plan whose
parts merely agree with each other.

Each schema owns the shape of its own record. The bundle check owns agreement
between records: it derives the complete inspection rows, the diagnostic
projection, and the result rows from the specification, and rejects with
`JOIN_INSPECTION_SPECIFICATION`, `JOIN_DIAGNOSTIC_SPECIFICATION`, or
`JOIN_RESULT_SPECIFICATION`. Inspection rows add `family`, `subject`, and
`control`, and each `delta` adds `capability`, so that an expiry update
visibly keeps the capability of the packet it replaces.

Comparing constants in separate schemas was rejected: they can agree today
without anything that keeps them equal.

## Direct-check limits

The maintainer selected six limits for this checker's own JSON inputs: 1048576
bundle bytes; 262144 bytes for each schema; 262144 bytes for each string token
as spelled, without its quotes, and 262144 UTF-8 bytes for each decoded
string; nesting depth 32; and 64 members or items in each container. The
[contract](../../contracts/certificate-case-evidence-v1.md#direct-check-limits)
names the constants, identifiers, and enforcement order.

Selecting the limits accepts no schema, checker, or other source. They leave
the maintained process limits unchanged and add no file-count or aggregate-tree
limit. Leaving the inputs unbounded was rejected because the checker takes an
arbitrary path. Narrower byte limits were considered and not selected.

An authored input above a limit fails even if a schema would allow it. The
newly bounded inputs are this unaccepted certificate-case v1 proposal only, so
no accepted record needs migration.

## Implementation and authority boundary

`conformance/certificate-case-builder/` is the allocated future builder and
lock location. This slice selects no crate, features, workspace, toolchain,
lock-generation recipe, or dependency closure and supplies no completed
builder or lock. A later source proposal must settle those choices using the
[pinned Sequoia builder source](https://gitlab.com/sequoia-pgp/sequoia/-/blob/1c9458c45b802bc21f6c7cb357128d6e3d4f49ec/openpgp/src/cert/builder.rs)
and the owning review. Root Cargo files remain outside this allocation.

The owner authorized source preparation and seven finite check families:
repository file policy; syntax/data parsing; schema records; canonical bytes,
provenance, and inventory equality; lifecycle and static source joins;
six-row/packet-metadata equations; and inert diagnostic/count/range/projection
rules. Each executable check needs complete source/import inspection and a
record of exact arguments, inputs, effects, source identities, outputs, and
exit status. Whole conformance/synthetic runners are excluded. This document
does not report that any check ran.

Builds, dependency fetching or lock generation, material generation, signing,
sqv verification, six-case/process/cleanup execution, genesis, admission,
qualification, settings, and publication remain held. Shared indexes,
registries, cases manifest, and conformance entrypoint require coordinator
integration. The reserved `revoked-or-expired-certificate` umbrella row retains
no expected/evidence fields, and `support_commitment` remains `none`.

## Blocking review requirements

All nine findings remain open. Source tests may supply review inputs; they do
not clear these requirements or accept their semantics.

| Requirement | Required consumer and remaining evidence |
| --- | --- |
| Exact hashable grammar | Producer, validator, implementation/evidence review consume exact schemas, canonical bodies, typed references, and positive/negative grammar tests. |
| Acyclic identity/review lifecycle | Lifecycle consumers through publication consume backward references and tests against self/forward references, review-of-self, and admission mutation. |
| Source semantic joins | Implementation acceptance consumes synchronized producer, validator, profile, registry, manifest, tests, documents, actual maintainer decision, and authorized source receipts. |
| Packet/construction joins | Inspector, validator, and owning review consume exact equations and inert negative tests; actual material and observation review follows later. |
| Build/runtime closure | Later evidence review consumes observed build correspondence and per-invocation closure for every trusted executable/interpreter/module. |
| Joined diagnostics | Validator and later evidence review consume source-tied diagnostic grammars, bounded half-open ranges, one invocation chain, and alternative-failure tests. |
| Caps, environment, retention | Later process and outer-delivery review consume maintained limits and success/failure/cleanup evidence; authored tests alone supply no runtime claim. |
| Genesis execution binding | Genesis/evidence review consumes a separately reviewed execution model, source/command joins, tests, and actual conformance delivery. |
| Literal provenance | Procedure consumption and review consume exact identities, roles, classifications, aliases, and equality/omission tests without private declassification. |

## Completion and consumer invocation

Use `capturing-agent-procedures` before dependent work to load the accepted v5
plan and actual acceptance, all eight answers, facts and errata, source grant,
candidate inventory and revision/tree, exact current reviews, and maintained
process/genesis procedure sources. Record their identities and invocation
conditions. No new shared method is installed by this candidate.

The implementation packet precedes its review and acceptance; later
consumption, authority, execution delivery, genesis completion, evidence
review, admission, and publication each reference already frozen artifacts.
A changed candidate or dependency renews affected review. Source completion
requires the broader builder/lock outcome, synchronized sources, authorized
receipts, compatibility and threat review, clean current independent
implementation review, and explicit normative maintainer approval. This first
slice supplies proposed source grammar only and does not complete that outcome.
