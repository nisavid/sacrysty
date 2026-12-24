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
platform squash signatures, and effective repository/rule controls.

The [procedure](../agents/commit-signing.md) separates these controls from DCO,
review, maintainer approval, release authority, and adopter authority. A valid
platform signature cannot replace those independent decisions. GitHub's rule
does not itself implement the supported-writer list.

## Accepted limits and review scenarios

| Boundary | Accepted limit or consequence | Evidence still needed |
| --- | --- | --- |
| Attributed authors and platform verdict | Partially verified commits can be accepted in the documented vigilant-mode case. Acceptance does not prove every attributed author's consent or independent authenticity. | Final threat review must retain the platform meaning without substituting a stronger identity claim. |
| Key validity and persistent verification | A recorded verification verdict can survive later expiry or revocation. Acceptance does not prove current key validity. | Hosted receipts must state platform verdicts and limits; no independent verification or executed expiry/revocation case is inferred. |
| PR history and squash | A platform-signable squash does not excuse an unsigned evaluated PR commit. | Positive evaluated-history and squash evidence plus real unsigned-PR-history rejection under the reviewed configuration. |
| Merge method | GitHub web rebase rewrites without contributor signing; Dependabot conflict rebase is a distinct route. | Squash-only prerequisites and exact relied-on bot update operations must be qualified before their claims. |
| Availability and exceptions | Rejected commits wait; no standing bypass actor is added. | Effective no-bypass readback at activation; any emergency exception requires a new explicit decision and a qualified statement of its effect. |
| Preparation and activation | A source pass or staging result does not establish target settings, consumer invocation, or activation. | Separate grants, target readback, activation boundary, and revision-bound actual receipts. |

These are accepted design limits and review scenarios, not discovered
vulnerabilities or measured hosted outcomes. Historical attribution or valid
metadata does not establish a UI gesture, human approval, arbitrary Bot/App
compatibility, or complete route coverage. Unobserved or changed operations
remain unqualified.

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
specialist review and maintainer approval before it reaches main. Route
qualification, pending-PR disposition, and activation remain open gates after
that. This rationale makes no new security decision or production claim.
