# ADR-002: Worker em processo separado, com polling de 2 segundos

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Diego propôs, Larissa fechou, com aceite de Marcos para o intervalo
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (a tabela que o worker lê), [ADR-003](./ADR-003-retry-com-backoff-e-dlq.md) (as retentativas afetam a ordem de entrega)

## Status

Aceito

## Contexto

Com os eventos na outbox, algo precisa lê-los e chamar os clientes. Para os clientes, qualquer aviso em menos de 10 segundos já é "tempo real".

Hoje a aplicação é um único processo, iniciado por `src/server.ts`. Não existe tarefa em segundo plano no projeto.

A equipe também discutiu a ordem: se um pedido passa por `PAID`, `PROCESSING` e `SHIPPED` em sequência rápida, o cliente recebe nessa ordem? Os clientes nunca pediram ordem global, só querem saber de cada pedido.

## Decisão

Um processo worker separado da API consulta a outbox a cada 2 segundos, pega as entregas pendentes mais antigas em lotes pequenos e faz as entregas. Ele usa o mesmo banco e a mesma stack, com sua própria instância do Prisma.

Roda um único worker, que processa os eventos pela ordem de criação. Isso dá ordem por pedido, sem prometer ordem global.

O motivo do processo separado é que um reinício da API não pode derrubar as entregas.

## Alternativas Consideradas

### ADR-002-ALT-01: Trigger do banco para avisar o worker
- **Prós:** reação mais rápida que a consulta periódica
- **Contras:** o MySQL não tem um aviso nativo para processos externos, como o `NOTIFY/LISTEN` do Postgres. Seria preciso improvisar com arquivo ou chamada a um endpoint
- **Por que não:** 2 segundos já atendem ao limite de 10, sem improviso

### ADR-002-ALT-02: Worker dentro do processo da API
- **Prós:** nada a mais para implantar (inferido)
- **Contras:** se a API reinicia, o worker cai junto
- **Por que não:** as entregas não podem depender do ciclo de vida da API

### ADR-002-ALT-03: Vários workers em paralelo
- **Prós:** mais capacidade de entrega (inferido)
- **Contras:** perde a garantia de ordem, a menos que se particione por pedido ou se use trava pessimista
- **Por que não:** ficou como problema do futuro. A limitação está registrada

## Consequências

### Positivas
- **ADR-002-CONS-01:** Com o worker em dia, a espera pela próxima consulta é de no máximo 2 segundos, dentro do limite de 10. Larissa falou em "latência mínima", e lemos como máxima porque ela completou com "no pior caso".
- **ADR-002-CONS-02:** API e worker reiniciam de forma independente.
- **ADR-002-CONS-03:** Ordem por pedido sem particionamento nem travas, enquanto nenhuma entrega falha. O [ADR-003](./ADR-003-retry-com-backoff-e-dlq.md) mostra o que muda com as retentativas.

### Negativas
- **ADR-002-CONS-04:** Mais um processo para implantar, iniciar e monitorar (inferido).
- **ADR-002-CONS-05:** Consultas ao banco a cada 2 segundos, mesmo sem eventos (inferido).
- **ADR-002-CONS-06:** O worker é ponto único de falha: parado, nenhuma entrega sai, embora nenhum evento se perca (inferido).
- **ADR-002-CONS-07:** A capacidade de entrega fica limitada a um processo.

**Trade-off:** (ADR-002-TRADE-01) aceitamos até 2 segundos de espera e a capacidade de um só worker, em troca de simplicidade e de ordem por pedido.

## Pontos em aberto

- **ADR-002-ABERTO-01: Cliente lento.** Cada chamada pode levar até 10 segundos. Se o worker fizer uma por vez, um único cliente que não responde já pode levar os demais ao limite de 10 segundos. Proposta a confirmar: algumas entregas em paralelo dentro do mesmo worker, com limite por webhook e nunca duas do mesmo pedido para o mesmo webhook, para manter a ordem.
- **ADR-002-ABERTO-02: Queda no meio de uma entrega.** A reunião previu o estado "processando", mas não disse como sair dele se o worker cair. Proposta a confirmar: um prazo maior que 10 segundos, depois do qual a tentativa conta como falha e a entrega volta à fila (FDD-PREM-06).
- **ADR-002-ABERTO-03: Encerramento.** O código atual de `src/server.ts` encerra o processo sem esperar o que está em andamento. Reaproveitado no worker, ele interromperia entregas no meio.

## Referências

- [09:02] Marcos: menos de 10 segundos já é "tempo real"
- [09:08] Diego: estados do evento e leitura em lotes pequenos
- [09:09] Diego: polling de 2 segundos e por que não usar trigger
- [09:10] Marcos: 2 segundos servem
- [09:10] Larissa: decisão fechada
- [09:11] Diego: processo separado, mesmo banco e mesma stack
- [09:12] Diego: ordem por pedido com um único worker
- [09:13] Diego: particionamento e trava pessimista ficam para o futuro
- [09:13] Larissa: limitação conhecida de ordem
- [09:14] Marcos: clientes nunca pediram ordem global
- [09:30] Bruno: instância própria do Prisma
- [09:42] Diego: prazo de 10 segundos por chamada
- `src/server.ts`: ponto de entrada e encerramento atuais
