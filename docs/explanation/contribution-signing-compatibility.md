# Contribution-signing compatibility

Future updates to Sacrysty's main branch should satisfy the accepted GitHub
signature rule for evaluated PR commits and the squash result. This changes
future contribution compatibility at a separately recorded activation boundary.
Published main and retained bot history remain intact.

Source status: candidate until merged; approved source on main; not activated.

## Contribution effects

An unsigned evaluated PR commit will need a compliant route even when GitHub
could sign the final squash. Local contributors may use GPG, SSH, or S/MIME when
GitHub accepts the evaluated commits. Commits that a local agent makes for a
contributor count as that contributor's within the
[procedure](../agents/commit-signing.md)'s bounds. Such a commit waits for the
contributor only when the key setup asks for a touch or passphrase for that
signature; while an unlock the contributor gave earlier is still held, it signs
without one. The design imposes no hardware, provider, or key-ceremony
requirement. DCO remains a separate truthful licensing attestation, with its
existing automated exemptions.

Squash is the only main merge method under enforcement, with GitHub web rebase
and merge commits disabled in applicable repository and PR-rule settings. Where
those settings already hold, contributors see no merge-method change. A locally
signed rebase does not permit bypassing the PR/update controls. Dependabot
conflict rebase differs from GitHub web Rebase and merge; qualify the actual bot
operations relied on.

The [maintained procedure](../agents/commit-signing.md) states the four route
boundaries. Unexercised local methods and unqualified bot operations have no
repository-specific qualification claim. Cargo waits for its first real PR,
which qualifies it as step 3 of the procedure sets out; its idle configuration
does not block activation and supplies no compatibility claim. Other named
writers need separate creation/update-route qualification before admission.

## Transition and availability

Before activation, record a disposition for each pending PR: finish under
current controls if otherwise ready, wait with activation deferred, or close
without merge. This source chooses no disposition, forces no bot rebase, and
authorizes no rewrite of another contributor's work. Ordinary corrections remain
subject to the settled contribution rules.

After activation, rejected commits wait. The accepted availability cost does
not authorize weakening the rule or introducing a standing bypass. An emergency
exception needs a separate explicit decision and a stated effect on the
guarantee. Unexpected route or configuration behavior pauses the affected route
and its claim.

## Unchanged public and private surfaces

This decision applies only to `nisavid/sacrysty`. It changes no Sacrysty
library/API, reserved certificate case, custody model, adopter lock, release
signature, or deployment authority, and no Codiquary or other-repository policy.
It selects no new dependency or private adoption action. The platform guarantee
does not establish every author's consent, current key validity, independent
authenticity, reviewer approval, or release authority.

Source checks and installed invocation links prove neither downstream consumer
application nor hosted qualification or effective activation. Keep those gates
and final source review/approval separate, bound to their actual revisions and
observations as required by [ADR 0006](../adr/0006-contribution-signing.md).
