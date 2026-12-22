# ADR-004: Entrega at-least-once com X-Event-Id

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego propôs, Larissa fechou
- **ADRs relacionados:** [ADR-002](./ADR-002-reenvio-com-backoff-e-dlq.md) (o reenvio é o que pode gerar duplicatas)

## Contexto

Com reenvio automático, o cliente pode receber o mesmo evento mais de uma vez. Ele precisa de um jeito de reconhecer a repetição.

## Decisão

A entrega é garantida ao menos uma vez. Cada evento tem um UUID único, gerado ao entrar na outbox e enviado no cabeçalho `X-Event-Id`. O cliente usa esse identificador para descartar repetições.

## Alternativas Consideradas

### ADR-004-ALT-01: Entrega exatamente uma vez
- **Prós:** o cliente não precisaria tratar repetições.
- **Contras:** exige coordenação dos dois lados e é muito mais complexa.
- **Por que não:** a entrega ao menos uma vez com identificador resolve quase todos os casos e é padrão de mercado.

## Consequências

### Positivas
- Solução simples e conhecida pelos clientes.

### Negativas
- A responsabilidade de descartar repetições fica com o cliente.

**Trade-off:** aceitamos passar o controle de duplicatas ao cliente em troca de uma entrega mais simples.

## Referências

- [09:24] Diego: garantia ao menos uma vez
- [09:25] Diego: identificador único e comparação com a entrega exatamente uma vez
- [09:25] Sofia: a responsabilidade passa para o cliente
- [09:26] Larissa: decisão fechada
