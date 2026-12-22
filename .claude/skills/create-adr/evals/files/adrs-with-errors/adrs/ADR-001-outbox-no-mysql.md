# ADR-001: Outbox no MySQL

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego propôs, Larissa fechou
- **ADRs relacionados:** [ADR-002](./ADR-002-reenvio-com-backoff-e-dlq.md) (trata os eventos que falham no envio)

## Contexto

Três clientes B2B precisam ser avisados quando o status de um pedido muda. Hoje a mudança de status já atualiza o pedido, o histórico e o estoque em uma única transação (`src/modules/orders/order.service.ts`).

Chamar o cliente dentro dessa transação faria um cliente lento travar a mudança de status de outros pedidos.

## Decisão

O evento é gravado em uma tabela de outbox no MySQL existente, na mesma transação que muda o status. Um processo worker separado (`src/worker.ts`) lê os eventos pendentes e faz os envios. Se a transação é confirmada, o evento existe; se é desfeita, o evento some junto.

## Alternativas Consideradas

### ADR-001-ALT-01: Envio síncrono na mudança de status
- **Prós:** não precisa de tabela nem de processo novo (inferido).
- **Contras:** um cliente lento trava a operação, e um cliente fora do ar não tem tratamento razoável.
- **Por que não:** a mudança de status não pode depender do sistema do cliente.

### ADR-001-ALT-02: Redis Streams
- **Prós:** é uma ferramenta própria para filas de eventos (inferido).
- **Contras:** exige subir e manter mais infraestrutura.
- **Por que não:** o time é pequeno, e o MySQL existente resolve.

### ADR-001-ALT-03: Apache Kafka
- **Prós:** suporta volumes muito maiores de eventos.
- **Contras:** exige um cluster dedicado e conhecimento que o time não tem.
- **Por que não:** o time avaliou e considerou o custo alto demais.

## Consequências

### Positivas
- Não há caso de status alterado sem evento registrado.
- Nenhuma infraestrutura nova.

### Negativas
- Se o registro do evento falhar, a mudança de status também é desfeita.
- O banco principal passa a guardar também os eventos (inferido).

**Trade-off:** aceitamos mais carga no banco principal em troca de consistência sem infraestrutura nova.

## Referências

- [09:04] Bruno: motivos contra o envio síncrono
- [09:06] Diego: funcionamento do outbox
- [09:07] Larissa: Redis Streams como alternativa
- [09:07] Diego: time pequeno, outbox no MySQL resolve
- [09:08] Larissa: decisão fechada
- [09:40] Bruno: se a outbox falhar, a mudança de status é desfeita
- `src/modules/orders/order.service.ts`: transação atual da mudança de status
