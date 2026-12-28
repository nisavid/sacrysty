# Contribution-signing trust boundary

The accepted design establishes GitHub signature acceptance for evaluated PR
commits and the resulting main commit after a recorded activation boundary.
It relies on GitHub's verdict and rule evaluation. This rationale carries that
accepted design boundary into source for affected threat review.

Source status: candidate until merged; approved source on main; not activated.

## Assets, actors, and controls

The protected asset is the prospective contribution record for main under
[ADR 0006](../adr/0006-contribution-signing.md). Local humans, GitHub web
edits/squash, GitHub Actions Dependabot, and later-qualified Cargo Dependabot
are the selected routes. Their exact creation/update operations need evidence
under the reviewed configuration. A contributor supplies commits and attributed
identities; GitHub supplies verification metadata, mergeability evaluation,
platform squash signatures, and effective repository/rule controls. An agent
that commits in a contributor's checkout under the local route is that
contributor's tool, not a separate actor: the contributor supplies its commits
and answers for them.

The [procedure](../agents/commit-signing.md) separates these controls from DCO,
review, maintainer approval, release authority, and adopter authority. A valid
platform signature cannot replace those independent decisions. GitHub's rule
does not itself implement the supported-writer list.

## Accepted limits and review scenarios

| Boundary | Accepted limit or consequence | Evidence still needed |
| --- | --- | --- |
| Attributed authors and platform verdict | Partially verified commits can be accepted in the documented vigilant-mode case. Acceptance does not prove every attributed author's consent or independent authenticity. | Final threat review must retain the platform meaning without substituting a stronger identity claim. |
| Key validity and persistent verification | A recorded verification verdict can survive later expiry or revocation. Acceptance does not prove current key validity. | Hosted receipts must state platform verdicts and limits; no independent verification or executed expiry/revocation case is inferred. |
| Agent-made local commits | The contributor answers for every such commit, on the local route or off it and whether or not the agent kept to the procedure's bounds. Where the contributor's Git signs without a prompt, including while an unlock the contributor gave earlier is still held, a misdirected agent can sign whatever it commits, with no contributor action on that commit. The signature shows only that the contributor's key signed the commit; it does not show that the contributor wrote, read, or approved the content or was present. A prompt bounds use of the key only; the compromise row states what an agent can do on GitHub. The guarantee does not tell such a commit from a hand-made one, and nothing enforces the procedure's bounds on an agent. | Where agent-made commits are relied on, an exercised commit whose receipt says an agent made it. No evidence is claimed that an agent stayed within the bounds. |
| Compromised contributor account, credential, or signing key | The guarantee neither detects nor stops it. A commit signed with a compromised key can be accepted like any other. A compromised account can use the web route, where GitHub signs, with no contributor key. A compromised credential meets only what the hosted rules reject, since the rule enforces no writer list, and one with repository administration permission can change or delete the rules themselves: a bypass list does not limit that, and the no-bypass readback at activation shows nothing about a later change. Where an account holds the admin role, as a repository's owner does, a credential of that kind stored on that account holder's machine puts this within reach of an agent there. An agent misled or compromised inside a contributor's checkout has the effect of a stolen key wherever that key signs without a prompt, and of a compromised account or credential wherever it can act on GitHub through a stored credential, a signed-in browser, or another tool; a prompt on the key bounds only the first. Nothing on GitHub enforces the procedure's approval rule for an agent's pull-request merge, whatever tool the agent uses; one authorized agent can both approve and merge, so the rule is no barrier against that agent. Any credential, session, or tool that can comment as the maintainer can also post the approval record that ADR 0006 relies on, so that record is no stronger than the custody of that account. The attributed-author and key-validity rows state what the resulting verdict does not prove. This policy selects no detection, revocation, or recovery step. | None claimed; no compromise, revocation, or recovery case is executed or inferred. |
| PR history and squash | A platform-signable squash does not excuse an unsigned evaluated PR commit. | Positive evaluated-history and squash evidence plus real unsigned-PR-history rejection under the reviewed configuration. |
| Merge method | GitHub web rebase rewrites without contributor signing; Dependabot conflict rebase is a different operation. | Squash-only prerequisites and exact relied-on bot update operations must be qualified before their claims. |
| Availability and exceptions | Rejected commits wait; no standing bypass actor is added. | Effective no-bypass readback at activation; any emergency exception requires a new explicit decision and a qualified statement of its effect. |
| Preparation and activation | A source pass or staging result does not establish target settings, consumer invocation, or activation. | Separate grants, target readback, activation boundary, and revision-bound actual receipts. |

These are design limits and review scenarios, not discovered vulnerabilities or
measured hosted outcomes. The agent and compromise rows state what the owner's
four later choices, recorded in ADR 0006, add to the accepted design; the
affected threat review and the maintainer's approval of each revision cover
them. Historical attribution or valid metadata does not establish a UI gesture,
human approval, arbitrary Bot/App compatibility, or complete route coverage.
Unobserved or changed operations remain unqualified.

The procedure's bounds on an agent follow from the agent row. A touch or
passphrase prompt, where the key setup asks for one, is the only point at which
a contributor acts on a signature, so only the contributor answers it and the
route asks no one to remove it. Key material that an agent reads can
leave the machine in anything the agent writes or sends, so the route gives the
agent none. A change that an agent makes to how a commit is signed, by setting,
environment, or another command, can bring a held key into use or point signing
at another program, and one that drops a signature overrides the contributor's
own choice to sign, so the agent makes none and stops when a configured
signature cannot be made; after activation a commit made unsigned to get past a
failure would also block the merge. None of this depends on the guarantee, so
the bounds hold from the time this source is on main. An agent that runs
elsewhere, or holds an identity or key of its own, is a different actor with
different custody, so it needs its own route review. Compromise has its own row
because the attributed-author and key-validity rows say what a verdict does not
prove but not that the guarantee leaves compromise undetected, and because the
owner's two 2026-12-24 choices add a way to misuse a key without stealing it.

## Source and evidence boundaries

The documentary checker reads only the listed source Markdown and value-free
test material. It checks a finite textual boundary and cannot assess trust
adequacy. It executes no signing key, provider, hosted service, or custody path.
Existing signing-profile and FIDO conformance, and the reserved certificate
cases, remain outside this increment.

Keep original receipts intact when correcting observation chronology with a
distinct successor. Record historical observation, actual acceptance observation,
and later effective closure separately. A clean later receipt does not rewrite
an earlier adverse review or audit result or grant source, signing, or
activation authority.

Each final source revision needs independent source-policy and affected
threat review and maintainer approval before it reaches main. Route
qualification, pending-PR disposition, and activation remain open gates after
that. This rationale makes no new security decision or production claim.
