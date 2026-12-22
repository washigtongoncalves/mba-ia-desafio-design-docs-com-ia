# ADR-001: Outbox no MySQL, gravada na transação que muda o status

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego (propôs), Larissa (fechou), Bruno
- **ADRs relacionados:** [ADR-002](./ADR-002-worker-separado-com-polling.md) (quem lê a outbox), [ADR-003](./ADR-003-snapshot-do-payload-na-outbox.md) (o que é gravado nela)

## Contexto

Três clientes B2B pediram para ser avisados quando o status dos pedidos deles muda. Hoje eles consultam a API de tempos em tempos. Para eles, qualquer atraso abaixo de 10 segundos já conta como tempo real.

A mudança de status acontece em `changeStatus`, em `src/modules/orders/order.service.ts`. Uma única transação atualiza o pedido, grava o histórico e, em algumas transições, baixa ou repõe estoque. O sistema não tem fila nem mecanismo de eventos, e o `docker-compose.yml` só sobe o MySQL.

O aviso não pode atrasar nem desfazer a mudança de status por causa de um cliente lento ou fora do ar. Também não pode se perder depois que o status mudou.

## Decisão

Usamos o padrão outbox no MySQL que já existe. Na mesma transação que muda o status, `changeStatus` grava o evento na tabela `webhook_outbox`. Um worker lê essa tabela depois e faz as chamadas HTTP.

O motivo principal é a consistência: se a transação confirma, o evento está registrado; se é desfeita, o evento some junto. Se a gravação do evento falhar, a mudança de status também é desfeita.

O evento só é gravado se algum webhook do cliente quer receber aquele status. O filtro acontece na gravação, não no envio.

## Alternativas Consideradas

### ADR-001-ALT-01: Chamada HTTP síncrona dentro de `changeStatus`
- **Prós:** sem tabela nem worker, e com o menor atraso possível (inferido).
- **Contras:** um cliente lento trava mudanças de status de outros pedidos. Com o cliente fora do ar, restaria desfazer a mudança de status.
- **Por que não:** a operação de pedidos passaria a depender da disponibilidade do sistema do cliente.

### ADR-001-ALT-02: Redis Streams ou serviço de fila semelhante
- **Prós:** é feito para distribuir eventos e avisa o consumidor sem polling (inferido).
- **Contras:** exige subir e operar mais infraestrutura.
- **Por que não:** o time é pequeno e considerou isso exagero, já que o MySQL existente resolve.

## Consequências

### Positivas
- Não existe caso de status alterado sem o evento correspondente, quando há webhook interessado.
- Nenhuma infraestrutura nova para operar.
- Cliente lento ou fora do ar não afeta a API de pedidos.

### Negativas
- Um erro na gravação da outbox impede a mudança de status do pedido. Foi uma escolha consciente.
- A transação de `changeStatus`, já considerada pesada, ganha a consulta aos webhooks do cliente e mais uma escrita (inferido).
- A tabela cresce sem limpeza. O arquivamento das linhas entregues, estimado em 30 dias, ficou fora do escopo.
- Um webhook cadastrado depois da mudança de status não recebe o evento, e não fica registro de que ele foi filtrado (inferido).

**Trade-off:** Aceitamos uma transação maior e uma tabela que precisa de manutenção em troca de nunca perder um evento e não operar outra infraestrutura.

## Pontos em aberto

- Quando dois webhooks do mesmo cliente querem o mesmo status, grava-se uma linha por evento ou uma por webhook? Uma linha só não consegue registrar que um recebeu e o outro falhou. A resposta também define se os dois recebem o mesmo `X-Event-Id`.
- A criação do pedido grava o histórico de `PENDING` no método `create`, sem passar por `changeStatus`. Do jeito que foi decidido, um cliente que assine `PENDING` nunca recebe nada. A reunião não tratou desse caso.
- `changeStatus` lê o pedido sem bloqueio de linha. Duas mudanças simultâneas podem partir do mesmo status e gravar eventos contraditórios (inferido a partir do código).

## Referências

- [09:02] Marcos: abaixo de 10 segundos já é "tempo real".
- [09:04] Bruno: motivos contra a chamada síncrona.
- [09:06] Diego: explicação do outbox e da garantia de consistência.
- [09:07] Larissa: Redis Streams exigiria mais infraestrutura.
- [09:07] Diego: time pequeno, MySQL existente resolve.
- [09:08] Larissa: "Tá decidido então: outbox em MySQL."
- [09:34] Bruno: filtro na inserção.
- [09:40] Bruno: falha na outbox desfaz a mudança de status.
- `src/modules/orders/order.service.ts`: transação de `changeStatus` e criação do pedido em `create`.
