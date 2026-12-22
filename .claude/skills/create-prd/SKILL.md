---
name: create-prd
description: Creates or revises a feature PRD (Product Requirements Document) at docs/PRD.md, in the Full Cycle course format, from a meeting transcript, the codebase and ADRs, tracing every item to its origin in docs/TRACKER.md. Use it whenever the user asks for a PRD, a requirements document or product requirements ("gere o PRD", "documento de requisitos"), wants to turn a meeting into requirements, or asks to fix, complete or validate docs/PRD.md, even if they don't name the skill. Do not use it for an RFC, FDD, ADR or implementation plan.
---

# Create a feature PRD

Produce a PRD that explains why the feature exists, what it must do, where it will run and how to know it is done. These instructions are in English, but **write the PRD and the tracker rows in Brazilian Portuguese**, in simple and direct language, without em dashes ("—"). Text shown in Portuguese below (section titles, field labels, markers) is output: copy it as is.

The PRD answers **why** and **what**. The architecture proposal belongs in the RFC, the reasoning behind each decision in the ADRs, and the implementation detail in the FDD. If a passage only matters to whoever writes the code (table schema, function signature, full payload), it does not belong in the PRD: duplicated content makes the documents diverge at the first change.

## Core rule: nothing without an origin

Every item must come from something said in the transcript or from the code. A PRD with an invented target looks as trustworthy as a correct one, and the team only finds the mistake after building. So:

- When a fact the reader would look for is missing, write "Não definido na reunião". A visible gap is useful; a plausible number is a trap. This also applies to common market values, such as a 150 ms p95 or 99.9% availability.
- If something is your deduction rather than something said, mark it "(inferido)" and make clear which statement it follows from.
- Do not mention files that don't exist in the repository yet, even if the meeting proposed them. Describe the component by its role, for example "processo worker separado".

## Creating or correcting

If `docs/PRD.md` already has content, check what the user asked for:

- **Correct, review or validate:** change only what contradicts the sources, and keep the rest as it is. If something from the meeting is missing, list it in the final message and offer to add it, but don't add it. The user reviews a correction by comparing it with what they had, and an unrequested item hides among the fixes. This holds even if removing an invalid item leaves the document below a minimum count.
- **Complete, or generate again:** adding the missing items is part of the request.

## Workflow

### 1. Gather the sources

Read the whole transcript (`TRANSCRICAO.md` by default) and, if they exist, `docs/adrs/ADR-*.md`, `docs/RFC.md` and `docs/FDD.md`. Check the code the feature touches, to confirm what people claimed about it.

ADRs, RFC and FDD help with consistency and links, but they are not origins: the origin is still the transcript or the code. If one of them contradicts the transcript, tell the user instead of silently picking a side.

If there is no transcript or equivalent material, run the interview in `references/interview.md`.

### 2. Classify before writing

Go through the transcript in order and classify each point, noting `[hh:mm] Name`:

| Class | What to do |
| --- | --- |
| Decided | Becomes a requirement, decision or constraint |
| Rejected or postponed | Goes under "Fora de escopo", with the reason |
| Open | Does not become a requirement. Mention it as undecided if it matters to the product |
| Suggestion nobody answered | Treat as open |

Watch for these, which cause the most common mistakes:

- **The last word wins.** Someone proposes something and another person corrects it right after. Record the final version, and use the statement that settled it as the origin.
- **The closing recap is not complete.** Requirements stated midway and details agreed after the goodbyes also count.
- **Check the numbers.** If two values given in the meeting don't add up, point out the ambiguity to the user.
- **Claims about the code can be wrong.** If the code contradicts what was said, record what the code shows and tell the user.

### 3. Resolve the gaps

Ask the user only about what keeps the document from being correct, such as a contradiction between statements. Ask one question at a time, with 2 or 3 realistic options and your recommendation. Anything that isn't blocking stays as "Não definido na reunião" and goes into the final summary.

### 4. Write the PRD

Use exactly the structure in `references/prd-template.md`, which also defines the ID scheme. Save it to `docs/PRD.md`. If the file already has content, preserve existing IDs, because the tracker and other documents point to them.

### 5. Update the tracker

Every PRD ID needs a row in `docs/TRACKER.md`:

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| PRD-FR-01 | docs/PRD.md | Requisito Funcional | Cadastrar endpoint de notificação | TRANSCRICAO | [10:12] Ana |
| PRD-NFR-02 | docs/PRD.md | Restrição | Usar o logger já existente | CODIGO | src/shared/logger/index.ts |

Fonte is `TRANSCRICAO` or `CODIGO`. Localização is the statement the item came from; separate multiple ones with "; ". Change only the `PRD-` rows, since the others belong to other documents.

If you can't fill in the location, the item was probably invented: remove it from the PRD.

### 6. Verify

Run from the repository root:

```bash
python3 .claude/skills/create-prd/scripts/verify_prd.py
```

The script checks sections, minimum counts, risk fields, IDs against the tracker, and whether each cited statement and file exists. Fix the errors and run it again. Warnings about minimum counts mean "check whether you missed something in the transcript". If the meeting really had fewer items, or you were asked only to correct the PRD, leave the count as it is and tell the user: padding the list to reach a number is a form of invention.

It cannot tell whether a cited statement supports the item. Do that part yourself: reread each statement the tracker points to and confirm it says what the PRD claims. Also confirm that nothing classified as rejected or open appears as a requirement, and that "Incluso" and "Fora de escopo" don't contradict each other.

### 7. Hand over

Tell the user, in a few lines: what you corrected and the statement behind each correction (when revising), what was left as "Não definido na reunião", what was inferred, which ambiguities you found, and the verification result.
