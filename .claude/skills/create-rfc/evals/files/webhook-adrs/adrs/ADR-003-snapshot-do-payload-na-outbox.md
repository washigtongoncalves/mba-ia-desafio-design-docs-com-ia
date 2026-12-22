# ADR-003: Payload enxuto, gravado pronto na outbox

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Bruno (levantou), Larissa (escolheu), Diego
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (a tabela e a transação em que o payload é gravado)

## Contexto

Entre a mudança de status e a entrega podem passar segundos ou, com retries, horas. Nesse intervalo o pedido pode mudar de novo. Era preciso decidir se o evento guarda o conteúdo pronto ou só a referência ao pedido.

No código atual, o pedido também pode desaparecer nesse intervalo: `delete`, em `src/modules/orders/order.service.ts`, permite apagar pedidos `CANCELLED`.

Também era preciso decidir quanto do pedido vai no evento, já que o conteúdo sai da nossa infraestrutura.

## Decisão

O payload é montado e gravado na outbox no momento em que o status muda. O worker envia o que está gravado, sem consultar o pedido de novo. Assim, o evento sempre reflete o estado do pedido naquela mudança.

O payload é um JSON enxuto: identificação do evento, do pedido e do cliente, status anterior e novo, momento do evento e campos básicos como o valor total. Os itens do pedido não vão. O cliente que precisar de detalhes consulta o pedido na API.

## Alternativas Consideradas

### ADR-003-ALT-01: Guardar só o ID do pedido e montar o payload no envio
- **Prós:** linhas menores, e uma correção no formato valeria também para eventos pendentes (inferido).
- **Contras:** se o pedido mudar antes do envio, o evento descreve um estado que não é o daquela mudança.
- **Por que não:** criaria casos difíceis de explicar ao cliente. O time preferiu que o evento registre o momento da mudança.

### ADR-003-ALT-02: Incluir os itens do pedido no payload
- **Prós:** o cliente não precisaria de uma segunda chamada (inferido).
- **Contras:** aumenta o tamanho do evento.
- **Por que não:** a consulta do pedido na API já entrega os detalhes a quem precisar.

## Consequências

### Positivas
- Todas as tentativas de envio de um evento levam o mesmo conteúdo.
- O worker não depende do pedido, nem mesmo se ele for apagado depois (inferido).
- Menos dados de pedidos saem da nossa infraestrutura (inferido).

### Negativas
- O mesmo dado fica no pedido e no evento, e a outbox ocupa mais espaço (inferido).
- Eventos já gravados saem no formato antigo se o payload mudar, inclusive os reprocessados dias depois (inferido).
- O cliente pode receber um evento cujo status já foi superado, e só percebe isso pelo momento do evento (inferido).
- Quem precisa dos itens faz outra chamada, e ela mostra o pedido como está agora, não como estava no evento (inferido).

**Trade-off:** Aceitamos dados duplicados e uma consulta extra para alguns clientes em troca de eventos fiéis ao momento da mudança.

## Pontos em aberto

- O time definiu que um payload acima de 64 KB gera erro, mas não disse onde. Se a verificação ocorrer na gravação do evento, o erro desfaz a mudança de status do pedido (inferido, pela regra do ADR-001). Se ocorrer no envio, falta dizer para onde o evento vai.
- O snapshot cobre o payload. Não foi dito se a URL e a situação do webhook usadas no envio são as atuais ou as do momento do evento, o que importa quando o cliente edita, desativa ou remove um webhook com envios pendentes.

## Referências

- [09:23] Sofia: evento grande demais deve dar erro, sem truncar.
- [09:24] Larissa: limite de 64 KB.
- [09:43] Diego: campos do payload, sem itens.
- [09:51] Bruno: pergunta entre payload pronto e só o ID do pedido.
- [09:52] Larissa: preferência pelo payload pronto e motivo.
- [09:52] Diego: "Concordo, snapshot na inserção."
- [09:52] Bruno: "Beleza, snapshot. Decidido."
- `src/modules/orders/order.service.ts`: `delete` permite apagar pedidos cancelados.
