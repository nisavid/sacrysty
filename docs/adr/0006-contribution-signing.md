# ADR 0006: Require prospective GitHub commit-signature acceptance

## Status

Source status: candidate until merged; approved source on main; not activated.

The owner accepted the Sacrysty-only policy design;
[Sacrysty contribution-signing source candidate](https://github.com/nisavid/sacrysty/issues/41)
carries the public record of that acceptance. This ADR is the source record of
that design under
[Establish Sacrysty's immutable public genesis](https://github.com/nisavid/sacrysty/issues/3).
A revision of this source is to reach main only after independent source-policy
and affected threat review and explicit maintainer approval that names its head
commit, recorded on
[Sacrysty contribution-signing source candidate](https://github.com/nisavid/sacrysty/issues/41)
or on the pull request that merges it; on any other ref it is a candidate. This
source relies on no hosted setting to enforce that order; the approval record is
what shows it was kept. Source approval is separate from the decision to merge,
qualification, pending-PR disposition, and activation, and supplies none of
them.

## Context

Contribution-signing needs one stated guarantee across local contributions,
GitHub web operations, and Dependabot updates. GitHub's signed-commit rule can
evaluate PR history even when squash produces a platform-signed main commit.
Final-main-only signing would require a different enforcement design.

Main's history includes GitHub Actions Dependabot updates and no Cargo update,
although `.github/dependabot.yml` configures Cargo. That history and its
verification metadata do not qualify the proposed rule or prove the current
hosted state. Source preparation performs no new hosted readback.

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

Use squash only for future main updates: at enforcement, merge commits and
GitHub web Rebase and merge are disabled in both repository and PR-rule
settings, as confirmed by target readback. Qualify local humans, web
edits/squash, and the actual GitHub Actions Dependabot operations relied on at
activation. Cargo qualifies on its first real PR as step 3 of the procedure
sets out, without blocking activation while idle or gaining an early
compatibility claim. Later named writers require separate route review and
qualification.

The owner then made four choices: the first two widen which commits the local
route counts, the third extends the approval rule for an agent's PR merges, and
the fourth states who gives that approval.

- 2026-12-24: the local route also counts the commits an agent makes on the
  owner's machine under the owner's Git identity. Merges that agents make
  through GitHub's API, `gh` included, still need their own approval.
- 2026-12-24: the same rule covers every other contributor. Commits their
  agents make on their own machines under their own Git identity count as
  theirs, and each contributor answers for what their own agent commits, within
  the same limits on using the signing key.
- 2026-12-27: every merge of a pull request that an agent makes needs its own
  approval, whatever tool it uses; GitHub's API (`gh` included) and a signed-in
  browser are examples, not the limit.
- 2026-12-27: the maintainer, or an agent the maintainer has authorized to
  approve, gives that approval for that particular pull request. Neither a
  review app's automatic approval nor a go-ahead from an agent without that
  authority is enough, and the authorized agent that approves may also make
  the merge.

None of the four choices adds a route, writer, or key grant, and none changes
who a commit's author or signoff holder is; an authorized agent does not give
the explicit maintainer approval required for this source. All four left the
wording to this source and its review; the first also left to that review what
the route means for the owner's signing key. The procedure states the resulting
bounds and what stays outside them, who answers when an agent does not keep
them, and what applies from the time this source is on main; the signature
requirement waits for the activation boundary. This ADR is the source record of
all four choices; posting them on
[Sacrysty contribution-signing source candidate](https://github.com/nisavid/sacrysty/issues/41)
is a separate step, and this ADR does not claim that it has been done.

Activation waits for approved source, route qualification including unsigned
PR-history rejection, recorded pending-PR dispositions, separate activation
authority, and effective target readback. Rejected commits wait after activation.
This source chooses no pending-PR action and changes no settings.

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
no library/API, reserved certificate case, custody model, adopter lock, release
signature, or deployment authority. Other repositories are outside it.

## Conformance and threat boundary

`conformance/check-contribution-signing.py` and its focused regressions check
documentary links, the status line, and the four route labels. They execute no
signing, hosted behavior, settings, or consumer method. They cannot prove the
prose's security adequacy, platform acceptance, route qualification, or actual
procedure discovery/application. Both checks are listed in
`conformance/synthetic-checks.txt`, so from merge the aggregate conformance run
executes them on every pull request: an edit that drops a required link, the
status line, or a route label fails that run, unless the same pull request also
changes the checker, its list entry, or the runner or workflow that runs them;
review guards that. No check covers any other wording of the procedure, its
agent bounds and `git rev-parse` command included; only review guards it. This
is a documentation gate and enforces no signature.

[Threat rationale](../explanation/contribution-signing-threats.md) states the
accepted platform trust and availability boundaries and what the owner's four
choices add to them: a misdirected agent can use a contributor's key without
stealing it, or act on GitHub through a stored credential, a signed-in browser,
or another tool; nothing on GitHub enforces the approval rule for an agent's PR
merges, and one authorized agent can both approve and merge. Affected threat
review is required on each final source revision. Source preparation adds no
dependency, cryptographic primitive, hardware, provider, or key ceremony.
