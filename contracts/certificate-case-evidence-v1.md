# Certificate-case evidence grammar proposal v1

This source candidate supplies six versioned inert record grammars and a
standard-library validator for review. It does not define accepted OpenPGP
wire behavior, admit the reserved fixture, or accept an implementation. The
owning work is [Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3)
with the signing-profile decision in [issue 13](https://github.com/nisavid/sacrysty/issues/13).
ADR 0007, technical/threat review, compatibility review, and explicit final
normative maintainer approval remain pending. The broader source outcome is
incomplete: no builder, complete lock, constructed material, or observed
cryptographic result is supplied.

## Source and record identities

Schema sources live in `conformance/certificate-case-builder/schemas/`:

| Family | Schema source | Record `schema` |
| --- | --- | --- |
| Specification | `specification-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-specification/v1` |
| Inspection plan | `inspection-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-inspection/v1` |
| Diagnostic example | `diagnostic-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-diagnostic/v1` |
| Proposed result | `result-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-result/v1` |
| Provenance example | `provenance-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-provenance/v1` |
| Inert lifecycle | `lifecycle-v1.schema.json` | `io.nisavid.sacrysty.certificate-case-lifecycle/v1` |

`definitions-v1.schema.json` owns shared identity/reference definitions.
Every record has exactly `schema`, `evidence_class`, and `body`.
`evidence_class` is `inert-source-proposal`. Unknown members, versions, and
measured-evidence markers are rejected. The body fields and fixed values are
in the schema sources, rather than a second field definition in this text.
These are candidate identifiers pending owning schema review. The existing
public-record envelope and signing-result v1 are untouched.

The proposed checker implements the used closed JSON Schema 2020-12 subset:
`const`, `enum`, object/array/string/integer `type`, `properties`, `required`,
`additionalProperties: false`, `items`, `minItems`, `maxItems`, `uniqueItems`,
`minimum`, `maximum`, `pattern`, and the fixed local `$ref` form below.
`$schema` and `$id` identify the source dialect/family; `$defs` contains local
definitions. No remote resolution, arbitrary file reference, format validator,
or general-purpose JSON Schema conformance is claimed. Cross-record equations
below are additional candidate constraints enforced by the checker.

## Parsing and canonical bytes

Input is UTF-8 JSON with unique members at every object level. Floats,
nonfinite numbers, unpaired Unicode surrogates, trailing non-JSON data, and
integers outside −9007199254740991 through 9007199254740991 are rejected.
Booleans are distinct from integers. Strings retain their code points without
Unicode normalization.

Canonical record bytes are Python standard-library JSON serialization with
`ensure_ascii=True`, `sort_keys=True`, `separators=(",", ":")`, and
`allow_nan=False`, followed by one LF and encoded as ASCII. Sorting is by
Unicode code point. This is a proposed record-specific representation, with
literal tests; it is not a claim of RFC 8785 compatibility. Source files may
use readable formatting. Record references hash canonical bytes, not the
pretty-printed fixture bundle or its wrapper. Public source references hash
the source's exact UTF-8 bytes. SHA-256 equality establishes byte identity
only.

## Typed references and bundle joins

A reference has exactly `identity`, `family`, `bytes`, and lowercase-hex
`sha256`. Its target family is constrained at each schema member. Identities
are relative ASCII names; absolute paths and dot segments are excluded. The
only schema reference form is
`definitions-v1.schema.json#/$defs/NAME`. Schema references are local data,
never a request to fetch a URL or execute a module.

The fixture bundle has exactly `schema`, `evidence_class`, `sources`, and
`records`, with schema `io.nisavid.sacrysty.certificate-case-inert-bundle/v1`.
Sources are authored public UTF-8 text wrappers with exactly `identity`,
`family: public-source`, and `content_utf8`. Record wrappers have exactly
`identity` and `record`. Wrappers do not put a document's own digest inside
that document. Source and wrapper names must be unique.

The validator requires all six record families; specification, inspection,
diagnostic, result, and provenance are singletons. References must resolve to
an earlier available artifact and match its family, exact byte length, and
recomputed digest. Self/forward references and stale references fail. A
specification's payload must match the supplied public bytes, SHA-256,
SHA-512, and length. The published revision and Git blob are fixed plan
metadata; the checker does not claim that hashing alone verifies publication.

Inspection and proposed-result rows retain the six ordered cases and fixed
metadata from the accepted construction plan. They contain symbolic roles
and required packet deltas, not packet bytes or invented fingerprints.
Diagnostic examples contain authored text, counts, and ordered disjoint
half-open byte ranges within that text, aligned to UTF-8 boundaries. Their
case order and counts match the specification. Counts remain telemetry;
`rule_binding: pending-owning-review` and false observed-stream/verification
flags cannot be promoted into a measured result or an actual sqv diagnosis.

Provenance follows the four construction-record families and covers exactly
all earlier artifacts. Artifact references, classification, distinct roles,
and distinct alias names are checked. Public text remains public-source;
record examples remain inert-source-proposal. Aliases are annotations, not
additional reference targets; they cannot reuse an existing or later wrapper
identity. Private inventory bodies are excluded. This fixture provenance is
an inert example, not the complete implementation inventory; the separately
frozen candidate inventory must cover every source and consumed procedure.

## Inert lifecycle ordering

For one specification subject, the proposed sequence is implementation packet,
review, acceptance, consumption, authority, execution delivery, post-exit
delivery, genesis completion, evidence review, admission, and publication.
The first has no predecessor; each later stage has exactly one reference to
the immediately preceding stage for the same subject. A stage cannot replace
an earlier immutable stage. All are still inert: `decision: not-accepted` and
`effects: none`. This proposed ordering grants no authority and supplies no
real lifecycle artifact.

The genesis delivery model stays unresolved. The ordering places its future
completion after post-exit delivery but chooses neither a bound-delivery
producer nor a prior-delivery verifier and invokes no genesis command. Real
review, acceptance, authority, admission, and publication record semantics
remain later owning work. The fixture has only an inert implementation-packet
node; tests build later inert nodes in memory.

## Source checks and remaining work

The approved seams are `load_record(bytes)`, `canonical_bytes(value)`,
`EvidenceValidator.validate_document(record)`, and
`EvidenceValidator.validate_bundle(bundle)` in
`conformance/check-certificate-case-evidence.py`. Document validation checks
structure/fixed metadata only; bundle validation adds identity, ordering,
range, classification, and lifecycle joins.

The explicit source-only commands are:

```sh
python -B conformance/test-certificate-case-evidence.py
python -B conformance/check-certificate-case-evidence.py fixtures/certificate-case-evidence/inert-bundle-v1.json
```

Inspect complete source/imports, argv, inert inputs, effects, and source
identities before running under the actual finite check grant. These commands
read local schema and authored text/JSON; they perform no build, crypto,
subprocess, network, key access, material generation, or cleanup scenario.
Do not substitute a whole conformance/synthetic runner or unrestricted test
discovery. Passing these checks establishes this proposed source layer only.

All nine blocker consumers remain in ADR 0007. Exact schema/source semantics,
builder/lock implementation, packet cryptographic joins, observed tool closure
and invocation pipeline, actual process/failure retention, genesis binding,
full provenance/consumer joins, independent reviews, and normative approval
are incomplete. Changes renew affected checks and review. Keep source and
check receipts tied to the frozen uncommitted candidate; do not claim a new
Git commit or accepted immutable implementation before its separate gate.
