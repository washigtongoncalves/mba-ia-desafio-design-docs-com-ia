---
name: create-fdd
description: Creates or revises a feature FDD (Feature Design Document) at docs/FDD.md, in the Full Cycle course format, detailing how to build a feature (flows, public contracts, error matrix, resilience, observability, integration with the existing code) from a meeting transcript, the codebase and ADRs, tracing every item to its origin in docs/TRACKER.md. Use it whenever the user asks for an FDD, a feature design doc, an implementation spec or a technical design ("gere o FDD", "detalha como implementar", "documenta os endpoints e erros dessa feature"), or asks to fix, complete or validate docs/FDD.md, even if they don't name the skill. Do not use it for a PRD, RFC or ADR, or to write the code itself.
---

# Create a feature FDD

Produce the document a developer opens to start coding: what happens step by step, which contracts are exposed, what goes wrong and what the system does about it, and where the new code plugs into the existing one.

These instructions are in English, but **write the FDD and the tracker rows in Brazilian Portuguese**, in simple and direct language, without em dashes ("—"). Text shown in Portuguese below (section titles, field labels, markers) is output: copy it as is.

The FDD answers **how to build it**. The business case belongs in the PRD, the overall proposal in the RFC, and the reasoning behind each decision in the ADRs. Link to them instead of retelling them, because two copies of the same reason diverge at the first change.

## Core rule: show where each thing comes from

A meeting never settles everything an implementation needs. Status codes, metric names and column types will be missing, and a document without them can't be built from. But if your choice looks like a team decision, nobody reviews it. So every item is one of these:

| Origin | How to write it |
| --- | --- |
| Said in the meeting | Plain text. The tracker points to the statement that settled it |
| Found in the code | Plain text. Cite the file |
| Your deduction about facts (a risk, a consequence) | Mark "(inferido)" |
| Your design choice, filling a gap | Mark "(proposta)" |
| A gap you shouldn't fill | A question under "Pontos em aberto", with your recommendation |

**Propose or ask?** Propose when the choice is local, cheap to change and follows a pattern the project already has: a metric name, a status code, an index. Ask when it would change something the team decided, commit to someone outside (a customer has to adapt), weaken security, or set a target or limit nobody mentioned. An invented number is the worst case: "p95 de 200 ms" looks measured, and someone will build an alert on it.

**An open point must not stop the work.** The developer still has to write something, so the flow and the contract describe what to build until someone answers, marked "(proposta)" and pointing to the open point. Use your own recommendation there, unless it goes against something the team decided. In that case, describe the decision as it was made. If a statement can be read in two ways, the same applies: write the reading you chose and mark it, instead of presenting it as what was said.

When a whole block is yours, one mark in its title or first line is enough.

**Files that don't exist yet.** Don't write their paths, even if the meeting named them, because the reader can't tell them from real ones. Say where the new code goes relative to something that exists: "um módulo novo `webhooks`, com a mesma divisão de `src/modules/orders`", "um ponto de entrada próprio, ao lado de `src/server.ts`".

## Creating or correcting

If `docs/FDD.md` already has content, check what the user asked for:

- **Correct, review or validate:** change only what contradicts the sources, everywhere it appears, and keep the rest as it is. A wrong value usually shows up in a flow, a contract, an acceptance criterion and the tracker. Missing items and other problems you come across go in the message to the user, not in the document, because an unrequested item hides among the fixes.
- **Complete, or generate again:** adding the missing items is part of the request. Keep the existing IDs, since other documents point to them.

## Workflow

### 1. Gather the sources

Read the whole transcript (`TRANSCRICAO.md` by default) and, if they exist, `docs/adrs/ADR-*.md`, `docs/RFC.md` and `docs/PRD.md`. Those documents help with consistency and links, but the origin is still the transcript or the code. If one of them contradicts the transcript, tell the user instead of silently picking a side.

If there is no transcript or equivalent material, run the interview in `references/interview.md`.

While reading the transcript:

- **The last word wins.** Someone proposes, another person corrects. Use the statement that settled it.
- **The closing recap is not complete.** Details agreed midway or after the goodbyes also count.
- **Rejected, postponed and open items don't get built.** Rejected and postponed ones go under "Excluído", open ones under "Pontos em aberto".

### 2. Map the code the feature touches

This is what separates an FDD from a wish list. Follow one existing request from the route to the database and back, and write down the conventions the new code has to match: route prefix, field naming in JSON, response and pagination format, error classes and codes, validation, authentication and roles, logging, configuration, how modules are wired together, how tests are organized.

Then find the exact points the feature changes, and check what people claimed about them. If the code contradicts the meeting, record what the code shows and tell the user. Also check whether a mechanism being reused delivers what the feature expects: a rule that depends on a role, for example, is only as strong as the way someone gets that role.

### 3. Walk the flows looking for holes

Before writing, go through each flow step by step and ask:

- What if the process stops right here? What if this step runs twice?
- What if the other side is slow, or answers with an error?
- What if the record changed or was deleted in the meantime?
- What if there are several at once: several recipients for one event, several requests for the same record? Which of them share an ID, a state or a retry?
- Do the numbers agree with each other? Add up the waits and compare them with the stated target, and count the retries against the intervals.

Each hole becomes a step in the flow, a proposal or an open point. This is where the FDD earns its keep, since these are the questions a developer would otherwise answer alone, in the middle of coding.

### 4. Write the FDD

Use exactly the structure in `references/fdd-template.md`, which also defines the ID scheme, and save it to `docs/FDD.md`. Keep each fact in one place: the flow says what happens, the contract says what is exposed, the error matrix says what fails. Refer to the others by ID.

### 5. Update the tracker

Every FDD ID needs a row in `docs/TRACKER.md`:

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| FDD-CONTRATO-01 | docs/FDD.md | Contrato | Criar assinatura de aviso | TRANSCRICAO | [10:12] Ana |
| FDD-INT-02 | docs/FDD.md | Integração | Logger já existente | CODIGO | src/shared/logger/index.ts |
| FDD-OBS-03 | docs/FDD.md | Proposta | Métrica de envios com falha | TRANSCRICAO | [10:20] Rui |

Fonte is `TRANSCRICAO` or `CODIGO`. Localização is the statement that settled the item, or the file path; separate multiple ones with "; ". For a proposal, use Tipo "Proposta" and point to the statement or file it builds on. If nothing in the meeting or in the code leads to it, it doesn't belong in the document. Change only the `FDD-` rows, since the others belong to other documents.

### 6. Verify

Run from the repository root:

```bash
python3 .claude/skills/create-fdd/scripts/verify_fdd.py
```

The script checks sections, contract fields, JSON examples, the error matrix, IDs against the tracker, and whether each cited statement, file and link exists. If the feature's error codes use another prefix, pass it: `--error-prefix EXPORT_`. Fix the errors and run it again. Warnings about minimum counts mean "check whether you missed something". If the feature really has fewer, leave it and tell the user.

It cannot tell whether the document is right. Do that part yourself:

- Reread each cited statement and confirm it says what the FDD claims.
- Follow one value (a timeout, a role, a field name) through flow, contract, matrix and acceptance criteria. It must be the same everywhere.
- Confirm that nothing rejected or open is specified as something to build, and that every choice of yours is marked.

### 7. Hand over

Keep the message short, since the detail is in the document. Tell the user:

- what you corrected and the statement behind each correction, when revising;
- the proposals that most need a look, not all of them;
- the open points that could change the design, up to five, most serious first;
- where the code contradicts the meeting or falls short of what the feature expects;
- the verification result.
