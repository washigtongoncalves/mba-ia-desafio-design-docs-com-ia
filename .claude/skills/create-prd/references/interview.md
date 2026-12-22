# Interview to gather the PRD

Use this only when there is no transcript or equivalent material. Conduct it in the user's language. Here the items originate from the user, so transcript tracing does not apply; agree with them on how to record the origin.

## How to conduct it

- One question at a time, no double questions, in simple language.
- If the user doesn't know, offer 2 or 3 plausible options.
- At the end of each stage, summarize what you understood in 3 to 6 lines and ask for confirmation.
- If something is inconsistent, say so and resolve it before moving on.
- Anything still in doubt goes into the PRD marked "(hipótese)".

Start by asking for a quick summary of the feature and why it is needed now.

## Stages

1. **Context:** product, audience, existing or new system, business goal.
2. **Problem:** what happens today, a real example with approximate numbers, what has already been tried.
3. **Goals:** measurable result, metric and target.
4. **Scope:** what is mandatory in this delivery and what stays out.
5. **Functional requirements:** for each one, name, description, main flow, variations, errors and priority.
6. **Non-functional requirements:** performance, availability, security, observability, reliability, compliance.
7. **Architecture:** where it runs, synchronous or asynchronous communication, components, integrations. If there is no vision yet, suggest 2 or 3 options with pros and cons.
8. **Decisions:** what has been decided, why and at what trade-off.
9. **Dependencies:** what must come from another team or be ready beforehand.
10. **Risks:** probability, impact, mitigation and contingency.
11. **Acceptance criteria:** objective, verifiable sentences.
12. **Tests:** mandatory types and validation approach.

## Default values

Only in this mode, and always marked "(hipótese)": p95 under 150 ms for synchronous APIs; 99.9% availability for systems facing external customers and 99.5% for internal ones; structured logs, per-endpoint error metrics and tracing; authentication, role-based authorization and auditing of sensitive changes.
