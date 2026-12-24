# Architecture decision records

Normative or security-boundary changes require an ADR. Each record should state
the context, decision, alternatives, compatibility and migration consequences,
conformance changes, threat-model impact, and status.

- [ADR 0001](0001-public-domain-model.md) records the accepted public-record
  domain model and inert-extension boundary.
- [ADR 0002](0002-genesis-integration-boundary.md) proposes the genesis
  integration boundary and requires review and maintainer approval.
- [ADR 0003](0003-maintained-dco-github-app.md) selects the maintained hosted
  DCO GitHub App for contribution enforcement.
- [ADR 0004](0004-publisher-namespace.md) records the publisher namespace
  relationship and requires threat-model review and maintainer approval.

- [ADR 0005](0005-research-probe-executable-binding.md) binds retained research
  probe execution to sealed verified bytes and preserves historical evidence.
- [ADR 0006](0006-contribution-signing.md) proposes prospective GitHub
  commit-signature acceptance for main; final source approval and activation
  are pending.

The provenance handoff links the pre-repository decisions that constrain this
work.
