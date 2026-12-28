# Prepare and consume contribution-signing evidence

Use this procedure before local checkpoint/publication, merging a PR or choosing
a merge method, bot-PR corrections, genesis signing-decision consumption, or
enabling a new writer in `nisavid/sacrysty`. Read the procedure from that
repository's main, freshly fetched, not from a working branch. Before dependent
work, record the commit of main it was read at and the Git blob ids at that
commit of the four files that carry the status line:

```sh
git rev-parse \
  <commit>:docs/agents/commit-signing.md \
  <commit>:docs/adr/0006-contribution-signing.md \
  <commit>:docs/explanation/contribution-signing-threats.md \
  <commit>:docs/explanation/contribution-signing-compatibility.md
```

The maintainer's approval of that revision names its head commit, as ADR 0006
sets out; run the same command at that commit, fetching
`refs/pull/<number>/head` of the merging pull request if the clone lacks it.
Only when all four ids are equal are those files on main the reviewed revision;
edits to other files do not change it. If any id differs or cannot be read, or
no approval names a commit to compare with, stop before dependent work and
report it.

Source status: candidate until merged; approved source on main; not activated.

The owner accepted the policy design recorded by
[ADR 0006](../adr/0006-contribution-signing.md). This file is the procedure for
that design. Neither reading it nor passing its documentary checks authorizes
signing, hosted operations, settings changes, or activation. Obtain the
authority for the actual next increment before execution. Before the activation
boundary no commit needs a signature, and a contributor may sign or not as they
choose: this procedure is no reason to add or suppress signing, and it neither
changes how merges are made nor grants authority to make one. What the Writer
routes section puts on or off a supported route takes effect at that boundary.
Of what that section says about agents, three things apply earlier, from the
time this source is on main. The contributor answers for every commit their own
agent makes on their machine under their Git identity, on the local route or
off it and whether or not the agent kept to the bounds. Those bounds hold: the
paragraph under Writer routes that begins "Under this route an agent signs",
and its list. And every merge of a pull request that an agent makes, whatever
tool it uses, still needs its own approval, as that section says. None of the
three requires a signature.

## Guarantee

Starting at a separately recorded activation boundary, future updates to
`refs/heads/main` require GitHub signature acceptance for the PR commits GitHub
evaluates and the resulting main commit. GitHub can evaluate introduced PR-head
commits even when squash does not retain them as main ancestors. An unsigned
evaluated PR commit can block an otherwise platform-signable squash.

Preserve published main and retained bot history. Feature-branch storage,
pre-activation history, tags, releases, and unreachable commits are outside the
guarantee. This decision applies only to `nisavid/sacrysty`.

The selected guarantee uses GitHub's documented semantics: the vigilant-mode
case permitting Partially verified commits, and persistent verification records
that can survive later key expiry or revocation. A platform verdict does not
establish every attributed author's consent, current key validity, independent
contributor authenticity, reviewer approval, or release authority. API
`verification` metadata is GitHub's verdict, not an independent verifier result.
See [signed-commit rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-signed-commits)
and [verification semantics](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification).

Keep DCO signoff as its separate licensing attestation under
[the DCO procedure](dco-provisioning.md). A signoff does not satisfy signing;
a signature does not satisfy DCO. Preserve the settled DCO automated exemptions
and existing PR, check, linear-history, and review-thread controls. Source-policy
review and explicit maintainer approval remain separate. This procedure does
not claim that the hosted configuration requires a positive approving-review
count or that approval events occurred.

## Writer routes

| Route | Required contribution behavior | Qualification boundary |
| --- | --- | --- |
| Local humans | GPG, SSH, or S/MIME when GitHub accepts each evaluated commit; truthful DCO signoff remains required. Includes agent-made commits within the bounds stated below this table. | Exercise the method relied on at activation, its evaluated PR history, required checks, and verified squash. If agent-made commits are relied on, exercise one and say in its receipt that an agent made it. Unexercised methods have no repository-specific qualification claim. |
| GitHub web edits and squash | GitHub-signed web commits and Squash and merge. | Exercise a representative web-edit PR and its squash under the reviewed configuration. Web-flow attribution alone does not identify a UI gesture or human approval. |
| Dependabot GitHub Actions | Accepted evaluated commits for the exact creation and update operations relied on, with DCO unchanged. | Use a real bot PR and the relied-on refresh/conflict-rebase operations, required checks, and verified squash. Historical valid metadata is an input, not complete route qualification. |
| Dependabot Cargo | Keep the configured route unqualified until its first real PR qualifies it as step 3 sets out. | An idle route does not block activation. Withhold its compatibility claim; do not fabricate an update for evidence. |

