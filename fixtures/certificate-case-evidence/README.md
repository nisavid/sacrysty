# Inert certificate-case record fixture

`inert-bundle-v1.json` exercises the proposed six record families. It contains
the exact existing public payload text, symbolic construction metadata,
proposed outcomes and authored diagnostic text. It contains no certificate,
key, detached signature, actual fingerprint, raw verifier stream, process
observation or accepted lifecycle decision.

The record references identify canonical embedded record bytes or the public
payload's exact UTF-8 bytes. They do not identify this pretty-printed bundle
or any generated cryptographic material. See
`contracts/certificate-case-evidence-v1.md` for the proposed grammar and its
source-only check seam. Negative tests mutate inert data in memory or in
temporary JSON files; they do not construct hostile OpenPGP material or run
process/cleanup scenarios.

The checker refuses a bundle that exceeds its size, string, nesting, or
container limits; the
[contract](../../contracts/certificate-case-evidence-v1.md#direct-check-limits)
states them. Those limits cover authored source only; they are not limits on a
later verifier process.

Keep the existing signing payload and umbrella reservation unchanged.
All six proposed exits and target-status diagnoses require later actual
observations and evidence review before any admission or qualification claim.
