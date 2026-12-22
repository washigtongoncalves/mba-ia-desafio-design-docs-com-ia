# ADR-002: Reenvio com backoff e DLQ em tabela separada

- **Status:** Aceito
- **Data:** 2025-11-06
- **Decisores:** Diego propôs, Larissa fechou
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (origem dos eventos enviados), [ADR-004](./ADR-004-entrega-at-least-once.md) (o reenvio pode gerar duplicatas)

## Contexto

O sistema do cliente pode ficar fora do ar. Um cliente já teve uma manutenção planejada de duas horas, e os eventos desse período não podem ser perdidos nem ficar pendentes para sempre.

## Decisão

Quando o envio falha, o sistema faz 3 tentativas, com intervalos de 1 minuto, 5 minutos e 30 minutos. Esgotadas as tentativas, o evento vai para uma tabela separada de falhas definitivas (DLQ), com o conteúdo, o motivo e o momento da falha. Um administrador pode recolocá-lo na fila.

## Alternativas Consideradas

### ADR-002-ALT-01: Cinco tentativas
- **Prós:** cobre indisponibilidades mais longas.
- **Contras:** mantém eventos pendentes por mais tempo.
- **Por que não:** três tentativas são mais agressivas e liberam a fila antes.

### ADR-002-ALT-02: Marcar a falha na própria outbox
- **Prós:** evita uma segunda tabela (inferido).
- **Contras:** mistura falhas definitivas com eventos pendentes.
- **Por que não:** a tabela separada deixa a leitura da outbox mais limpa e serve de evidência.

## Consequências

### Positivas
- Cobre indisponibilidades curtas sem ação manual.
- As falhas ficam guardadas para investigação e reprocessamento.

### Negativas
- Depois da última tentativa, a entrega depende de um administrador.

**Trade-off:** aceitamos reprocessamento manual em troca de não tentar para sempre.

## Referências

- [09:15] Diego: backoff com teto de tentativas e DLQ
- [09:16] Bruno: três tentativas
- [09:17] Diego: intervalos
- [09:17] Larissa: decisão fechada
- [09:18] Diego: tabela separada e reprocessamento por administrador
