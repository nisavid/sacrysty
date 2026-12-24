# ADR 0006: Require prospective GitHub commit-signature acceptance

## Status

Source status: candidate; final source approval and activation pending.

The owner accepted the Sacrysty-only policy design after nine directions and
independent whole-proposal factual and specialist reviews. This ADR is its
source candidate under
[Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3).
The final source revision requires independent source-policy and affected threat
review and explicit maintainer approval. Policy-design acceptance is separate
from source approval, qualification, pending-PR disposition, and activation.

## Context

Contribution-signing needs one stated guarantee across local contributions,
GitHub web operations, and Dependabot updates. GitHub's signed-commit rule can
evaluate PR history even when squash produces a platform-signed main commit.
Final-main-only signing would require a different enforcement design.

The accepted public-source inventory at
`6157b9171539ddfa7d181b9bc13d539346f9e23d` observed GitHub Actions Dependabot
updates, while Cargo was configured without a returned PR. That historical
inventory and verification metadata do not qualify the proposed rule or prove
the current hosted state. Source preparation performs no new hosted readback.

## Decision

For `nisavid/sacrysty` only, future updates to main should require GitHub
signature acceptance for the PR commits it evaluates and the resulting main
commit, beginning at a separately recorded activation boundary. Preserve
published main and retained bot history.

[The maintained procedure](../agents/commit-signing.md) defines the accepted
guarantee, limits, four writer routes, source and operational gates, failure
behavior, and evidence requirements. It permits GitHub-accepted GPG, SSH, or
S/MIME locally; keeps DCO separate; accepts documented vigilant-mode Partially
verified and persistent-verification semantics; and provides no standing bypass.
The guarantee does not establish every author's consent, current key validity,
independent authenticity, reviewer approval, or release authority.

Use squash only for future main updates. Disable web rebase before enforcement
and retain disabled merge commits. Qualify local humans, web edits/squash, and
the actual GitHub Actions Dependabot operations relied on at activation. Cargo
qualifies on its first real PR before merge, without blocking activation while
idle or gaining an early compatibility claim. Later named writers require
separate route review and qualification.

Activation waits for approved source, route qualification including unsigned
PR-history rejection, recorded pending-PR dispositions, separate activation
authority, and effective target readback. Rejected commits wait after activation.
This source candidate chooses no pending-PR action and changes no settings.

## Alternatives

- Final-main-only coverage permits unsigned evaluated PR history and requires
  a different enforcement design. The owner selected the broader GitHub rule.
- Independent contributor authenticity or stricter current-key semantics
  require separate design; they are outside the selected platform guarantee.
- Retaining GitHub web rebase conflicts with the selected signature path. The
  owner selected squash only.
- Qualifying an idle Cargo route before activation would require unavailable
  real-PR evidence. The owner selected qualification on its first real PR.
- A standing bypass weakens the guarantee. The owner retained none; an emergency
  exception remains a separate explicit decision.

## Compatibility and migration

[Compatibility analysis](../explanation/contribution-signing-compatibility.md)
describes future unsigned-history and merge-method effects, deferred route
claims, and preservation of published history. This contribution policy changes
no library/API, certificate-fixture semantics, custody model, adopter lock,
release signature, or deployment authority. Other repositories are outside it.

## Conformance and threat boundary

`conformance/check-contribution-signing.py` and its focused regressions check
documentary links, candidate status, and the four route rows. They execute no
signing, hosted behavior, settings, or consumer method. They cannot prove the
prose's security adequacy, platform acceptance, route qualification, or actual
procedure discovery/application.

[Threat rationale](../explanation/contribution-signing-threats.md) preserves
the accepted platform trust and availability boundaries. The affected threat
review remains required on the final source revision. Source preparation adds
no dependency, cryptographic primitive, hardware, provider, or key ceremony.
