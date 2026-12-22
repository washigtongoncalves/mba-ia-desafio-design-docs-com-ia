# FDD template

Structure from the Full Cycle course, plus the section "Integração com o sistema existente" that the challenge requires. Keep the order and the titles, which stay in Portuguese because they are part of the document.

## IDs

Every verifiable item gets a unique two-digit ID, also used in the tracker:

| Prefix | Item |
| --- | --- |
| `FDD-OBJ-` | Objetivo técnico |
| `FDD-EXC-` | Item excluído |
| `FDD-FLUXO-` | Fluxo |
| `FDD-DADO-` | Tabela ou mudança no modelo de dados |
| `FDD-CONTRATO-` | Contrato público |
| `FDD-ERRO-` | Linha da matriz de erros |
| `FDD-RES-` | Estratégia de resiliência ou invariante |
| `FDD-OBS-` | Métrica, log, span ou alerta |
| `FDD-DEP-` | Dependência ou garantia de compatibilidade |
| `FDD-CFG-` | Parâmetro de configuração |
| `FDD-ACEITE-` | Critério de aceite |
| `FDD-RISCO-` | Risco |
| `FDD-INT-` | Ponto de integração com o código |
| `FDD-ABERTO-` | Ponto em aberto |

Context and included scope sum up items that already have an ID and don't need their own.

## Structure

````markdown
# FDD: [nome da feature]

Versão: [versão]
Data: [data, ou o que a fonte informar]
Responsável: [responsável técnico, ou "Não definido na reunião"]

Itens marcados com "(proposta)" são escolhas deste documento, ainda não confirmadas pelo time. "(inferido)" indica dedução a partir das fontes.

---

## 1. Contexto e motivação técnica

[O problema técnico, como a feature se encaixa no sistema atual, quem participa e onde ela termina. Links para PRD, RFC e ADRs, se existirem.]

---

## 2. Objetivos técnicos

- **FDD-OBJ-01:** [objetivo, com medida ou garantia verificável]

---

## 3. Escopo e exclusões

**Incluído**
- [item]

**Excluído**
- **FDD-EXC-01:** [item]. [Descartado ou adiado, e por quê.]

---

## 4. Fluxos detalhados e diagramas

[Diagrama Mermaid do fluxo principal, quando ajudar.]

### FDD-FLUXO-01: [nome do fluxo]

1. [passo: quem faz, o que lê ou grava, o que decide]

**Variações e falhas**
- [condição]: [o que acontece]

### Modelo de dados

#### FDD-DADO-01: [tabela]

| Campo | Tipo | Observação |
| --- | --- | --- |
| [campo] | [tipo] | [chave, índice, uso] |

---

## 5. Contratos públicos

### FDD-CONTRATO-01: [nome]

- **Tipo:** [endpoint|webhook|evento|função]
- **Rota ou assinatura:** `[MÉTODO /caminho]`
- **Autorização:** [quem pode chamar]
- **Semântica:** [o que faz, se pode ser repetido, regras dos campos e headers]

**Requisição**

```json
{}
```

**Resposta**

