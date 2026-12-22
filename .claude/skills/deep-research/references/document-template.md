# Structure of the Deep Research Document

Copy the section titles exactly, with the numbers. Use `###` for subsections, tables for comparisons and Mermaid for flows, when they help.

```markdown
# Deep Research: <tema>

**Título:** <tema técnico da pesquisa>
**Versão:** 1.0
**Data:** <data de hoje>
**Responsável:** <autor, IA ou time técnico>

## 1. Contexto e Motivação
## 2. Fundamentos e Conceitos-Chave
## 3. Panorama e Abordagens Existentes
## 4. Arquiteturas e Modelos de Aplicação
## 5. Estratégias, Algoritmos e Mecanismos
## 6. Tecnologias, Frameworks e Ferramentas
## 7. Boas Práticas e Diretrizes Técnicas
## 8. Métricas e Critérios de Avaliação
## 9. Casos de Uso e Aplicações Reais
## 10. Riscos, Desafios e Limitações
## 11. Considerações de Segurança, Confiabilidade e Governança
## 12. Tendências e Evolução Futura
## 13. Impactos e Relações com o Ecossistema
## 14. Decisões e Oportunidades Técnicas (ADRs Candidatos)
## 15. Próximos Passos e Aplicação Prática
## 16. Referências e Leituras Recomendadas
```

## What goes where

| Section | Content | Don't confuse with |
| --- | --- | --- |
| 1 | The problem or opportunity behind the research, relevance and impact | Concepts (2) |
| 2 | Principles, models and terms needed to follow the rest | |
| 3 | The main approaches to the problem, side by side | How each one works inside (5) |
| 4 | Components, layers, topologies and data flow | |
| 5 | Mechanisms and algorithms, with differences and trade-offs | |
| 6 | Products, libraries and protocols: maturity, version, fit | Approaches (3) |
| 7 | Recommendations, anti-patterns, lessons | Risks (10) |
| 8 | What to measure, how, and what a good result looks like | |
| 9 | Who uses it and what happened, with the source | Hypothetical examples (4 or 7) |
| 10 | Limits, known failure points and mitigations | |
| 11 | Security, privacy, compliance, reliability, versioning | |
| 12 | Where the topic is heading | |
| 13 | Effect on other systems, teams and processes. For a project: the modules it touches, with real file paths | |
| 14 | Candidate decisions, in the format below | |
| 15 | What to do with what was learned: experiments, order of decisions, documents to write | |
| 16 | Every source used, in the format below | |

A fact that serves two sections goes in the one where the reader would look for it first. Refer to it from the other.

## Section 14: candidate decisions

```markdown
### DR-DEC-01: <a pergunta que precisa de decisão>
- **Situação:** decidido na reunião ([09:17] Larissa) | em aberto na reunião ([09:39] Diego) | só da pesquisa
- **Alternativas:** cada opção com o que ganha e o que custa, incluindo as rejeitadas e por quê
- **Critérios de escolha:** o que faz uma opção vencer a outra
- **O que a pesquisa indica:** a evidência, com as referências. Diga quando ela contraria o que foi decidido
```

Choose one value for "Situação". The first two need the statement that shows it. Without a transcript or team material, every candidate is "só da pesquisa". Put a recommendation under "O que a pesquisa indica", marked "(análise)".

A candidate deserves an entry when there is a real alternative and changing it later would be expensive. A single value (a timeout, a limit) belongs inside the decision it depends on.

If the original material came with its own list of decisions, all of them stay, in this format. Where it gives no alternatives or criteria, write "Não informado na pesquisa.".

## Section 16: references

```markdown
- **R1:** [Título da página](https://endereco-completo). Quem publicou, data ou versão. O que ela sustenta aqui.
```

- Number in order, one per address, with no gaps. Every reference is cited somewhere in the text as `[R1]`, or marked "(leitura recomendada)" if it wasn't used for a claim.
- Write "sem data" when the page has none. For documentation of a product, give the version.
- A source the original research named without an address stays: `- **R4:** Título, autor. (sem endereço na pesquisa original)`.
- If project material was used, list it under a last subsection, `### Fontes do projeto`, with file paths and no R number.
