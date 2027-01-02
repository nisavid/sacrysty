# Contracts

This directory is reserved for normative contracts after their owning design
work settles them.

The [public domain model](domain-model.md) and its
[`public-record-envelope/v1`](schemas/public-record-envelope-v1.schema.json)
schema are the first accepted contract surface. They define public record
ownership, versioned metadata, and an inert, namespaced extension container.
Protocol, authority, custody, and wire-operation semantics remain with their
owning Wayfinder decisions.

[certificate-case-evidence-v1.md](certificate-case-evidence-v1.md) is a proposal
under review, not an accepted contract;
[ADR 0007](../docs/adr/0007-certificate-case-evidence.md) lists what remains open.
