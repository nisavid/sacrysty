# Certificate-case evidence review questions

This draft gives the owning security, cryptographic, schema, and method review
the boundaries and unresolved questions of the inert source candidate. It
retains the accepted requirements in [ADR 0007](../adr/0007-certificate-case-evidence.md);
it neither accepts a control nor reports a security finding or runtime result.

## Source slice and future boundary

The proposed contract, profile, fixtures, and validator describe six ordered
cases in separate versioned record families. Authored records carry
`inert-source-proposal`; no certificate, detached signature, private key,
observed diagnostic, process result, or execution approval is supplied. A
validator accepting an inert record would establish only that the record
satisfies the reviewed source constraints exercised by that check.

| Surface | Source review focus |
| --- | --- |
| `contracts/certificate-case-evidence-v1.md` | Exact family grammar, canonical identities, typed backward references, and distinction between proposals and observations. |
| `profiles/certificate-case-evidence-v1.md` and `fixtures/certificate-case-evidence/` | Exact accepted rule, payload, six rows, times, window, and inert negative records. |
| `conformance/check-certificate-case-evidence.py` and focused tests | Complete imports/effects, record rejection rules, source joins, diagnostic projections, and limitations of source-only receipts. |
| Future `conformance/certificate-case-builder/` | Dependency/feature/lock proposal and later exact construction; currently unimplemented. |
| Maintained `conformance/sq_evidence_process.py`, `conformance/sq-evidence-lib.sh`, and `docs/agents/genesis-validation.md` | Later consumption tied to the reviewed candidate revision; no process or genesis execution in this slice. |

Protected evidence includes the identity of the payload and common packets,
the distinction between certificate and actual signing-subkey status, the
binding from raw invocation to retained projection, and the separate authority
for source acceptance, execution, admission, and publication. Future private
keys and raw streams belong outside the public retained tree and source
checkout; this slice creates neither.

## Questions for the owning review

The following are hypotheses to investigate, not established vulnerabilities.
Record inputs can be malformed or mismatched even when individually hashable;
their hashes establish bytes, not truth or authority.

| Boundary and possible mistaken claim | Question and required review evidence |
| --- | --- |
| Inert record accepted as an observation | Does every family and consumer retain the inert classification and refuse admission or operational use? Review exact schemas and positive/negative tests. |
| Stale or cyclic evidence accepted | Are source joins literal and typed, and are self-references, forward references, a review that reviews itself, stale identities, and a change to any earlier stage's record, the admission record among them, rejected? Review lifecycle and provenance tests. |
| Wrong certificate subject tested | Do the equations bind issuer, target, actual signer, algorithms, exact times, status, embedded binding, and one added packet to the correct control? Metadata tests cannot establish constructed packet validity. |
| Records agree only because their constants match | Do the three joins derive inspection, diagnostic, and result content from the specification, and does a locally valid change to one record fail in the join? Does the checker itself hold which case is which, so that a live certificate cannot pass under an expired case's name? Review the tests that change a schema and its record together. |
| A schema address fetched as if it were the schema | Does every consumer load the seven reviewed files itself with retrieval turned off? Nothing is published at those addresses, so whoever comes to control that host could serve looser definitions to a tool that fetches them. |
| A passing run read as proof about hard revocation | Does every claim keep to what the six cases can show? The [profile](../../profiles/certificate-case-evidence-v1.md) lists what they leave open. |
| Oversized or deeply nested source exhausts the checker | Do the direct-check limits below reject before decoding, and does each test name the stage it exercises? |
| Failure attributed to status from counts alone | Does one invocation bind inputs, arguments, raw bounded streams, exit/count grammar, source-tied diagnosis, half-open ranges, and public projection? Retain alternative-failure cases; counts remain telemetry. |
| Static inventory promoted to trusted runtime closure | For every trusted process and module, which later build and invocation receipts establish that the executable corresponds to its source, which backend and configuration it used, what it loaded, and that a computed comparison reconciles those loads with the inventory? Static host facts do not answer this. |
| Private content retained as public evidence | Before a later run cleans up, how will it copy only allowlisted files to the public tree and hash the copies again, while private content stays classified as private, evidence of failures is kept, and the private and public directories do not overlap? Nothing private is reclassified as public here. |
| Process or genesis claim inferred from source tests | Which separately authorized execution will supply evidence of the post-exit delivery and bind actual conformance delivery to the chosen genesis model? No model or run is selected in this slice. |

The accepted construction requires hard KeyCompromised revocation with no
later re-legitimation, not soft-revocation recovery. Certificate and key
eligibility are assessed at embedded signature time; signature liveness and
the creation-time window are assessed at T. Review must not substitute
verification-time certificate eligibility or a date-only upper bound. The
other subject's independent metadata being eligible is not proof of usability
under a disqualified parent certificate.

## Direct source-check limits

The checker accepts an arbitrary bundle path. The schemas already fix exactly
six inspection rows, six diagnostic samples, and six result rows, and at most
one lifecycle predecessor; they bound integers, and the checker confines spans
to their text. They set no maximum for file size, string length, nesting,
sources, records, provenance entries, roles, aliases, or spans.

Six limits now cover those: the bundle's size, each schema's size, each string
token as spelled, each decoded string, nesting depth, and the members or items
of each container. The
[contract](../../contracts/certificate-case-evidence-v1.md#direct-check-limits)
owns their values and definitions.

The bounded read holds at most one byte over the file limit. The raw scan then
rejects over-limit strings, nesting, and containers before decoding and
parsing. The check on decoded values repeats those measurements independently,
to catch a scan that is wrong or skipped; it cannot limit the cost of parsing.

What remains: an input within every limit still costs time and memory up to
those limits, and a number is bounded only by the file size and the integer
range check. The limits apply to one checker run on one bundle and seven
schemas. They bound neither repeated runs nor the host, and they do not
establish that an accepted input is true or authorized.

## Preserved process requirements and limits

Later execution must consume maintained process sources at its reviewed
revision: 120 seconds per tool, 900 per probe, 1 MiB per stream, and 16 MiB per
regular file; maintained environment allowlists, new sessions/groups,
stdin from `/dev/null`, termination waits, and cleanup receipts. The direct
source-check limits change none of these, and no new maintained-process entry,
file-count, or aggregate-tree cap is selected. Success/failure, timeout,
overflow, signal, transfer, cleanup, and retention behavior remain unobserved
here and require separate authority and evidence.

Cleanup absence is not secure erasure. Same-process-group handling is not
containment for escaping processes. This candidate makes no claim about
host/kernel honesty, uncatchable-parent recovery, provider or operating-system
containment, custody, production, private adoption, or support. These limits
are retained boundaries, not newly accepted risks or suppressions.

## Review and invocation prerequisites

The blocking review requirements in ADR 0007 remain open. Final owning
security/crypto/method/schema review and normative maintainer approval must
cover the same candidate and relevant evidence dependencies as the ordinary
implementation review. This draft authorizes no new provider setup, probe,
replay, or rerun, no transfer, and no cleanup.

The implementation packet must not depend on its own later review. An inert
source-check receipt cannot stand in for build, construction, observation,
cleanup, genesis, qualification, or admission evidence.
