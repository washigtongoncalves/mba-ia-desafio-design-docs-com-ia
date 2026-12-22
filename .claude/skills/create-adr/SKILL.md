---
name: create-adr
description: Creates, revises or supersedes ADRs (Architecture Decision Records) at docs/adrs/ADR-NNN-titulo.md, in MADR style, from decisions made in a meeting transcript and checked against the codebase, tracing each one to its origin in docs/TRACKER.md. Use it whenever the user asks for an ADR, wants to record or document an architectural decision ("gere os ADRs", "registra essa decisão", "por que escolhemos X"), wants to turn a meeting into decision records, says a recorded decision changed, or asks to fix, review or link files in docs/adrs, even if they don't name the skill. Do not use it for a PRD, RFC, FDD or implementation plan.
---

# Create ADRs

Record each architectural decision in its own short document: the situation that forced a choice, what was chosen, what was turned down and what the choice costs. The reader is someone who arrives a year later and asks "why on earth is it like this?".

These instructions are in English, but **write the ADRs and the tracker rows in Brazilian Portuguese**, in simple and direct language, without em dashes ("—"). Text shown in Portuguese below (section titles, field labels, markers) is output: copy it as is.

An ADR answers **why exactly this way**. The overall proposal belongs in the RFC, product requirements in the PRD, and how to build it (table schema, function signature, full payload, endpoint contract) in the FDD. Detail copied into an ADR goes stale at the first change, while the reason for the decision doesn't.

## Core rule: nothing without an origin

An ADR is evidence of what the team decided. An invented alternative or reason rewrites history, and nobody notices because it sounds sensible. So:

- Every decision, alternative and reason comes from a statement in the transcript or from the code.
- If something is your deduction, mark it "(inferido)". This is common in consequences: the team rarely lists all the costs of a choice, and pointing them out is useful as long as it is clear who is speaking. When a whole item is yours, one mark in its title or first line is enough.
- Something you checked in the code is a fact, not a deduction. Cite the file instead of marking it "(inferido)", or the reader will doubt what you verified.
- Prefer the alternatives the team actually discussed. If a decision had none, include one plausible alternative marked "(inferido)" and say it was not discussed.
- Don't invent the date. If the transcript gives no full date, write what it gives, for example "quinta-feira (data não informada na transcrição)".
- Don't cite files that don't exist in the repository yet, even if the meeting named them. Describe the component by its role, for example "processo worker separado".

## Which situation are you in?

- **New decisions:** follow the whole workflow.
- **An existing ADR records the decision wrongly** (it contradicts the sources it claims to follow): correct that ADR in place, changing only what is wrong. Missing decisions and other problems you come across go in the message to the user, not in new ADRs or new sections nobody asked for. The exception is a doubt about the very value you are correcting, which belongs under "Pontos em aberto".
- **An existing ADR records as accepted something the team turned down or postponed:** set the status to "Rejeitado", say who refused it and why, and fix only the sentences that claim it was accepted. Update its tracker rows to match. Don't delete the file on your own; ask the user, because a scope cut usually fits better in the PRD.
- **The team changed its mind:** the old ADR was right when written, so its text is history. Write a new ADR and touch only the "Status" section of the old one. See "Replacing a decision" in `references/adr-template.md`.

## Workflow

### 1. Gather the sources

Read the whole transcript (`TRANSCRICAO.md` by default), the existing `docs/adrs/ADR-*.md`, and the code the decisions touch. If the user describes a decision directly, without a transcript, that message is the source: ask for the alternatives and the reason if they are missing.

### 2. List the candidate decisions

Go through the transcript in order. For each choice, note who settled it and when, what else was on the table, and why it lost. Watch for these:

- **The last word wins.** Someone proposes, another person corrects. The origin is the statement that settled it.
- **The closing recap is not complete.** Decisions stated midway or after the goodbyes also count.
- **Open is not decided.** "Vamos observar", an unanswered suggestion or a postponed idea is not an accepted decision.
- **Check the numbers.** If two values given in the meeting don't add up, keep what was decided, write the doubt under "Pontos em aberto" and tell the user.
- **Claims about the code can be wrong.** Check them. If the code contradicts what was said, record what the code shows and tell the user.
- **Follow the mechanisms a decision relies on.** When the team reuses something that exists (access control, error handling, logging), read far enough to see whether it delivers what the decision expects. A rule that depends on a role, for example, is only as strong as the way someone gets that role. If it falls short, say so in the ADR and to the user.

### 3. Choose what deserves an ADR

A choice deserves its own ADR when most of these hold: there was a real alternative, changing it later would be expensive, and it affects several parts of the system or a contract with someone outside.

These don't deserve one:

- **A single value** (a timeout, a size limit, an interval). It goes inside the ADR of the decision it belongs to.
- **A requirement or a scope cut** (which screens exist, what stays for later). It belongs in the PRD.
- **An implementation detail** (file name, function signature, header list). It belongs in the FDD.

Group choices that would be reversed together, such as the retry policy and what happens when retries run out. Keep apart those that could change independently.

Number of ADRs: the course challenge asks for 5 to 8. Treat it as a hint to recheck your selection, not as a quota. If the meeting made three architectural decisions, write three ADRs and say so.

### 4. Write the ADRs

Use the structure in `references/adr-template.md`. Name each file `docs/adrs/ADR-NNN-titulo-em-kebab-case.md`, without accents, continuing from the highest existing number. Never renumber or reuse a number, because other documents point to it. Order new ADRs so that a decision comes before those that depend on it.

Link related ADRs in both directions, but only when knowing one changes how you read the other. If everything is linked to everything, the links say nothing.

### 5. Update the tracker

`docs/TRACKER.md` needs one row for each ADR and one for each alternative:

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| ADR-004 | docs/adrs/ADR-004-cache-em-memoria.md | Decisão | Cache em memória, sem serviço externo | TRANSCRICAO | [10:12] Ana; [10:14] Rui |
| ADR-004-ALT-01 | docs/adrs/ADR-004-cache-em-memoria.md | Alternativa descartada | Memcached | TRANSCRICAO | [10:13] Rui |

Fonte is `TRANSCRICAO` or `CODIGO`. Localização is the statement that settled the item, or the file path; separate multiple ones with "; ". For an alternative that nobody discussed, use the file that shows the existing pattern it would replace. Change only the `ADR-` rows, since the others belong to other documents.

If you can't fill in the location, the item was probably invented: remove it.

### 6. Verify

Run from the repository root:

```bash
python3 .claude/skills/create-adr/scripts/verify_adrs.py
```

The script checks names, numbering, sections, links in both directions, the tracker, and whether each cited statement and file exists. If existing ADRs come from another meeting, pass every transcript: `--transcript TRANSCRICAO.md OUTRA.md`. Fix the errors and run it again. Warnings are things to look at: fix them or tell the user why they stay.

It cannot tell whether a statement supports what the ADR claims. Do that yourself: reread each cited statement and confirm that it says that, that the reasons given are the team's, and that nothing rejected or open was recorded as decided.

### 7. Hand over

Keep the message short, since the detail is in the ADRs. Tell the user:

- which ADRs you created or changed, with the statement behind each correction when revising;
- what you left out and why, in a line or two;
- the doubts that could change a decision, up to five, most serious first, mentioning that the rest are under "Pontos em aberto";
- where the code contradicts the meeting or falls short of what a decision expects;
- the verification result.
