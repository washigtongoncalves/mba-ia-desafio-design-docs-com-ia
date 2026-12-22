---
name: create-rfc
description: Creates or revises a feature RFC (Request for Comments) at docs/RFC.md, a 2 to 4 page technical proposal submitted to the team for review (summary, context, proposed approach, discarded alternatives, open questions, impact and risks, links to the ADRs), from a meeting transcript, the codebase and ADRs, tracing every item to its origin in docs/TRACKER.md. Use it whenever the user asks for an RFC, a technical proposal or a document for the team to review before building ("gere o RFC", "escreve a proposta técnica", "preciso submeter essa solução para o time revisar"), or asks to fix, shorten, complete or validate docs/RFC.md, even if they don't name the skill. Do not use it for a PRD, FDD or ADR, or to write a GitHub issue or pull request.
---

# Create a feature RFC

Produce the document that asks the team "is this the right way to solve it?". A reviewer should read it in ten minutes, understand the proposal, see what was turned down and why, and know exactly which questions are waiting for their answer.

These instructions are in English, but **write the RFC and the tracker rows in Brazilian Portuguese**, in simple and direct language, without em dashes ("—"). Text shown in Portuguese below (section titles, field labels, markers) is output: copy it as is.

## What belongs here

The RFC says **what we propose and why**. Three neighbours make it grow out of control:

| Neighbour | It holds | In the RFC |
| --- | --- | --- |
| ADR | The full reasoning of one decision | One line with the choice and the main reason, plus the link |
| FDD | How to build it: endpoints, payloads, tables, columns, error codes, step by step flows | Nothing. The components and how they talk to each other are enough |
| PRD | Requirements, users, business goals | Only the problem that justifies the proposal |

**The limit is 4 pages, which in this format is about 1,300 words** (tables and short items take more room than running text). Past that, reviewers skim, and a proposal nobody reads in full gets approved without being reviewed. Plan for it before writing: pick what goes in, instead of writing everything and trimming. When it doesn't fit, first cut what the ADRs already say, then the lesser risks and questions, which can go in the message to the user.

A good test for each sentence: would a reviewer approve or reject the proposal differently because of it? If not, it belongs in another document.

## Core rule: show who is speaking

An RFC mixes what the team already agreed with what you noticed while writing. If the two look the same, your guess gets approved as if it were a decision. So:

- What comes from the meeting or from the code needs no mark. The tracker points to the statement or the file.
- Your deduction (a risk, a consequence) is marked "(inferido)". Something you checked in the code is a fact: cite the file.
- Your recommendation is marked "(proposta)". It never replaces what the team decided. If you think a decision is wrong, present it as decided and raise the problem as an open question.
- Alternatives are only those the team really discussed. An alternative made up to fill the section rewrites history.
- Findings from `docs/research/`, if any, can support a risk or a recommendation, with a link to the research. They are not decisions of the team.
- Don't invent numbers, dates or targets.
- Don't write paths of files that don't exist yet, even if the meeting named them, because the reader can't tell them from real ones. Describe the component by its role: "um processo worker separado da API".

## Creating or correcting

If `docs/RFC.md` already has content, check what the user asked for:

- **Correct, review or validate:** change only what contradicts the sources, everywhere it appears (the same mistake is often in the summary, the proposal and the tracker), and keep the rest. Other problems you come across go in the message to the user, not in the document.
- **Shorten:** move nothing silently. If a cut passage exists only here, tell the user where it should go before it disappears.
- **Complete, or generate again:** adding what is missing is part of the request. Keep the existing IDs.

When correcting or shortening an RFC written in another format, keep that format. The script will then complain about fields and titles: use what it says about links, files, statements and length, and ignore the rest.

## Workflow

### 1. Gather the sources

