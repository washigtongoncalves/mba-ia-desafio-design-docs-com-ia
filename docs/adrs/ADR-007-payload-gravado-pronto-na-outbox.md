# ADR-007: Payload gravado pronto na outbox

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Bruno levantou a dúvida, Larissa propôs, Diego e Bruno concordaram
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (a tabela que guarda o payload), [ADR-003](./ADR-003-retry-com-backoff-e-dlq.md) (por que a entrega pode atrasar horas)

## Status

Aceito

## Contexto

Entre a mudança de status e a entrega passam de poucos segundos a mais de 14 horas, no caso das retentativas do ADR-003. Nesse tempo o pedido pode mudar de novo. Hoje o código só altera o status de um pedido que já existe (`src/modules/orders/order.service.ts`), então é o status que ficaria diferente.

A outbox podia guardar o conteúdo já montado ou só o identificador do pedido, deixando a montagem para a hora da entrega. A escolha define o que o cliente vê quando a entrega atrasa.

## Decisão

O payload é montado e gravado na outbox no momento da mudança de status. O worker envia o que está gravado, sem consultar o pedido de novo.

Assim o evento reflete o pedido como ele estava quando o status mudou. O payload é enxuto: identifica o pedido, o cliente e a mudança, com dados básicos como o valor total, sem os itens. Quem quiser detalhes consulta `GET /orders/:id`.

## Alternativas Consideradas

### ADR-007-ALT-01: Guardar só o identificador e montar o payload na entrega
- **Prós:** linhas menores na outbox e dados sempre atuais (inferido)
- **Contras:** se o pedido mudar antes da entrega, o evento sai com dados de outro momento. É o "caso esquisito" que Larissa quis evitar
- **Por que não:** o evento precisa refletir o momento da mudança, não o da entrega

## Consequências

### Positivas
- **ADR-007-CONS-01:** Todas as tentativas de uma entrega levam o mesmo conteúdo.
- **ADR-007-CONS-02:** O worker não consulta as tabelas de pedido (inferido).

### Negativas
- **ADR-007-CONS-03:** A outbox ocupa mais espaço e guarda uma cópia de dados do pedido (inferido).
- **ADR-007-CONS-04:** Entregas pendentes mantêm o formato antigo quando o payload muda de versão (inferido).
- **ADR-007-CONS-05:** O cliente pode receber dados já superados e ver outro estado ao consultar `GET /orders/:id` (inferido).

**Trade-off:** (ADR-007-TRADE-01) aceitamos duplicar dados do pedido e entregar um retrato que pode estar superado, em troca de um evento fiel ao momento da mudança.

## Pontos em aberto

- **ADR-007-ABERTO-01: Payload acima de 64 KB.** A reunião decidiu dar erro. Se ele ocorrer ao gravar, dentro da transação, impede a mudança de status. Proposta a confirmar: deixar o status mudar e mandar a entrega direto para a DLQ.
- **ADR-007-ABERTO-02: Pedido apagado com entrega pendente.** O código permite apagar pedidos `CANCELLED`. O payload pronto permitiria entregar mesmo assim, mas só se a linha da outbox não for apagada junto, como acontece hoje com itens e histórico (`prisma/schema.prisma`). Proposta a confirmar: a outbox não depender da existência do pedido.

## Referências

- [09:23] Sofia: errar em vez de cortar o payload grande demais
- [09:24] Larissa: limite de 64 KB
- [09:43] Diego: campos do payload, sem itens
- [09:51] Bruno: a dúvida entre payload pronto e só o identificador
- [09:52] Larissa: gravar pronto, no momento da mudança
- [09:52] Diego: concordância
- [09:52] Bruno: decisão fechada
- `src/modules/orders/order.service.ts`: mudança de status e exclusão de pedidos
- `prisma/schema.prisma`: itens e histórico apagados junto com o pedido
