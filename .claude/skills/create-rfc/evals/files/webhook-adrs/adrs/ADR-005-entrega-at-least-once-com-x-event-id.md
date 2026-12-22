# ADR-005: Entrega at-least-once, com deduplicação pelo cliente via X-Event-Id

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego (propôs), Larissa (fechou), Sofia, Marcos
- **ADRs relacionados:** [ADR-002](./ADR-002-worker-separado-com-polling.md) (o processo que precisa retomar envios interrompidos), [ADR-004](./ADR-004-retry-com-backoff-e-dlq.md) (origem das repetições)

## Contexto

Quando o worker não recebe resposta, não há como saber se o cliente processou o evento. Tentar de novo pode entregar o mesmo evento duas vezes, e não tentar pode perdê-lo. Os clientes precisam saber com qual garantia contar, porque isso muda o que eles têm de construir.

## Decisão

Garantimos que o evento é entregue pelo menos uma vez, dentro do limite de tentativas do ADR-004. O cliente pode receber o mesmo evento mais de uma vez e precisa estar preparado.

Cada evento recebe um UUID quando entra na outbox. Ele vai no header `X-Event-Id` e identifica o evento, não a tentativa. O cliente usa esse valor para descartar repetições.

O motivo principal é a simplicidade: é o padrão de mercado e cobre quase todos os casos sem coordenação entre os dois lados. Marcos vai destacar essa regra no portal de desenvolvedores.

## Alternativas Consideradas

### ADR-005-ALT-01: Garantir entrega exactly-once
- **Prós:** o cliente não precisaria tratar repetições, o que responde à ressalva de Sofia sobre passar a responsabilidade para ele.
- **Contras:** exige coordenação dos dois lados e é muito mais complexo.
- **Por que não:** o ganho não compensa, já que o identificador por evento resolve quase todos os casos.

## Consequências

### Positivas
- Na dúvida, o worker pode reenviar sem risco de contrato.
- Stripe e GitHub, segundo Diego, funcionam assim, então a regra tende a ser conhecida por quem integra.
- O mesmo identificador serve para rastrear um evento entre os nossos registros e os do cliente (inferido).

### Negativas
- Cada cliente precisa guardar os identificadores recebidos e descartar repetições. Quem não fizer isso pode processar a mesma mudança duas vezes.
- A garantia depende da documentação para o cliente, não só do nosso código (inferido).
- Depois de esgotadas as tentativas, a entrega depende do replay manual.

**Trade-off:** Aceitamos passar a deduplicação para o cliente em troca de um envio simples que não perde eventos por causa de uma resposta incerta.

## Pontos em aberto

- O worker marca o evento como "processando" e lê só os pendentes. Se ele cair nesse meio, o evento fica preso e nunca é entregue, o que quebra a garantia (inferido). Falta definir como esses eventos voltam para a fila.
- O identificador nasce quando o evento entra na outbox, e o replay o recoloca lá. Falta confirmar que o replay mantém o identificador original. Se gerar outro, o cliente que já processou o evento não reconhece a repetição (inferido).

## Referências

- [09:08] Diego: situações do evento na outbox e leitura só dos pendentes.
- [09:18] Diego: replay recoloca o evento como pendente.
- [09:24] Diego: garantia at-least-once.
- [09:25] Diego: `X-Event-Id`, padrão de mercado e custo do exactly-once.
- [09:25] Sofia: "Isso joga responsabilidade pro cliente."
- [09:26] Marcos: destaque no portal de desenvolvedores.
- [09:26] Larissa: "At-least-once com X-Event-Id pra dedup do lado do cliente. Decisão."
