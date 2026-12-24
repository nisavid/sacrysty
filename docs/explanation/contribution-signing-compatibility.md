# Contribution-signing compatibility

Future updates to Sacrysty's main branch should satisfy the accepted GitHub
signature rule for evaluated PR commits and the squash result. This changes
future contribution compatibility at a separately recorded activation boundary.
Published main and retained bot history remain intact.

Source status: candidate; final source approval and activation pending.

## Contribution effects

An unsigned evaluated PR commit will need a compliant route even when GitHub
could sign the final squash. Local contributors may use GPG, SSH, or S/MIME
when GitHub accepts the evaluated commits. The design imposes no hardware,
provider, or key-ceremony requirement. DCO remains a separate truthful licensing
attestation, with its existing automated exemptions.

Squash becomes the only future main merge method. Before enforcement, disable
GitHub web rebase and retain disabled merge commits in applicable repository
and PR-rule settings. A locally signed rebase does not permit bypassing the
PR/update controls. Dependabot conflict rebase differs from GitHub web Rebase
and merge; qualify the actual bot operations relied on.

The [maintained procedure](../agents/commit-signing.md) states the four route
boundaries. Unexercised local methods and unqualified bot operations have no
repository-specific qualification claim. Cargo waits for its first real PR
before merge; its idle configuration does not block activation and supplies
no compatibility claim. Other named writers need separate creation/update-route
qualification before admission.

## Transition and availability

Before activation, record a disposition for each pending PR: finish under
current controls if otherwise ready, wait with activation deferred, or close
without merge. This candidate chooses no disposition, forces no bot rebase,
and authorizes no rewrite of another contributor's work. Ordinary corrections
remain subject to the settled contribution rules.

After activation, rejected commits wait. The accepted availability cost does
not authorize weakening the rule or introducing a standing bypass. An emergency
exception needs a separate explicit decision and a stated effect on the
guarantee. Unexpected route or configuration behavior pauses the affected route
and its claim.

## Unchanged public and private surfaces

This decision applies only to `nisavid/sacrysty`. It changes no Sacrysty
library/API, certificate-fixture semantics, custody model, adopter lock, release
signature, or deployment authority, and no Codiquary or other-repository policy.
It selects no new dependency or private adoption action. The platform guarantee
does not establish every author's consent, current key validity, independent
authenticity, reviewer approval, or release authority.

Source checks and installed invocation links prove neither downstream consumer
application nor hosted qualification or effective activation. Keep those gates
and final source review/approval separate, bound to their actual revisions and
observations as required by [ADR 0007](../adr/0007-contribution-signing.md).