The local route includes a commit that an agent makes in a contributor's own
checkout, on that contributor's machine, at that contributor's direction, and
under that contributor's Git identity and existing Git configuration. The
contributor answers for every commit their own agent makes on their machine
under their Git identity, on this route or off it and whether or not the agent
kept to the bounds below: GitHub cannot tell such a commit from a hand-made one,
and nothing enforces the bounds. A DCO signoff stays the attestation of the
person it names. The Git committer identity is what counts: the author can be
someone else when the agent replays that person's commit by rebase, cherry-pick,
or amend, and a message trailer that names an agent, such as `Co-Authored-By`,
does not move the commit off the route. The route does not cover an agent hosted
or run elsewhere, even one that can reach the contributor's key or credentials,
or an agent that commits under a Git identity, or signs with a key, other than
the contributor's; each is a later named writer. Every merge of a pull request
that an agent makes needs its own approval, before the activation boundary and
after it, whatever tool it uses; GitHub's API (`gh` included) and a signed-in
browser are examples, not the limit. For this rule, when an agent sets GitHub
to merge a pull request automatically (such as by enabling auto-merge), the
agent makes the merge and needs that approval first. The maintainer, or an
agent the maintainer has authorized to approve, gives that approval for that
particular pull request, and may do so through an approving review on GitHub;
the authorized agent that approves may also make the merge. Neither a review
app's automatic approval nor a go-ahead from an agent without that authority is
enough, and an approving review does not become this approval just because
GitHub requires or counts it.
This approval rule does not cover a local `git merge`, `git pull`, or rebase
in a contributor's checkout, and an authorized agent does not give the explicit
maintainer approval ADR 0006 requires for this source. An agent's use of
GitHub's API (`gh` included) for a pull-request merge or any other write of
commits or refs is an API route, which the closing paragraph of Qualification
and activation keeps outside supported routes.
Pushing covered commits with Git is publication under the destination's
contribution rules; this route neither grants nor withholds it.

Under this route an agent signs with the contributor's key in one way only:
where the contributor's Git already signs, the agent's commit, a replayed one
included, is signed like any other. That signature rests on the contributor's
direction and configuration; this procedure grants none, and step 2 still
governs signing done for qualification. Acting under this route, an agent does
none of the following:

- making a commit, or having another agent make one, whose signing differs
  from what an ordinary `git commit` does there in the session as the agent
  finds it: a signature added, dropped, or made with another key or program,
  whether by an option, configuration, the environment, or another command;
  only the contributor changes these, and a stash entry, which Git writes
  unsigned even where it signs commits, is not a commit for these bounds unless
  the agent makes a branch or a pushed ref contain it;
- answering a touch, passphrase, or other unlock prompt, asking for, storing,
  or entering what unlocks the key, or changing caching to avoid the prompt;
  only the contributor answers it;
- generating, importing, exporting, or registering a signing key, each of which
  step 2 keeps under its own named grant, or reading, copying, or printing
  private key material;
- committing unsigned, or with another key or identity, after signing fails or
  a prompt goes unanswered; the agent stops and reports the failure.

Admit no additional writer in this increment. A later named writer needs its
own reviewed creation/update route, actor, operation, controls, and availability
evidence. GitHub's signed-commit rule does not enforce a named-writer allowlist.
Generic Bot/App signing documentation does not qualify an arbitrary bot client.

Future main updates use squash only. At enforcement, GitHub web Rebase and merge
and merge commits must both be disabled in the applicable repository and PR-rule
settings; step 5 reads the settings back and changes only what is not already
so. GitHub web rebase rewrites commits without signing them on the contributor's
behalf. Dependabot conflict rebase is a different operation and needs its own
evidence. Human-added commits can change Dependabot update behavior. Reading
this procedure supplies no overwrite, skip-string, forced-rebase, or
history-rewrite authority. See
[merge methods](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/about-merge-methods-on-github)
and [Dependabot updates](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/manage-dependabot-prs).

## Qualification and activation

Work in ordered increments; complete and retain each gate before dependent
execution. Source preparation uses value-free material and no new dependencies.

1. Freeze the complete source candidate: this procedure, ADR, consumer links,
   [threat rationale](../explanation/contribution-signing-threats.md),
   [compatibility analysis](../explanation/contribution-signing-compatibility.md),
   and documentary conformance. Run the repository and whitespace checks and
   owning non-hosted source checks after inspecting effects. Obtain independent
   source-policy and affected threat review and explicit maintainer approval
   on the same final revision. A source pass proves only that source layer.
2. Obtain a bounded grant for actual hosted resources, actors, settings,
   disposable commits, and signing operations. A grant for signing operations
   does not imply generating, registering, importing, or exporting a signing
   key; each needs its own named grant. Preserve staging-to-target transfer
   limits. Constructed bot responses cannot replace real Dependabot evidence;
   documentation does not show that vigilant-mode or persistent-record cases
   were executed.
3. Qualify the local method, web-edit/squash route, and actual GitHub Actions
   Dependabot operations relied on at activation. Retain accepted evaluated PR
   commits, required checks, and the verified squash result. Show rejection of
   an unsigned evaluated PR commit despite an otherwise platform-signable
   squash. Until step 5, take this rejection and every other observation that
   needs the signed-commit rule in force from a non-target staging repository,
   and change no rule or setting on `nisavid/sacrysty`. Cargo qualifies on its
   first real PR: before merge, its accepted evaluated commits for the creation
   and relied-on update operations and its required checks; the verified squash
   is recorded afterward as confirmation.
