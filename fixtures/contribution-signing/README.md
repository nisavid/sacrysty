# Contribution-signing documentary fixture

`documentary-links.json` contains value-free Markdown fragments for testing the
source checker's public `check_documents` interface. It is a deliberately small
link/status/route-table specimen, not a complete contribution policy or a
qualification receipt. The maintained procedure and ADR carry the source;
independent review must assess their complete meaning.

Regressions mutate the fragments in memory and check invalid-UTF-8 reads in a
temporary directory. No Git commit, signature, hosted response, key material,
provider, or operational consumer is represented or executed. A passing result
proves only the documentary checks exercised.