Read the whole transcript (`TRANSCRICAO.md` by default), `docs/adrs/ADR-*.md`, and, if they exist, `docs/research/*/deep-research.md` (start at section 14), `docs/PRD.md` and `docs/FDD.md`. The origin of an item is always the transcript or the code; the other documents help with consistency and links. If one of them contradicts the transcript, tell the user instead of silently picking a side.

If there is no transcript or equivalent material, ask the user, one question at a time: what the problem is and who has it, what the proposal is, which options were turned down and why, what is still undecided, and who reviews it.

While reading the transcript:

- **The last word wins.** Someone proposes, another person corrects. Use the statement that settled it.
- **The closing recap is not complete.** What was agreed midway or after the goodbyes also counts.
- **Tell apart decided, rejected, postponed and never answered.** Each has its own place: proposal, alternatives, out of scope, open questions. "Vamos observar" or "problema do futuro" is an open question, not a decision. So is a demand that nobody turned into something measurable, such as "tem que ser rápido". List these as you read, before you start finding your own, because they are easily forgotten later.

### 2. Check the proposal against the code

Read the code the proposal touches, far enough to say what changes in it and to confirm what people claimed. If the proposal leans on something that exists (a role, a transaction, a logger), check whether it delivers what is expected of it. If the code contradicts the meeting, record what the code shows and tell the user.

### 3. Look for what would make a reviewer say no

Before writing, attack the proposal: do the numbers agree with each other and with the stated target? Does a guarantee still hold when something fails and is retried? What happens with several customers, several recipients, several instances? What can someone outside do with it? What gets hard to change after the first customer integrates?

What you find becomes an open question or a risk, not both. You will find more than fits. Choose the ones that could change the architecture, a contract with someone outside, security or the deadline, and leave the rest for the FDD or the message to the user.

### 4. Write the RFC

Use exactly the structure in `references/rfc-template.md`, which also defines the ID scheme, and save it to `docs/RFC.md`. Write "Resumo executivo" last, when you know what the document says.

**Links to ADRs** go only to files that exist. If the decisions have no ADR yet, say so in "Decisões relacionadas", list the ones that deserve one, without inventing a number or a file name, and tell the user.

### 5. Update the tracker

Every RFC ID needs a row in `docs/TRACKER.md`:

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| RFC-PROP-01 | docs/RFC.md | Decisão | Cache em memória, sem serviço externo | TRANSCRICAO | [10:12] Ana |
| RFC-ALT-02 | docs/RFC.md | Alternativa descartada | Memcached | TRANSCRICAO | [10:13] Rui |
| RFC-QA-03 | docs/RFC.md | Questão em aberto | Quem invalida o cache | CODIGO | src/modules/products/product.service.ts |

Fonte is `TRANSCRICAO` or `CODIGO`. Localização is the statement that settled or raised the item, or the file path; separate multiple ones with "; ". For a question or risk you raised, point to the statement or file it builds on. If nothing leads to it, it doesn't belong in the document. Change only the `RFC-` rows, since the others belong to other documents.

### 6. Verify

Run from the repository root:

```bash
python3 .claude/skills/create-rfc/scripts/verify_rfc.py
```

The script checks sections, metadata, fields of each item, length, leftovers of implementation detail, IDs against the tracker, and whether each cited statement, file and link exists. Fix the errors and run it again. Warnings are things to look at: fix them or tell the user why they stay.

It cannot tell whether the document is right. Do that part yourself:

- Reread each cited statement and confirm it says what the RFC claims, and that the reason given for each discarded alternative is the team's.
- Confirm that nothing rejected, postponed or open appears as part of the proposal.
- Read only "Resumo executivo" and "Questões em aberto". If a reviewer couldn't answer from those two, rewrite them.

### 7. Hand over

Keep the message short. Tell the user:

- what you corrected and the statement behind each correction, when revising;
- the open questions that could change the proposal, up to five, most serious first, and who should answer them;
- where the code contradicts the meeting or falls short of what the proposal expects;
- what you assumed (author, date) and what is missing, such as decisions without an ADR;
- the verification result.