4. Record a disposition for every pending PR: finish under current controls
   if otherwise ready, wait with activation deferred, or close without merge.
   This source selects no current PR disposition. Preserve published history
   and retained bot commits; the migration performs no automatic rewrite.
5. A staging pass is not target activation. For target activation, each
   capture reads all rulesets in full and repository merge settings:

   a. If any capture, record, or write fails or is unclear, stop that step
      and make no further write of the original kind (write no control if a
      capture or pre-write record fails or is unclear; try no other undo if
      an undo does). Capture whatever can be read, update any open record
      if possible, report what happened, and record no boundary.

   b. An activation record opens before the first write and stays open until
      a capture confirms the activated state, a reconciled state authorized
      under c, or that every control the activation tried to change is back
      as it was (any created ruleset absent, any undo verified). While a
      record is open, take no new baseline and start no new activation.

   c. Settle an open prior record by comparing it with a live capture. Any
      corrective change or acceptance of live drift needs separate authority
      (the earlier activation authority does not cover it). If changes are
      authorized, apply only them and confirm the authorized state with an
      immediate capture. Record and report the outcome, closing the record
      only when b is met.

   d. Capture existing target controls. Freeze the intended signed-commit
      change and any merge-method change that capture shows is still needed,
      alongside retained protections, and obtain separate activation
      authority.

   e. Immediately before applying, repeat the capture. If it differs from
      the first capture, stop without writing, report every difference, and
      record no boundary.

   f. If both captures match, before any write, save them and the intended
      changes in a new open record where a successor can read it.

   g. Apply only those authorized changes and immediately repeat the capture.

   h. If applying succeeded and the post-apply capture equals the pre-apply
      capture with all and only those changes in effect, apart from
      `updated_at` on an edited ruleset or server-assigned fields on a
      created ruleset, record the activation boundary, close the record, and
      retain effective target readback for main, signed commits, both
      merge-method settings, no bypass actors, DCO, and the existing
      PR/check/linear-history/review-thread controls. Bind target-route
      observations to that effective configuration.

   i. Otherwise, record no boundary. Undo a control this activation tried to
      change only if the post-apply capture succeeded and shows that control
      differs from the pre-apply capture solely by that attempted change
      (with the allowances in h): restore an edited ruleset or repository
      merge settings to the pre-apply capture, and delete only a ruleset
      this activation created. Leave every other control untouched.

   j. After any undo attempt, immediately repeat the capture to confirm each
      restored control matches the pre-apply capture (apart from `updated_at`
      on a restored ruleset), each deleted ruleset is absent, and every other
      control matches the post-apply capture. Whether or not an undo ran,
      record the outcome, report every error, difference, and unrecovered or
      unconfirmed state, and close the record only when b is met.

After activation, rejected commits wait. Keep no standing bypass. A route that
cannot satisfy the accepted requirement pauses along with its claim. An
emergency exception needs a separate explicit decision naming actor, trigger,
scope, review, and effect on the guarantee; affected commits do not satisfy the
unqualified guarantee. An API, App, or queue route remains outside supported
routes until separately qualified.

## Consumer evidence

Local checkpoint/publication loads destination contribution rules and this
procedure before producing commits. Merge tasks load it before merging a PR or
choosing a merge method. Bot-PR corrections load it before changing
contributions. Genesis loads it before recording the signing decision as
settled. Future writer enablement loads it before admitting a route. The
standing `checkpointing-and-publishing-git-work` skill consumes repository
policy; this source changes no global skill or installed projection.

Evaluate discovery separately from application. Relevant local publication,
merge, bot correction, genesis, and writer-enablement tasks must find the
procedure. DCO-only inspection and certificate-case work acquire no signing
actuation. Record actual success, rejection, and no-op application evidence in
the owning work. A no-op invocation cannot stand in for negative discovery.
Static link checks do not establish that an agent found or applied a procedure.

Retain receipts bound to the procedure/policy revision, GitHub.com surface and
observation time, API version, exact actor and operation, base/head/result
commits, effective settings and check sources, platform verdicts, and limits.
Separate actual observation time from any later acceptance or closure time;
preserve earlier receipts when a distinct successor corrects their chronology.
Do not turn an earlier review or hold release into later human acceptance.
Receipts carry no key material, tokens, or other credentials.

Source review and checks, procedure installation, consumer invocation, hosted
qualification, pending-PR disposition, and activation each need their own
evidence. A changed candidate, route, setting, or evidence dependency renews
affected passes. Complete only the authorized increment and hand back its
revision, actual evidence, limits, and remaining gates. This source reports no
hosted verdict, effective settings, consumer invocation, or activation.
