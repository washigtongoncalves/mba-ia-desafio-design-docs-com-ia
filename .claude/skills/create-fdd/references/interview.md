# Interview to gather the FDD

Use this only when there is no transcript or equivalent material. Conduct it in the user's language. Here the items originate from the user, so transcript tracing does not apply; agree with them on how to record the origin. The code is still a source: read it before asking, and don't ask what it already answers.

## How to conduct it

- One question at a time, no double questions, in simple technical language.
- If the user doesn't know, offer 2 or 3 plausible options and your recommendation.
- At the end of each stage, summarize what you understood in 3 to 6 lines and ask for confirmation.
- If something is inconsistent, say so and resolve it before moving on.
- Anything still in doubt goes into the FDD marked "(hipótese)".

Start by asking for a technical summary of the feature and why it is needed now.

## Stages

1. **Context:** technical problem, how it fits the current system, who takes part, where the feature ends.
2. **Technical goals:** measurable results and guarantees that must always hold.
3. **Scope:** what is in this delivery and what is explicitly out.
4. **Flows:** main path and variations, step by step, with where data is validated, stored and sent out.
5. **Public contracts:** routes or signatures, examples, headers, status codes, size and time limits, who may call them.
6. **Errors and fallback:** what can fail, what the system does, timeouts, retries, what must never happen.
7. **Observability:** metrics, logs, tracing, alerts, sensitive data that can't be logged.
8. **Dependencies:** versions, services, impact on existing interfaces, configurable parameters and defaults.
9. **Acceptance criteria:** objective, verifiable sentences, with targets if they exist.
10. **Risks:** probability, impact, mitigation and contingency.
