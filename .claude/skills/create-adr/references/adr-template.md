# ADR template

MADR style, with the sections the challenge requires. Keep the order and the titles, which stay in Portuguese because they are part of the document. Aim for one to two pages: an ADR nobody finishes reading doesn't preserve the reason.

## Structure

```markdown
# ADR-NNN: [decisão em uma frase curta]

- **Status:** Aceito
- **Data:** [data da decisão]
- **Decisores:** [quem propôs e quem fechou]
- **ADRs relacionados:** [ADR-NNN](./ADR-NNN-titulo.md) ([relação em poucas palavras])

## Contexto

[Um a três parágrafos: o problema, as forças em jogo e o que já existe no código.]

## Decisão

[O que foi decidido, no presente e na voz ativa, e o motivo principal.]

## Alternativas Consideradas

### ADR-NNN-ALT-01: [alternativa descartada]
- **Prós:** [o que ela tinha de bom]
- **Contras:** [o que pesou contra]
- **Por que não:** [o motivo que decidiu]

## Consequências

### Positivas
- [ganho]

### Negativas
- [custo ou limitação aceita]

**Trade-off:** [Aceitamos X em troca de Y.]

## Pontos em aberto

- [dúvida que a reunião deixou sobre esta decisão]

## Referências

- [hh:mm] Nome: [o que a fala sustenta]
- `caminho/do/arquivo.ts`: [o que o arquivo mostra]
```

Leave out "ADRs relacionados" and "Pontos em aberto" when there is nothing to put there.

## Filling it in well

**Title.** Name the choice, not the topic: "Outbox no MySQL" says something, "Mensageria" doesn't.

**Status.** "Proposto" if the team hasn't settled it, "Aceito" if it has, "Rejeitado" if it turned the proposal down, "Substituído por" as described below. A decision closed in a meeting is "Aceito" even if nothing has been built.

**Contexto.** Describe the situation before the decision, without defending the choice yet. Mention the existing code when it shaped the decision, and check it before mentioning it.

**Alternativas Consideradas.** Only what was turned down, since the chosen option is already in "Decisão". Be fair to it: if an alternative has no advantage at all, nobody would have considered it. At most three. If the pros were not said in the meeting, mark them "(inferido)".

**Consequências.** Negative ones matter most, because they are what surprises whoever comes later. "Mais complexidade" is useless; "mais um processo para implantar e monitorar" works. Don't use the section to suggest future work.

**Pontos em aberto.** Doubts about this decision that someone needs to resolve. General doubts about the feature go in the message to the user.

**Referências.** Cite the statements that support the decision, the alternatives and the reasons, and the files that matter for understanding it (five at most).

## Replacing a decision

1. Write a new ADR with the next number. In the header, add `- **Substitui:** [ADR-NNN](./ADR-NNN-titulo.md)`. In "Contexto", say what changed since the old decision. The old option goes under "Alternativas Consideradas".
2. In the old ADR, change only the status: `- **Status:** Substituído por [ADR-MMM](./ADR-MMM-titulo.md)`. The rest stays as it is, because it explains what the team knew at the time.
3. Keep the old ADR's rows in the tracker.

If only part of the old decision changed, the new ADR restates the whole decision as it stands now, so nobody has to combine two documents to know what applies.
