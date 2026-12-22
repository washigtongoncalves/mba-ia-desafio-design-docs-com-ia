# RFC template

The course has no RFC template of its own. This one has the sections the challenge requires, with the parts that make public RFC templates work: alternatives with their trade-offs, and unresolved questions as the centre of the review.

Use these section titles, in this order. Items with an ID get a row in the tracker. IDs have two digits and are never reused.

| Prefix | Item |
| --- | --- |
| `RFC-PROP-NN` | Choice that forms the proposal |
| `RFC-ALT-NN` | Discarded alternative |
| `RFC-QA-NN` | Open question |
| `RFC-IMP-NN` | Impact |
| `RFC-RISCO-NN` | Risk |

Size of each section, so that the whole stays within 4 pages (about 1,300 words):

| Section | Size |
| --- | --- |
| Resumo executivo | 80 to 120 words, with what is asked of reviewers |
| Contexto e problema | up to 150 words |
| Proposta técnica | 1 page, with a small diagram and 4 to 7 choices |
| Alternativas consideradas | 2 to 4 alternatives |
| Questões em aberto | 3 to 5 questions, 60 to 80 words each |
| Impacto e riscos | 2 to 4 impacts and 2 to 4 risks |

---

```markdown
# RFC: <nome da feature>

## Metadados

| Campo | Valor |
| --- | --- |
| **Autor** | <nome> |
| **Status** | Em revisão |
| **Data** | <dd/mm/aaaa> |
| **Revisores** | <Nome (papel)>, <Nome (papel)> |

## Resumo executivo (TL;DR)

<O problema em uma frase. A proposta em duas ou três. O que ela custa ou deixa de fora, em uma.>

**O que pedimos na revisão:** <as perguntas que mais importam, com o ID e o nome de quem responde.>

## Contexto e problema

<Quem tem o problema, como é hoje, o que acontece se nada for feito, e os limites que a solução precisa respeitar.>

## Proposta técnica

<Visão geral em um parágrafo: os componentes e o caminho que a informação faz.>

<Um diagrama mermaid com os componentes.>

| ID | O que propomos | Por quê |
| --- | --- | --- |
| RFC-PROP-01 | ... | ... |

**Limites conhecidos:** <o que a proposta aceita não resolver, dito na reunião.>

**Fora desta proposta:** <o que foi recusado ou adiado como escopo.>

## Alternativas consideradas

| ID | Alternativa | O que ganharíamos | Por que descartamos |
| --- | --- | --- | --- |
| RFC-ALT-01 | ... | ... | ... ([hh:mm] Nome) |

## Questões em aberto

### RFC-QA-01: <pergunta que termina com "?">
<Por que importa, em uma ou duas frases.>
- **Recomendação:** ... (proposta)
- **Quem responde:** <nome>. **Origem:** <"adiada na reunião", "não respondida na reunião" ou "surgiu na análise"> ([hh:mm] Nome) ou arquivo

## Impacto e riscos

| ID | O que muda | Para quem |
| --- | --- | --- |
| RFC-IMP-01 | ... | ... |

| ID | Risco | Probabilidade | Impacto | Mitigação |
| --- | --- | --- | --- | --- |
| RFC-RISCO-01 | ... | Alta, Média ou Baixa | Alto, Médio ou Baixo | ... |

## Decisões relacionadas

- [ADR-001: <título>](./adrs/ADR-001-....md): registra a RFC-PROP-01
```

---

## Notes on each section

**Metadados**
- **Autor:** whoever is submitting the proposal. Use the name the user gives, or `git config user.name`. If neither exists, write "A definir" and tell the user.
- **Status:** "Em revisão". Only the team can turn it into "Aprovado" or "Rejeitado", so change it when the user says that happened.
- **Data:** the day you write it. The meeting date is a different thing; if it matters, give it in the context as the transcript states it.
- **Revisores:** the participants of the meeting with their roles, except someone who is the author.

**Resumo executivo.** Someone who reads only this has to be able to say what will be built. Name the approach, not its virtues.

**Proposta técnica.** Each row is a choice that shapes the solution, not a parameter. Values such as an interval or a limit go inside the choice they belong to ("retry com backoff, 5 tentativas em cerca de 15 horas, e depois DLQ"). If two values given in the meeting don't agree, write what was decided and raise the doubt as a question.

**Alternativas consideradas.** Prefer the ones that would have led to a different architecture. Turned down parameters (three attempts instead of five) already live in the ADRs. In "Por que descartamos", give the cost that weighed against it, in the team's words. Write "O que ganharíamos" honestly: an alternative with no advantage was never an alternative, and the reviewer learns nothing from it. If the team didn't state the advantage, mark it "(inferido)".

**Questões em aberto.** This is the reason the document exists. Order by how much the answer could change the proposal. Include what the meeting postponed or left unanswered (the challenge asks for at least 2) and the most serious things you found in steps 2 and 3. A requirement that was clearly turned down is not open. When more than 5 deserve attention, keep the ones that change architecture, contract, security or deadline, and name the others in one closing line, pointing to the "Pontos em aberto" of the ADRs.

- **One question per item.** Two related doubts under one title get one answer, and nobody notices the other was left out.
- **Be honest about the origin.** "Adiada" and "não respondida" are only for a question the cited statement itself leaves open. If you noticed the problem and the statement is just nearby, it is "surgiu na análise". If the meeting left fewer than 2 questions open, tell the user instead of relabelling yours.

**Impacto e riscos.** Impact is what will certainly change: in the current code, in operation, for customers, in the schedule. Risk is what may go wrong. A risk that repeats an open question adds nothing: refer to the ID instead.
