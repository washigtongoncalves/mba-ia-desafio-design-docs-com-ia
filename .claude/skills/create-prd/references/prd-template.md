# PRD template

Structure from the Full Cycle course, adapted to the sections the challenge requires. Keep the order and the titles, which stay in Portuguese because they are part of the document.

## IDs

Every verifiable item gets a unique two-digit ID, also used in the tracker:

| Prefix | Section |
| --- | --- |
| `PRD-PROB-` | Problemas |
| `PRD-OBJ-` | Objetivos |
| `PRD-OUT-` | Fora de escopo |
| `PRD-FR-` | Requisitos funcionais |
| `PRD-NFR-` | Requisitos não funcionais |
| `PRD-DEC-` | Decisões |
| `PRD-DEP-` | Dependências |
| `PRD-RISK-` | Riscos |
| `PRD-AC-` | Critérios de aceitação |
| `PRD-TEST-` | Testes e validação |

The remaining passages (summary, audience, included scope, architecture) sum up items that already have an ID and don't need their own.

## Structure

In functional requirements, "Fluxos alternativos e exceções" and "Erros previstos" are optional: include each one only when it has content.

```markdown
# PRD: [produto] [feature]

Versão: [versão]
Data: [AAAA-MM-DD]
Responsável: [nome]

---

## Resumo e contexto da feature

[Um ou dois parágrafos: o que é, para quem, por que agora e em qual sistema será implantada.]

---

## Problema e motivação

- **PRD-PROB-01:** [problema, com impacto e prioridade]

---

## Público-alvo e cenários de uso

**Público-alvo**
- [quem usa ou é afetado]

**Cenários de uso**
- [quem faz o quê e que resultado obtém]

---

## Objetivos e métricas de sucesso

| ID | Objetivo | Métrica | Meta |
| --- | --- | --- | --- |
| PRD-OBJ-01 | [objetivo] | [métrica] | [meta numérica] |

---

## Escopo

### Incluso
- [item]

### Fora de escopo
- **PRD-OUT-01:** [item]. [Descartado ou adiado, e por quê.]

---

## Requisitos funcionais

### PRD-FR-01: [nome do requisito]
[Uma frase com o que o sistema deve fazer.]

**Fluxo principal**
- [passo]

**Fluxos alternativos e exceções**
- [variação]

**Erros previstos**
- [condição em que o sistema recusa ou falha]

**Prioridade:** [alta|média|baixa]

---

## Requisitos não funcionais

**Performance**
- **PRD-NFR-01:** [requisito com número ou norma]

**Disponibilidade**
- [requisito, ou "Não definido na reunião"]

**[Segurança e autorização | Observabilidade | Confiabilidade e integridade de dados | Compatibilidade | Compliance]**
- [só as categorias que tiverem conteúdo]

---

## Arquitetura e abordagem

[De 3 a 5 linhas em linguagem de produto. Para o detalhe, link para o RFC e o FDD, se existirem.]

---

## Decisões e trade-offs principais

### PRD-DEC-01: [decisão]
- **Justificativa:** [por que foi tomada]
- **Trade-off:** [custo ou limitação aceita]
- **Registro:** [link para o ADR, se existir]

---

## Dependências

- **PRD-DEP-01 ([técnica|organizacional|externa]):** [quem precisa entregar o quê, e por quê]

---

## Riscos e mitigação

### PRD-RISK-01: [risco em uma frase]
- **Probabilidade:** [baixa|média|alta]
- **Impacto:** [baixo|médio|alto, com a consequência esperada]
- **Mitigação:**
  - [ação]
- **Plano de contingência:** [plano B]

---

## Critérios de aceitação

- [ ] **PRD-AC-01:** [frase verificável] (cobre PRD-FR-01)

---

## Estratégia de testes e validação

**Tipos de teste obrigatórios**
- **PRD-TEST-01:** [tipo e o que cobre]

**Estratégia de validação**
- [como a entrega será validada]
```

## Filling it in well

**Goals.** Link goal, metric and target. Only use targets that have an origin. A single goal with a real target is worth more than four with invented ones.

**Functional requirements.** One requirement per capability the user perceives. Don't merge different capabilities to shorten the list, and don't split one just to lengthen it. If no exceptions or errors were discussed or are evident in the code, leave that block out: a "Não definido na reunião" repeated in every requirement hides the gaps that matter. When a specific question is open, write the question itself, for example "Não foi definido o que acontece com os envios pendentes de um cadastro removido". Technical limits (time, size, protocol) are non-functional requirements.

**Priority, probability and impact.** People rarely state these in so many words. Deduce them from the weight given in the conversation and add "(inferido)".

**Risks.** Start from concerns raised in the meeting or limits visible in the code. The mitigation is usually a decision already made. If nobody discussed a plan B, write "Não definido na reunião".

**Acceptance criteria.** Each one must be answerable with yes or no. "Funciona bem" is useless. "Toda alteração de preço grava quem alterou, o valor anterior e o horário" works. In the tracker, a criterion has the same origin as the requirement it covers.

**Tests.** Record what was asked for in the meeting and what the repository already uses. Test types you are proposing yourself get "(inferido)".
