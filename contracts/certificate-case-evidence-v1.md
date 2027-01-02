# Certificate-case evidence grammar proposal v1

This source candidate supplies six versioned inert record grammars and a
standard-library validator for review. It does not define accepted OpenPGP
wire behavior, admit the reserved fixture, or accept an implementation. The
owning work is [Complete the certificate-case construction source and review](https://github.com/nisavid/sacrysty/issues/40),
which returns to [Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3).
The signing-profile decision is in [Extract the reusable signing and verification profile](https://github.com/nisavid/sacrysty/issues/13).
[ADR 0007](../docs/adr/0007-certificate-case-evidence.md), technical/threat
review, compatibility review, and explicit final normative maintainer approval
remain pending. The broader source outcome is incomplete: no builder, complete
lock, constructed material, or observed cryptographic result is supplied.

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
Each schema's `$id` is
`https://sacrysty.nisavid.io/schemas/certificate-case-FAMILY/v1`, where `FAMILY`
is `definitions` or one of the six record families. This proposal publishes
nothing at those addresses, and anything served there has no authority. A
consumer that uses a standard validator must give it all seven files and turn
off retrieval. One standard validator, python-jsonschema 4.26.0, was compared
with this checker outside these tests: both judged the fixture's records and
several hundred thousand changed ones alike against these schemas. The rules
between records stay with the checker alone.

Every record has exactly `schema`, `evidence_class`, and `body`.
`evidence_class` is `inert-source-proposal`. Unknown members, versions, and
measured-evidence markers are rejected. The body fields and fixed values are
in the schema sources, rather than a second field definition in this text.
These are candidate identifiers pending owning schema review. They never carry
an observation: an observed record needs a new identifier. The existing
public-record envelope and signing-result v1 are untouched.

The proposed checker implements the used closed JSON Schema 2020-12 subset:
`const`, `enum`, object/array/string/integer `type`, `properties`, `required`,
`additionalProperties: false`, `items`, `minItems`, `maxItems`, `minimum`,
`maximum`, `pattern`, and the fixed local `$ref` form below. `$schema` and
`$id` identify the source dialect/family; `$defs` contains local definitions, and
only the definitions schema may have it, at its root.
No remote resolution, arbitrary file reference, format validator, or
general-purpose JSON Schema conformance is claimed. Cross-record equations
below are additional candidate constraints enforced by the checker.

## Construction fields and time equations

The specification schema owns the construction. Its `construction` object
holds `standard`, `primary_algorithm`, `subkey_algorithm`, `created_at`,
`user_ids`, and three closed groups:

| Group | Members |
| --- | --- |
| `signature_form` | `kind`, `data_mode`, `signer_role`, `created_at`, `expires_at`, `hash_algorithm` |
| `common_control_lifetimes.primary_direct_key` and `.subkey_binding` | `packet`, `issuer`, `target`, `created_at`, `expires_at`, `duration_seconds_from_C`, `capability`; `subkey_binding` also has `embedded_primary_key_binding` with `required`, `issuer`, `target`, `observation` |
| `status_policy` | `hard_revocation_reason`, `re_legitimation`, `status_material`, `independent_other_subject_meaning` |

No flat member repeats a grouped one. The equations below tie together a time
or duration that appears in more than one member. The `observation` value
`required-not-observed` means that a later inspection must establish the
subkey-issued cross-signature; this source has not observed one.

On `primary_direct_key`, `subkey_binding`, and an expiry `delta`, `expires_at`
is when the key expires, not when that packet's own signature expires. The Key
Expiration Time subpacket holds it as seconds from the key's creation at C, also
in a packet made at U: 345600 for E and 1641600 for L. On `signature_form` and a
revocation `delta`, a null `expires_at` means that the signature does not expire.
No signature in this plan, self-signatures included, carries a Signature
Expiration Time.

The specification's `decisions` member records the maintainer's eight choices in
the words of the options chosen. The checker compares the text and gives it no
other meaning.

The [profile](../profiles/certificate-case-evidence-v1.md) says what each time
letter stands for. For the specification record, the checker derives the time
plan and rejects the bundle unless all of these hold:

- C < U < E, E = R, and R < S < T < L.
- E − C is 345600 seconds and L − C is 1641600 seconds, and
  `expiry_seconds_from_C` records the same two durations.
- `construction.created_at` is C. `signature_form.created_at` is S and its
  `expires_at` is null.
- Both common controls are made at C and set their key's expiry at L, and
  their `duration_seconds_from_C` is L − C.
- In `verifier`, `signature_liveness_at` is T, `time` and `policy_as_of` are T
  as a date, and `not_before` and `not_after` are null.

The state at S follows. A live control's common packet sets its key's expiry at
L, after S. An expired target's superseding packet sets its expiry at E, before
S. A hard-revoked target was revoked at R, before S, with no re-legitimation.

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

## Direct-check limits

The checker refuses a bundle or schema file that exceeds any of these limits:

| Constant | Value | Applies to | Identifier |
| --- | ---: | --- | --- |
| `MAX_BUNDLE_BYTES` | 1048576 | the bundle file | `LIMIT_INPUT_BYTES` |
| `MAX_SCHEMA_BYTES` | 262144 | each of the seven schema files | `LIMIT_INPUT_BYTES` |
| `MAX_STRING_TOKEN_BYTES` | 262144 | each key or string value as spelled in the source | `LIMIT_STRING_BYTES` |
| `MAX_STRING_UTF8_BYTES` | 262144 | each key or string value after decoding, in UTF-8 bytes | `LIMIT_STRING_BYTES` |
| `MAX_DEPTH` | 32 | nested objects and arrays, root included | `LIMIT_DEPTH` |
| `MAX_CONTAINER_ITEMS` | 64 | members of each object and items of each array | `LIMIT_COLLECTION_ITEMS` |

A value at a limit passes. Token bytes are those strictly between the quotes,
with every escape counted as written: `\n` counts 2 and `\u0080` counts 6. No
escape decodes to more bytes than its spelling, so with these equal string
limits the decoded limit restricts nothing further.

The order is fixed:

1. Read at most one byte more than the file limit.
2. Scan the raw bytes for string, depth, and item limits, before UTF-8
   decoding. The scan is not a second parser; the strict loader reports
   malformed JSON.
3. Decode and parse as described above.
4. Measure depth, items, and string bytes again on the decoded values. This
   independent check catches a defective or skipped scan. It runs after
   parsing, so it does not bound the cost of parsing.
5. Apply the schemas and bundle constraints.

Tighter schema cardinalities still apply. These limits cover only this
checker's own JSON inputs. They do not change the maintained process limits
or add a file-count or aggregate-tree limit. Changing one renews the checker,
tests, threat, and compatibility reviews.

## Typed references and bundle joins

A reference has exactly `identity`, `family`, `bytes`, and lowercase-hex
`sha256`. Its target family is constrained at each schema member. Identities
are relative ASCII names; absolute paths and dot segments are excluded.
Identities, roles, and aliases are labels that nobody has verified: a source
named like an approval, or given the role `maintainer`, approves nothing.

The only schema reference form is the definitions schema's `$id` followed by
`#/$defs/NAME`. The checker resolves it in memory, against the definitions file
it has already read. A schema reference is never a request to fetch a URL or
execute a module.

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

The specification is the bundle's only source for the six ordered cases and
the construction values. A schema constant can reject a changed literal in
one record, but it does not show that two records agree. After reference
resolution, the checker therefore derives what the other records must say.
Each join failure starts with a stable identifier:

| Identifier | Rejects when |
| --- | --- |
| `JOIN_INSPECTION_SPECIFICATION` | the specification departs from a rule listed below, or the inspection rows are not exactly the six complete rows derived from its cases, times, construction, and status policy |
| `JOIN_DIAGNOSTIC_SPECIFICATION` | the samples' order, count, `case_id`, `good`, `total`, or `threshold` differs from the specification's cases |
| `JOIN_RESULT_SPECIFICATION` | the result rows are not exactly the specification's cases, or the result, inspection, and diagnostic records name different specifications |

In a bundle, the last condition cannot arise: a second specification is refused
first, as a repeated singleton record family. The join checks it all the same.

The joins read the specification in the shape that its schema's constant fixes.
The checker also holds these rules itself, so that changing that constant and
every record together cannot undo them:

- The six rows have the accepted `id`, `subject`, and `state_at_signature`, in
  the [profile](../profiles/certificate-case-evidence-v1.md)'s order, and
  `family` equals `subject`.
- Every row's `control` is the `live` row of the same `subject`.
- A `live` row proposes `verify`, exit 0, and 1 good signature. Any other row
  proposes `target-status-rejection`, exit 1, and 0 good signatures. Each row
  has a total and a threshold of 1.
- `signer_role` is `subkey`.
- The primary issues both common packets: a DirectKey on itself with the
  `capability` `certify`, and a SubkeyBinding on the subkey with `sign`. The
  embedded primary-key binding is required, issued by the subkey on the primary,
  and its `observation` is `required-not-observed`.
- `hard_revocation_reason` is `KeyCompromised`, `re_legitimation` is false, and
  `independent_other_subject_meaning` is `independent-metadata-only`.

Before a join or the lifecycle check reads a referenced record, the checker
itself also requires a complete reference, as described above, to a record of
the family that it expects there. It requires a complete reference in each
provenance entry too. The constant alone fixes
the remaining values, for example the algorithms, the signature's kind, data
mode, and hash, and the verifier's `eligibility_at` and
`signing_capability_subject`. The checker does not judge those.

Each inspection row holds `case_id`, `family`, `subject`, `control`,
`state_at_signature`, `independent_other_subject`, `actual_signer_role`,
`embedded_primary_key_binding`, `delta`, `common_inputs`, and `isolation`. The
inspection schema fixes the six rows as one constant. That constant is no
second authority: the join derives every row from the specification and rejects
a difference. A `delta` holds `packet`, `issuer`, `target`, `created_at`,
`expires_at`, `capability`, `reason`, and `added_packet_count`. An expiry delta
repeats the common packet's `packet`, `issuer`, and `target`; its `created_at`
is U and its `expires_at` is E. A revocation delta is a KeyRevocation or
SubkeyRevocation with the same `issuer` and `target`, created at R with no
expiry, and its `reason` is `hard_revocation_reason`. An expiry delta's
`capability` is that of the common packet it supersedes: `certify` for DirectKey
and `sign` for SubkeyBinding. It is null for controls and revocations. A
superseding SubkeyBinding also carries the required embedded primary-key
binding, which `embedded_primary_key_binding` states for every row.
`independent_other_subject: live` means only that the other subject's own
packets are the common ones, which set its key's expiry at L; a disqualified
certificate can still make its subkey unusable.

For a later producer, a negative case and its control have the same payload,
detached-signature, and common-packet bytes. The negative certificate has its
control's top-level packets, byte-equal and in the same order, and exactly the
one status packet in `delta`. That packet stands where RFC 9580, section 10.1,
places a signature on its target: a DirectKey or KeyRevocation after the primary
key and before the subkey, and a SubkeyBinding or SubkeyRevocation after the
subkey. It is never appended after the subkey's signatures when its target is
the primary. Among the signatures on the same key, this plan chooses the exact
place, so that two builders produce the same order: a revocation stands directly
after the key that it revokes, before that key's other signatures, and an expiry
packet stands directly after the common packet that it supersedes. The builder's
review must check both places against the standard. The positions, and the
absence of any Signature Expiration Time, are requirements on the builder that
no record field carries yet, so the checker cannot hold them. No packet bytes or
fingerprints exist in these records.

Diagnostic examples contain authored text, counts, and ordered disjoint
half-open byte ranges within that text, aligned to UTF-8 boundaries. Counts
remain telemetry;
`rule_binding: pending-owning-review` and false observed-stream/verification
flags cannot be promoted into a measured result or an actual sqv diagnosis.

Provenance follows the four construction-record families, comes before every
lifecycle record, and covers exactly all earlier artifacts. Artifact
references, classification, distinct roles, and distinct alias names are
checked. Public text remains public-source; record examples remain
inert-source-proposal. Aliases are annotations, not additional reference
targets; they cannot reuse an existing or later wrapper identity. No private
material is included. This fixture provenance is an inert example, not an
inventory of the implementation.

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
completion after post-exit delivery, but it does not choose what produces or
verifies that delivery, and it invokes no genesis command. Real review,
acceptance, authority, admission, and publication record semantics remain later
owning work. The fixture has only an inert implementation-packet node; tests
build later inert nodes in memory.

## Source checks and remaining work

The proposed seams are `load_record(bytes)`, `canonical_bytes(value)`,
`EvidenceValidator.validate_document(record)`, and
`EvidenceValidator.validate_bundle(bundle)` in
`conformance/check-certificate-case-evidence.py`. Document validation checks
structure/fixed metadata only; bundle validation adds identity, ordering,
time, record-to-record, range, classification, and lifecycle constraints.
`check_bundle(path, schema_directory)` runs the whole check on one file.

The explicit source-only commands are:

```sh
python3 -I -B conformance/test-certificate-case-evidence.py
python3 -I -B conformance/check-certificate-case-evidence.py fixtures/certificate-case-evidence/inert-bundle-v1.json
```

Success prints one JSON line with the evidence class, the record count, and
`cryptographic_observation: false`, and exits 0. A caller must require both the
status and that line. Every other outcome prints no success line:

| Exit | Meaning | Line on standard error starts with |
| ---: | --- | --- |
| 1 | The bundle was judged and rejected. | `invalid inert record: ` |
| 2 | The command line was wrong; Python's argument parser prints its own usage message. | `usage: ` |
| 3 | The bundle was not judged, for example because a file cannot be read, or a schema is damaged or over a limit. | `checker fault: ` |

Exit 1 means a rejection only together with its line: Python also exits 1 when
it fails outside the checker's own error handling.

For exits 1 and 3, the reason follows in printable ASCII, cut to 200 characters.
The text for exit 2 is Python's own: it can quote the command line unescaped and
use color on a terminal. There is no help option.

Before judging a bundle, the checker walks all seven schemas and refuses any
part outside its closed subset, also a part that the bundle would not reach. It
pins no schema digest, so it does not notice a changed schema that stays within
the subset.

Read the complete source and its imports before running these commands. They
read local schema and authored text/JSON; the tests also write inert JSON to a
temporary directory and delete it. They perform no build, no
cryptography beyond SHA-2 digests, and no subprocess, network, key access,
material generation, or process-cleanup scenario. Do not substitute a whole
conformance/synthetic runner or unrestricted test discovery. Passing these
checks establishes this proposed source layer only.

ADR 0007 lists the blocking review requirements; all remain open. Exact
schema/source semantics, builder/lock implementation, packet cryptographic
joins, observed tool closure and invocation pipeline, actual process/failure
retention, genesis binding, full provenance/consumer joins, independent
reviews, and normative approval are incomplete. Changes renew affected checks
and review. Keep source and check receipts tied to the exact candidate
revision; do not claim an accepted immutable implementation before its separate
gate.
