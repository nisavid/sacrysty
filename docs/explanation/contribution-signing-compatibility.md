# Contribution-signing compatibility

Future updates to Sacrysty's main branch should satisfy the accepted GitHub
signature rule for evaluated PR commits and the squash result. This changes
future contribution compatibility at a separately recorded activation boundary.
One effect starts earlier, when this source is on main: the bounds on a
contributor's agent, described under Contribution effects. Published main and
retained bot history remain intact.

Source status: candidate until merged; approved source on main; not activated.

## Contribution effects

An unsigned evaluated PR commit will need a compliant route even when GitHub
could sign the final squash. Local contributors may use GPG, SSH, or S/MIME when
GitHub accepts the evaluated commits. Commits that a local agent makes for a
contributor count as that contributor's, and the contributor answers for them.
The [procedure](../agents/commit-signing.md)'s bounds on that agent apply from
the time this source is on main and require no signature: the agent commits
with the contributor's Git as it is configured and changes no signing setting
in either direction. Where that Git does not sign, the agent's commits are
unsigned and nothing changes before activation. Where it signs by default, the
agent's commit is signed when no prompt is needed, as while an unlock the
contributor gave earlier is still held. Whenever the signature cannot be made,
the commit is not made and the agent stops and reports: that covers a touch or
passphrase prompt, and also an agent shell that cannot show the prompt or reach
the key agent. The contributor then makes the commit, or changes their own
setup; before activation that can include turning signing off, which the agent
does not do for them. The design imposes no hardware, provider, or key-ceremony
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
