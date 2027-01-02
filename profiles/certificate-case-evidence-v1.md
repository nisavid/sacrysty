# Certificate-case evidence profile proposal v1

This candidate profile carries the accepted six-case plan as inert records
for source review. It is not active policy, an admitted fixture, or a
verification result. The [grammar proposal](../contracts/certificate-case-evidence-v1.md)
and [ADR 0007](../docs/adr/0007-certificate-case-evidence.md) own the proposed
source shape and remaining review gates. `support_commitment` is `none`.

Verification must use the exact payload bytes and supplied certificate and
succeed in sqv. At embedded signature creation time, the certificate and
actual signing key must be live, not disqualifyingly revoked, and
policy-permitted. Only the actual signing key must be signing-capable. At
reference time 20260910, the signature must be live and within the accepted
creation-time window. Later certificate expiry alone does not disqualify a
signature made while eligible under this accepted direction.

The payload is `fixtures/signing/message.bin` at published revision
`6157b9171539ddfa7d181b9bc13d539346f9e23d`, Git blob
`f4bc09428ad5d7f0b63dfaac6db88b01a04e0827`, 46 bytes, SHA-256
`9b8c59996b1e0f73e21a021ec440532c83e651eba8c71ec3ba4578fea292e5ee`.
The schema also fixes its SHA-512 digest. Whole-second UTC times are:

| Role | Instant |
| --- | --- |
| C, key creation | 2026-09-01T00:00:00Z |
| U, expiry update | 2026-09-01T00:00:01Z |
| E and R, expiry and hard revocation | 2026-09-05T00:00:00Z |
| S, signature creation | 2026-09-06T00:00:00Z |
| T, verifier/policy reference | 2026-09-10T00:00:00Z |
| L, control lifetime | 2026-09-20T00:00:00Z |

Expiry durations from C, each key's creation, are 345600 seconds to E and
1641600 seconds to L. The signature has no expiry. Both creation-window flags
stay absent: no lower bound, and the omitted upper bound is expected to be exact
T. An explicit date-only not-after is expected to widen it to 23:59:59Z and is
outside this plan. A later run must observe what sqv does.

| Ordered case | Target state at S | Proposed exit | Proposed good/total/threshold |
| --- | --- | ---: | --- |
| certificate-live-control | live | 0 | 1/1/1 |
| certificate-expired-at-signature | expired | 1 | 0/1/1 |
| certificate-hard-revoked-at-signature | hard revoked | 1 | 0/1/1 |
| signing-subkey-live-control | live | 0 | 1/1/1 |
| signing-subkey-expired-at-signature | expired | 1 | 0/1/1 |
| signing-subkey-hard-revoked-at-signature | hard revoked | 1 | 0/1/1 |

Each family prescribes an Ed25519 certification-only primary and signing-only
subkey created at C, and no user ID. In `signature_form`, the signature is
detached and binary, made by the subkey at S with SHA-512. In
`common_control_lifetimes`, the primary's DirectKey and the SubkeyBinding are
both made at C and set their key's expiry at L, and the SubkeyBinding requires a
valid embedded primary-key-binding signature. Each negative adds exactly one
primary-issued status packet to its control, the live control of the same
family: a DirectKey or SubkeyBinding made at U that sets the key's expiry at E,
which keeps the `capability` of the packet it supersedes and, for the
SubkeyBinding, its embedded primary-key-binding signature; or a KeyRevocation or
SubkeyRevocation with KeyCompromised at R. The grammar proposal says where that
packet stands. Hard revocation has no later re-legitimation. Common
packets, payload, and signature must remain equal; the other subject's
independent metadata remains live. These are construction requirements, not
observed packet or key data. The specification schema defines the fields, and
the grammar proposal states the equations and joins that hold them together.

Even when they are built and run, these six cases cannot show everything about
a verifier. They leave open whether it:

- treats a hard revocation as hard. Both revocations are dated before S, where a
  soft one also disqualifies the signature;
- refuses a signing key that lacks the signing flag or the embedded
  primary-key-binding signature;
- judges eligibility at S rather than at T, since no status changes between the
  two;
- checks the status packet's own signature;
- selects among a key's self-signatures by creation time rather than by taking
  the last in packet order, since the expiry packet is both the newer and the
  later one;
- counts a key's expiry from the key's creation rather than the packet's, since
  S is a day after E;
- rejects for the status at all, or only because a packet was added. No control
  carries a harmless added packet.

Those need cases of their own in a later, separately reviewed increment.

The authored bundle in `fixtures/certificate-case-evidence/` contains no
OpenPGP material. Its diagnostic text is an inert example without an accepted
upstream rule binding. The two source-only commands in the grammar proposal
check the proposed record grammar and joins; they cannot establish the proposed
exits or a target status rejection by sqv.

Keep signing-result v1 and `profiles/signing-v1.md` unchanged. Keep the
`revoked-or-expired-certificate` umbrella in `fixtures/cases-v1.toml` reserved,
without expected/evidence fields. Admission, compatibility, actual material,
source-to-executable closure, runtime/process evidence, genesis, and
qualification require their later gates and authority.
