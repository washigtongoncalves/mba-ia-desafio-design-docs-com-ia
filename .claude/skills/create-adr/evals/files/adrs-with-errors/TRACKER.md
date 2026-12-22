# Tracker

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| PRD-FR-01 | docs/PRD.md | Requisito Funcional | Cadastrar webhook | TRANSCRICAO | [09:31] Marcos |
| ADR-001 | docs/adrs/ADR-001-outbox-no-mysql.md | Decisão | Outbox no MySQL | TRANSCRICAO | [09:08] Larissa; [09:06] Diego |
| ADR-001-ALT-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Envio síncrono | TRANSCRICAO | [09:04] Bruno |
| ADR-001-ALT-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Redis Streams | TRANSCRICAO | [09:07] Larissa; [09:07] Diego |
| ADR-001-ALT-03 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Apache Kafka | TRANSCRICAO | [09:07] Larissa |
| ADR-002 | docs/adrs/ADR-002-reenvio-com-backoff-e-dlq.md | Decisão | 3 tentativas com backoff e DLQ em tabela separada | TRANSCRICAO | [09:16] Bruno; [09:18] Diego |
| ADR-002-ALT-01 | docs/adrs/ADR-002-reenvio-com-backoff-e-dlq.md | Alternativa descartada | Cinco tentativas | TRANSCRICAO | [09:15] Diego |
| ADR-002-ALT-02 | docs/adrs/ADR-002-reenvio-com-backoff-e-dlq.md | Alternativa descartada | Marcar a falha na própria outbox | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| ADR-003 | docs/adrs/ADR-003-assinatura-hmac-com-secret-por-endpoint.md | Decisão | HMAC-SHA256 com secret por endpoint e rotação de 12 horas | TRANSCRICAO | [09:22] Sofia; [09:21] Sofia |
| ADR-003-ALT-01 | docs/adrs/ADR-003-assinatura-hmac-com-secret-por-endpoint.md | Alternativa descartada | Secret global da plataforma | TRANSCRICAO | [09:21] Sofia |
| ADR-004 | docs/adrs/ADR-004-entrega-at-least-once.md | Decisão | At-least-once com X-Event-Id | TRANSCRICAO | [09:26] Larissa; [09:25] Diego |
| ADR-004-ALT-01 | docs/adrs/ADR-004-entrega-at-least-once.md | Alternativa descartada | Entrega exatamente uma vez | TRANSCRICAO | [09:25] Diego |
| ADR-005 | docs/adrs/ADR-005-alerta-por-email.md | Decisão | Alerta por e-mail após 3 falhas | TRANSCRICAO | [09:37] Marcos |
| ADR-005-ALT-01 | docs/adrs/ADR-005-alerta-por-email.md | Alternativa descartada | Não avisar o cliente | TRANSCRICAO | [09:37] Marcos |
