# Certificate-case source candidate

This directory retains proposed inert evidence schemas and source-input
identities for the six-case construction plan. No builder or Cargo lock has
been implemented here. The eventual test-data builder is retained with a
complete lock and `publish = false`, subject to its owning dependency, schema,
cryptographic, method, and source reviews. Source preparation is not a build
or execution grant.

Start with `contracts/certificate-case-evidence-v1.md`, the proposed profile,
ADR 0007, and `DEPENDENCY-PROPOSAL.md`. The schema files are the candidate field
definitions. The specification schema owns the construction and the six cases.
The inspection and result schemas repeat, as constants, the rows that follow
from them, and the bundle joins hold those constants to the specification.
`source-inputs.json` identifies existing public repository inputs and maintained
process/genesis methods at the consumed revision.

The source checker refuses a schema file here that exceeds its size, string,
nesting, or container limits; the
[contract](../../contracts/certificate-case-evidence-v1.md#direct-check-limits)
states them. Those authored-source limits are separate from the time, stream,
and file limits that a later builder or verifier process must run under.

The current source-only commands and their finite effects are in the grammar
proposal.

Before later construction or verification, require the reviewed builder and
complete lock, explicit execution authority, selected observed executable
closure, and the disposition of every blocking review requirement in ADR 0007.
Maintained process, cleanup, private/public-root, and genesis requirements
remain pending execution and review; this source supplies no runtime,
containment, cleanup, admission, support, or qualification claim.
