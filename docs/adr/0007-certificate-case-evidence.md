# ADR 0007: Certificate-case evidence source candidate

- **Status:** proposed; schema, security, cryptographic, and method review and
  explicit normative maintainer approval remain pending
- **Owning issue:** [Complete the certificate-case construction source and review](https://github.com/nisavid/sacrysty/issues/40),
  which returns to [Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3)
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
`signing-result` v1 remain unchanged. The
[threat questions](../explanation/certificate-case-evidence-threats.md) and the
[compatibility proposal](../explanation/certificate-case-evidence-compatibility.md)
belong to this candidate.

## Accepted direction retained

The maintainer selected a reusable Sacrysty validity rule plus tool
observations; expiry and revocation separately; certificate and signing-subkey
status separately; hard revocation without re-legitimation; and repository
retention of reviewed builder source and its complete lock. Signing capability
applies only to the actual signing key. The bounded input/time plan and rule
are fixed:

Verification must satisfy the existing exact-byte/supplied-certificate contract
and succeed in sqv. At embedded signature time the certificate and actual
signing key must be live, not disqualifyingly revoked, and policy-permitted;
the actual signing key must be signing-capable. At reference time `20260910`
the signature must be live and inside the accepted creation-time window.
Later certificate expiry alone does not disqualify a signature made while
eligible. This candidate does not add verification-time key eligibility.

The specification schema fixes the six ordered cases, the payload, the times,
and the key and signature construction; the
[profile](../../profiles/certificate-case-evidence-v1.md) sets them out.

## Construction shape and join ownership

The specification record is the only source for the six cases and the
construction. Its `construction` object groups the signature in
`signature_form`, the two common packets in `common_control_lifetimes`, and
the revocation rules in `status_policy`. The checker checks the order of the
specification's times, the two durations, and every repeated time. The
specification schema's constant fixes the dates themselves.

Each schema owns the shape of its own record. The bundle check owns agreement
between records: it derives the complete inspection rows, the diagnostic
projection, and the result rows from the specification, and rejects with
`JOIN_INSPECTION_SPECIFICATION`, `JOIN_DIAGNOSTIC_SPECIFICATION`, or
`JOIN_RESULT_SPECIFICATION`. It does this because constants in separate schemas
can agree today without anything that keeps them equal. It also holds the six
cases, their controls and outcomes, the signer, the common packets, and the hard
revocation itself, so that changing every constant together cannot change those.
The [contract](../../contracts/certificate-case-evidence-v1.md#typed-references-and-bundle-joins)
lists these rules and names what the constant alone fixes. Inspection rows carry
`family`, `subject`, and `control`, and each `delta` carries `capability`, so
that an expiry update visibly keeps the capability of the packet it supersedes.

## Direct-check limits

The maintainer
[selected](https://github.com/nisavid/sacrysty/issues/40#issuecomment-8293485981)
six limits for this checker's own JSON inputs: 1048576 bundle bytes; 262144
bytes for each schema; 262144 bytes for each string token as spelled, without
its quotes, and 262144 UTF-8 bytes for each decoded string; nesting depth 32;
and 64 members or items in each container. The
[contract](../../contracts/certificate-case-evidence-v1.md#direct-check-limits)
names the constants, identifiers, and enforcement order.

Selecting the limits accepts no schema, checker, or other source. They leave
the maintained process limits unchanged and add no file-count or aggregate-tree
limit. The checker takes an arbitrary path, so its inputs need a bound.

An authored input above a limit fails even if a schema would allow it. The
newly bounded inputs are this unaccepted certificate-case v1 proposal only, so
no accepted record needs migration.

## Implementation and authority boundary

`conformance/certificate-case-builder/` is the allocated future builder and
lock location. This slice selects no crate, features, workspace, toolchain,
lock-generation recipe, or dependency closure and supplies no completed
builder or lock. A later source proposal must settle those choices using the
[pinned Sequoia builder source](https://gitlab.com/sequoia-pgp/sequoia/-/blob/1c9458c45b802bc21f6c7cb357128d6e3d4f49ec/openpgp/src/cert/builder.rs)
and the owning review. That source grounds the construction only: no build may
use it, for the reason in item 7 of the
[dependency proposal](../../conformance/certificate-case-builder/DEPENDENCY-PROPOSAL.md).
Root Cargo files remain outside this allocation.

The two source-only commands in the contract are the only checks this candidate
defines. It adds nothing to the whole conformance run, and this record does not
report that any check ran.

Builds, dependency fetching or lock generation, material generation, signing,
sqv verification, six-case/process/cleanup execution, genesis, admission,
qualification, settings, and publication are not permitted yet. Entries in the
shared indexes and registries, the cases manifest, and the conformance
entrypoint are left to a later integration change. The reserved
`revoked-or-expired-certificate` umbrella row retains no expected/evidence
fields, and `support_commitment` remains `none`.

## Blocking review requirements

All nine requirements remain open. Source tests may supply review inputs; they
do not clear these requirements or accept their semantics.

| Requirement | What closes it |
| --- | --- |
| Exact hashable grammar | Closed when the producer, the validator, and the implementation and evidence reviews all use the exact schemas, canonical record bytes, typed references, and grammar tests with both valid and invalid records, within the six direct-check limits and with a test at and above each. |
| Acyclic identity/review lifecycle | Closed when the consumers in the lifecycle, through publication, use backward references and tests against self-references, forward references, a review that reviews itself, and a change to any earlier stage's record, the admission record among them. |
| Source semantic joins | Closed when acceptance of the implementation uses three things: a producer, validator, profile, registry, manifest, tests, and documents that agree with one another; the maintainer's actual decision; and authorized receipts tied to the exact source revision. |
| Packet/construction joins | Closed when the inspector, the validator, and the owning review all use the exact equations and the inert negative tests, and that review has compared the actual certificates with the specification: actual signer, issuer, target, times, capability, embedded cross-signature, no Signature Expiration Time, position of the added packet, and one added packet only. |
| Build/runtime closure | Closed when the later evidence review uses, for every trusted executable, interpreter, and module, observed evidence that its build corresponds to its source and, for each invocation, the observed complete set of what it loaded. |
| Joined diagnostics | Closed when the validator and the later evidence review use diagnostic grammars tied to their upstream source, bounded half-open ranges, one chain of evidence that ties an invocation's inputs, output, and diagnosis together, and tests of failures caused by something other than the case's status. |
| Caps, environment, retention | Closed when the later reviews of the process and of its post-exit delivery use the maintained limits and evidence of success, failure, and cleanup; authored tests alone support no claim about a run. |
| Genesis execution binding | Closed when the genesis and evidence reviews use a separately reviewed execution model, joins between source and commands, tests, and what the conformance run actually delivered. |
| Literal provenance | Closed when the use and the review of the procedures both rely on exact identities, roles, classifications, and aliases, and on tests for equality and omissions, without reclassifying private material as public. |

## Completion and consumer invocation

Before any dependent work, read the inputs this candidate rests on, at the
revisions named in `conformance/certificate-case-builder/source-inputs.json`,
together with this record, the contract, and the current reviews of the exact
candidate revision. Record which revision of each was used. The owning issue
records which reviews are complete. A changed input renews the affected review.
This candidate adds no operating procedure to `docs/agents/`.

The implementation packet precedes its review and acceptance; later
consumption, authority, execution delivery, post-exit delivery, genesis
completion, evidence review, admission, and publication each reference already
frozen artifacts.
A changed candidate or dependency renews affected review. Source completion
requires the broader builder/lock outcome, synchronized sources, authorized
receipts, compatibility and threat review, clean current independent
implementation review, and explicit normative maintainer approval. This first
slice supplies proposed source grammar only and does not complete that outcome.
