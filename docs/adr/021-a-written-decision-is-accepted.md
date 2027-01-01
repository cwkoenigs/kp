# ADR-021: A written decision is accepted until a later one replaces it

## Status

accepted

Supersedes: ADR-020

## Date

2027-01-01

## Context

The skill marked every decision as proposed unless a person had made it. On an existing repository it asked the owner to confirm eight choices that the project had long been using. The owner answered that an ADR is always accepted until it is reversed, and asked for this change.

## Options considered

1. **Accepted by default, with the agent's own choices marked** (chosen): the record says what holds, and a person can still see which choices to question.
2. **Accepted only when a person decided it** (ADR-020): keeps an agent's choice from passing as the person's, and asks for a yes to things that are already in use.

## Decision

This replaces one rule of ADR-020, that only a human decision is accepted. Everything else in ADR-020 still holds.

- The status of a written decision is `accepted`. It holds until a later ADR replaces it.
- It is `proposed` when nothing uses it yet and the person did not decide it. It is also `proposed` when an agent chose it and it would replace an older decision, so that an agent cannot reverse a decision by itself.
- Context says who chose it, also when that was the agent. The report at the end of a write-up marks those with "my choice".
- The push check stays as it is. Older records keep the status they have.

## Consequences

People are asked less. An agent's choice holds without a yes, so the mark in the report and the line under Context are what shows it. Existing projects get the new rule with `kp guidance --restore`, and the skill updates by itself.

## Validation

Set up an existing repository: the decisions found in its files are accepted, and the report asks for no confirmation. Let an agent choose something during work: the report marks it.

## Review date

None set.
