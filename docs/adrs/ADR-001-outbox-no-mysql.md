# ADR-001: Outbox no MySQL para registrar os eventos

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Diego propôs, Larissa fechou, com apoio de Bruno
- **ADRs relacionados:** [ADR-002](./ADR-002-worker-separado-com-polling.md) (como a outbox é lida), [ADR-004](./ADR-004-entrega-at-least-once-com-x-event-id.md) (o identificador criado ao gravar), [ADR-006](./ADR-006-reuso-dos-padroes-do-projeto.md) (como o service de pedidos grava o evento), [ADR-007](./ADR-007-payload-gravado-pronto-na-outbox.md) (o que cada linha guarda)

## Status

Aceito

## Contexto

Três clientes B2B pediram para ser avisados quando o status dos pedidos deles muda. Hoje eles consultam `GET /orders` de tempos em tempos, o que deixa a integração lenta e cara.

A mudança de status acontece no método `changeStatus`, em `src/modules/orders/order.service.ts`. Em uma única transação, ele atualiza o pedido, grava o histórico e, em algumas mudanças, ajusta o estoque. Bruno já considera essa transação pesada.

A questão era como avisar o cliente sem prender a operação de pedidos e sem perder aviso. Não pode haver mudança de status sem que o evento saia.

## Decisão

Gravamos o evento em uma tabela de outbox no MySQL que já existe, dentro da mesma transação que muda o status do pedido. Um processo separado lê essa tabela e faz as chamadas HTTP.

Se a transação confirma, o evento está registrado. Se ela é desfeita, o evento some junto. Se a gravação na outbox falhar, a mudança de status também é desfeita.

O filtro de status é aplicado na gravação: se nenhum webhook do cliente quer aquele status, nada é gravado. Isso economiza linhas na tabela.

## Alternativas Consideradas

### ADR-001-ALT-01: Chamar o cliente de forma síncrona, no service de pedidos
- **Prós:** nenhuma tabela nem processo novo, e aviso imediato (inferido)
- **Contras:** um cliente lento travaria mudanças de status de outros pedidos. Com o cliente fora do ar, restaria desfazer a mudança de status, o que não é aceitável
- **Por que não:** a operação de pedidos passaria a depender da disponibilidade de cada cliente

### ADR-001-ALT-02: Redis Streams ou outra fila externa
- **Prós:** ferramenta própria para filas, sem consulta repetida ao banco (inferido)
- **Contras:** mais infraestrutura para subir e manter, com um time pequeno
- **Por que não:** Diego considerou exagero para o problema, já que o MySQL existente resolve

### ADR-001-ALT-03: Filtrar o status na hora da entrega
- **Prós:** a transação de pedidos não precisaria consultar os webhooks (inferido)
- **Contras:** a tabela guardaria eventos que ninguém quer receber
- **Por que não:** filtrar na gravação economiza linhas, e Diego concordou

## Consequências

### Positivas
- **ADR-001-CONS-01:** Mudança de status e registro do evento são atômicos.
- **ADR-001-CONS-02:** Nenhum serviço novo para operar.
- **ADR-001-CONS-03:** Um cliente lento ou fora do ar não atrasa a mudança de status.

### Negativas
- **ADR-001-CONS-04:** A transação de `changeStatus` ganha uma consulta aos webhooks do cliente e uma ou mais gravações (inferido).
- **ADR-001-CONS-05:** Um problema na outbox impede a mudança de status. É o preço de nunca perder evento.
- **ADR-001-CONS-06:** A tabela cresce sem parar. Para o acúmulo não deixar a leitura lenta, Diego conta com índices e leitura em lotes pequenos. O arquivamento das linhas entregues, citado como "30 dias ou assim", ficou fora desta feature.
- **ADR-001-CONS-07:** Um webhook cadastrado depois da mudança de status não recebe o evento, porque o filtro já foi aplicado (inferido).

**Trade-off:** (ADR-001-TRADE-01) aceitamos mais trabalho na transação de pedidos e uma tabela para cuidar, em troca de nunca mudar um status sem registrar o evento e de não operar infraestrutura nova.

## Pontos em aberto

- **ADR-001-ABERTO-01: Mudanças simultâneas do mesmo pedido.** `changeStatus` lê o pedido sem trava, e um teste mostrou que três mudanças iguais ao mesmo tempo são todas aceitas (`docs/research/estado-atual-do-codigo/deep-research.md`). A outbox registraria três eventos para um fato só. A reunião não tratou disso.
- **ADR-001-ABERTO-02: Cliente com vários webhooks.** A reunião não disse se a outbox guarda uma linha por evento ou uma por evento e webhook. Proposta a confirmar: uma por evento e webhook, para que a falha de um não repita a entrega nos outros.

## Referências

- [09:00] Marcos: pedido dos três clientes e a consulta repetida a `GET /orders`
- [09:04] Bruno: por que a chamada síncrona não serve
- [09:06] Diego: o padrão outbox e a garantia que ele dá
- [09:07] Larissa: Redis Streams exigiria mais infraestrutura
- [09:07] Diego: time pequeno, e o MySQL existente resolve
- [09:07] Bruno: preocupação com o acúmulo de eventos
- [09:08] Diego: índices, leitura em lotes e arquivamento fora do escopo
- [09:08] Larissa: decisão fechada
- [09:34] Diego: a dúvida entre filtrar na gravação ou na entrega, e a concordância
- [09:34] Bruno: filtro na gravação, para economizar linhas
- [09:40] Bruno: se a outbox falhar, a mudança de status é desfeita
- `src/modules/orders/order.service.ts`: a transação de `changeStatus`
