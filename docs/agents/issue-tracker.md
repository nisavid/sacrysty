# Issue tracker

Issues and Wayfinder maps live in this repository's GitHub Issues. Use the
GitHub CLI for read and write operations.

The [implementation map](https://github.com/nisavid/sacrysty/issues/1), labelled
`wayfinder:map`, is the canonical route. Its child issues and native blocked-by
relationships define the frontier. A ticket on the frontier is free to take only
while nobody has it and its Linear status is Todo: one that has to wait may have
no blocker. Without access to Linear, read the ticket's body, labels, assignee,
comments, and linked pull requests, work out its status from the table below, and
take it only if the result is Todo.

Claim a ticket by assigning it to the driving developer before work. The assignee
alone shows whether somebody has a ticket. A dated comment that starts with
"Claim" only says who was working on it from that date. Record a resolution
comment, update the map's decision index when applicable, and close the ticket
last.

For genesis integration and downstream evidence handoffs, follow
[genesis validation](genesis-validation.md) at the candidate's source revision.

## Linear statuses

The status says what is true now. Set it from the facts, not from what the plan
was.

The first row that fits decides.

| What is true | Status |
| --- | --- |
| It is finished | Done |
| It won't be done | Canceled |
| It is a map (labeled `wayfinder:map`) and has child issues | In Progress while a child is In Progress or In Review, otherwise Backlog |
| It is on hold | Backlog, with a note |
| The pull request whose merge will finish it is open and ready for review, not a draft | In Review, until the merge |
| Somebody has it and is working on it, or is waiting briefly to go on | In Progress |
| Nobody has assessed it yet | Triage |
| It can't start or go on | Backlog, with a note if it was started |
| Anything else: it can be started | Todo |

**Where to set it.** Set the status in Linear on the issue that is synced with
exactly this issue's URL (`syncedWith` in Linear's tools). A plain link to the
issue doesn't count. Without access to Linear, leave the status as it is and
report the change that is due.

**Linear also moves issues by itself** when a linked pull request changes.
Opening a draft, for example, can move an issue back to Todo. This happens a few
seconds later. So after you open, convert, mark ready, merge, or close a pull
request, wait a minute, read the issue's status, and set it again from the
table.

**Assessing an issue takes it out of Triage.** When you label an issue as ready,
set its status from the table in the same step. An issue waiting for information
goes to Backlog.

**Close an issue labeled `wontfix` as not planned,** and then check that it
reads Canceled. If it reads Done, set it to Canceled.

**When your work has to wait,** write a comment that says what it waits for. If
another issue blocks it, set the blocking link. If you can go on with another
part, or the wait is short and you will go on yourself, keep the issue. Put it
down if the work has stood still or will stand still for more than seven days,
or if you won't go on and nobody takes it over from you. To put it down, say in
the comment what is done, where it is, and what has to happen before the work
goes on. Take your name off it. Then set the status from the table again. That
is usually Backlog, but a ready pull request whose merge will finish the issue
keeps it In Review, and a map follows its own row.

**A hold always puts the issue down,** with its note. If you put the issue down
and its ready pull request is waiting for anything other than a review or the
merge, give the issue a hold, or turn the pull request back to draft.

**When the last blocker is gone,** read the comment about the wait, and then set
the status from the table. Don't count on an issue to move by itself.

**Read it back.** After each change, read the issue in both GitHub and Linear.

**Hold notes.** A hold note gives the date, the owner, the reason, and what ends
the hold. Write it before moving the issue to Backlog. A map on hold still gets
its hold note, and its status follows the map row.

**Assessed issues.** An issue with a recorded intake counts as assessed even
without a label. An issue with a `wayfinder:` label other than `wayfinder:map`
counts as assessed, unless it is labeled `needs-triage`.

[Provingkit's tracker page](https://github.com/nisavid/provingkit/blob/main/docs/agents/issue-tracker.md)
explains these status rules. Where the two pages differ, this repository's page
decides. Its claim lines and leases apply only in a repository whose own tracker
page carries them.

### Pass issue text through a file

Write every title, body, and comment with your file tool, each to a new file at
a path you choose in a folder of your own (`mktemp -d` makes one). Give the
command only that path, never the text itself, and keep double quotes around
`$(cat <file>)`. Write out the file's full path, in quotes if it has a space,
and check that the file exists before you run the command. With `gh api`, pass a
text field only as `-F <field>=@<file>`. This rule covers issues and pull
requests, including `gh` commands without an example below.

- **Create an issue:**
  `gh issue create --title "$(cat <title-file>)" --body-file <body-file>`
- **Comment on an issue:** `gh issue comment <number> --body-file <file>`
- **Close an issue:** post the explanation with
  `gh issue comment <number> --body-file <file>`, then run
  `gh issue close <number>`, or `gh issue close <number> --reason "not planned"`
  to close as not planned. On an already-closed issue,
  `gh issue close --comment` drops the comment and still exits 0.
- **Resolve a Wayfinder ticket:**
  `gh issue comment <number> --body-file <answer-file>`, then append a context
  pointer (gist and link) to the map's Decisions-so-far, then run
  `gh issue close <number>`.