```json
{}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 201 | [condição] | |

---

## 6. Erros, exceções e fallback

### Matriz de erros previstos

| ID | Código | HTTP | Condição | Tratamento |
| --- | --- | --- | --- | --- |
| FDD-ERRO-01 | `[CODIGO]` | [status ou "não se aplica"] | [quando ocorre] | [o que o sistema faz] |

### Estratégias de resiliência

- **FDD-RES-01 (timeout):** [valor e efeito]
- **FDD-RES-02 (retry e backoff):** [limite, intervalos e o que conta como falha]
- **FDD-RES-03 (fallback):** [o que acontece quando tudo falha]

### Invariantes

- **FDD-RES-04:** [o que nunca pode acontecer]

---

## 7. Observabilidade

**Métricas**
- **FDD-OBS-01:** `[nome]` ([tipo], [rótulos]): [o que responde]

**Logs**
- **FDD-OBS-02:** `[evento]`, nível [nível], campos [campos]. [O que nunca pode ser registrado.]

**Tracing**
- **FDD-OBS-03:** [span, início, fim e atributos]

**Alertas**
- **FDD-OBS-04:** [condição que pede ação humana]

---

## 8. Dependências e compatibilidade

| ID | Componente | Versão | Observação |
| --- | --- | --- | --- |
| FDD-DEP-01 | [componente] | [versão usada no projeto] | [já existe ou é novo] |

**Compatibilidade**
- **FDD-DEP-02:** [efeito sobre quem já usa o sistema]

**Configuração**

| ID | Parâmetro | Valor padrão | Uso |
| --- | --- | --- | --- |
| FDD-CFG-01 | `[NOME]` | [valor] | [para que serve] |

---

## 9. Critérios de aceite técnicos

- [ ] **FDD-ACEITE-01:** [frase verificável] (cobre FDD-FLUXO-01)

---

## 10. Riscos e mitigação

### FDD-RISCO-01: [risco em uma frase]
- **Probabilidade:** [baixa|média|alta]
- **Impacto:** [baixo|médio|alto, com a consequência]
- **Mitigação:** [ação]
- **Plano de contingência:** [plano B, ou "Não definido na reunião"]

---

## 11. Integração com o sistema existente

### FDD-INT-01: `[caminho/do/arquivo.ts]`
- **Hoje:** [o que o arquivo faz e o trecho que importa]
- **Mudança:** [o que muda, ou como é reaproveitado sem mudar]
- **Cuidado:** [limite ou efeito colateral, se houver]

---

## 12. Pontos em aberto

- **FDD-ABERTO-01:** [pergunta]. [Por que importa.] **Até a resposta:** [o que este documento manda construir, e onde]. **Recomendação:** [sua sugestão, se for diferente]
````

Leave out "Alertas", "Configuração", "Modelo de dados" and "Pontos em aberto" when there is nothing to put there.

## Filling it in well

**Fluxos.** One flow per thing that starts on its own (a request, a timer, a manual action). Write steps someone can code from: "grava a linha com status pendente, na mesma transação" instead of "registra o evento". Say which state each record is in after each step, including when something fails.

**Modelo de dados.** The new or changed tables, with the fields the flows need, following the naming and types the project already uses. A table in this format is enough; the real schema is written in code.

**Contratos públicos.** Everything someone outside the module depends on, including requests the system sends out: whoever receives them depends on their body and headers just as much. Endpoints need request, response and status. For a request or response without a body, write that ("Sem corpo.") and show the full route with parameters. Examples must be valid JSON with believable values and follow the project's field naming. Use reserved domains (`cliente.example`) and obviously fake secrets (`exemplo-de-secret`), because the document may be public and a real customer's name or a realistic key does not belong in it. If the meeting used other names or a different route prefix from the code, follow what was decided for the external contract and the code's convention for the API, and say so.

**Matriz de erros.** Include both what the API answers and what fails in the background, where there is no HTTP status. Use the project's code format and the prefix the team chose for the module's own errors. Generic errors that already exist (validation, authentication) keep their current code. Check in the code which code really comes out: a validation layer may turn a specific error into a generic one.

**Resiliência.** State what counts as a failure, not just what happens after one.

**Observabilidade.** Start from the questions someone on call would ask: is anything stuck, is it getting slower, who is affected? Use the logger that exists. If the project has no metrics or tracing tool, say so and describe what to measure without choosing a product, unless the team chose one. Say which sensitive values must never be logged.

**Critérios de aceite.** Each one is a test someone could write, with a yes or no answer. Use only numbers that have an origin.

**Riscos.** Start from concerns raised in the meeting and limits visible in the code. Probability and impact are rarely stated: deduce them and add "(inferido)".

**Integração.** One entry per existing file the feature changes or relies on. "Hoje" must be true, so read the file before writing. A developer should know where to open the editor after reading this section.
