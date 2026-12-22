# ADR-004: Entrega at-least-once com X-Event-Id

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Diego propôs, Larissa fechou, com ressalva de Sofia
- **ADRs relacionados:** [ADR-003](./ADR-003-retry-com-backoff-e-dlq.md) (as retentativas podem duplicar entregas), [ADR-001](./ADR-001-outbox-no-mysql.md) (onde o identificador é criado)

## Status

Aceito

## Contexto

Quando uma chamada falha, nem sempre dá para saber se o cliente a processou. Ele pode ter recebido o evento e a resposta ter se perdido no caminho (inferido). Ao tentar de novo, corremos o risco de entregar o mesmo evento duas vezes.

Era preciso escolher que garantia oferecer e como o cliente lida com repetições.

## Decisão

Garantimos que cada evento é entregue pelo menos uma vez, dentro do limite de tentativas do ADR-003. Depois dele, a entrega fica na DLQ e só sai com reprocessamento manual. O cliente pode receber o mesmo evento mais de uma vez e precisa estar preparado.

Cada evento recebe um UUID quando entra na outbox. Ele vai no header `X-Event-Id`, e o cliente o usa para descartar repetições.

## Alternativas Consideradas

### ADR-004-ALT-01: Garantir exactly-once
- **Prós:** o cliente não precisaria tratar repetição (inferido)
- **Contras:** exige coordenação dos dois lados e é muito mais complexo
- **Por que não:** a entrega at-least-once com identificador resolve "99% dos casos", nas palavras de Diego, e é o que Stripe e GitHub fazem, segundo ele

## Consequências

### Positivas
- **ADR-004-CONS-01:** Na dúvida sobre uma chamada, o worker tenta de novo em vez de dar a entrega por feita.
- **ADR-004-CONS-02:** O cliente tem uma regra simples: identificador repetido, evento já recebido. Com mais de um webhook, a regra vale para cada um (ADR-004-ABERTO-03).

### Negativas
- **ADR-004-CONS-03:** A deduplicação fica com o cliente, ponto que Sofia levantou. Quem não a fizer pode processar a mesma mudança duas vezes.
- **ADR-004-CONS-04:** Cada cliente precisa guardar os identificadores já recebidos (inferido).
- **ADR-004-CONS-05:** A regra só funciona se for conhecida. Marcos vai destacá-la no portal do desenvolvedor.

**Trade-off:** (ADR-004-TRADE-01) aceitamos transferir a deduplicação para o cliente, em troca de não descartar uma entrega na dúvida e de manter o desenho simples.

## Pontos em aberto

- **ADR-004-ABERTO-01: Por quanto tempo guardar os identificadores.** A última tentativa pode ocorrer 14h36 depois da primeira falha, e o reprocessamento manual não tem prazo. O cliente precisa saber por quanto tempo deve guardá-los.
- **ADR-004-ABERTO-02: Identificador no reprocessamento.** A reunião não disse se ele se mantém. Proposta a confirmar: manter, para o cliente poder deduplicar.
- **ADR-004-ABERTO-03: Mesmo evento em dois webhooks.** Se o cliente tem dois webhooks para o mesmo status, o caso não foi discutido. Diego disse que o identificador é "único por evento", o que indica o mesmo nos dois. Nesse caso, quem deduplica só por ele descarta a segunda entrega. Proposta a confirmar: usar o mesmo identificador e avisar que a deduplicação é por webhook.
- **ADR-004-ABERTO-04: Duplicidade na origem.** Mudanças simultâneas do mesmo pedido gerariam eventos com identificadores diferentes, que o cliente não consegue deduplicar. O caso é o ADR-001-ABERTO-01 do [ADR-001](./ADR-001-outbox-no-mysql.md).

## Referências

- [09:24] Diego: garantia at-least-once
- [09:25] Diego: `X-Event-Id`, comparação com Stripe e GitHub, e por que não exactly-once
- [09:25] Sofia: a responsabilidade passa para o cliente
- [09:26] Marcos: destaque no portal do desenvolvedor
- [09:26] Larissa: decisão fechada
