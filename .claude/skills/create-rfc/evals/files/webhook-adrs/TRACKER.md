# Tracker

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| ADR-001 | docs/adrs/ADR-001-outbox-no-mysql.md | Decisão | Outbox no MySQL, gravada na transação que muda o status | TRANSCRICAO | [09:08] Larissa; [09:40] Bruno; [09:34] Bruno |
| ADR-001-ALT-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Chamada HTTP síncrona dentro de changeStatus | TRANSCRICAO | [09:04] Bruno; [09:06] Diego |
| ADR-001-ALT-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Redis Streams ou serviço de fila semelhante | TRANSCRICAO | [09:07] Larissa; [09:07] Diego |
| ADR-002 | docs/adrs/ADR-002-worker-separado-com-polling.md | Decisão | Worker único em processo separado, com polling de 2 segundos | TRANSCRICAO | [09:10] Larissa; [09:11] Diego; [09:13] Larissa |
| ADR-002-ALT-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Trigger do banco para avisar o worker | TRANSCRICAO | [09:09] Bruno; [09:09] Diego |
| ADR-002-ALT-02 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Worker dentro do processo da API | TRANSCRICAO | [09:11] Diego |
| ADR-002-ALT-03 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Vários workers em paralelo (adiado) | TRANSCRICAO | [09:12] Diego; [09:13] Diego |
| ADR-003 | docs/adrs/ADR-003-snapshot-do-payload-na-outbox.md | Decisão | Payload enxuto, gravado pronto na outbox | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno; [09:43] Diego |
| ADR-003-ALT-01 | docs/adrs/ADR-003-snapshot-do-payload-na-outbox.md | Alternativa descartada | Guardar só o ID do pedido e montar o payload no envio | TRANSCRICAO | [09:51] Bruno; [09:52] Larissa |
| ADR-003-ALT-02 | docs/adrs/ADR-003-snapshot-do-payload-na-outbox.md | Alternativa descartada | Incluir os itens do pedido no payload | TRANSCRICAO | [09:43] Diego |
| ADR-004 | docs/adrs/ADR-004-retry-com-backoff-e-dlq.md | Decisão | 5 tentativas com backoff 1m/5m/30m/2h/12h, depois DLQ em tabela separada com replay manual | TRANSCRICAO | [09:17] Larissa; [09:18] Diego; [09:19] Larissa |
| ADR-004-ALT-01 | docs/adrs/ADR-004-retry-com-backoff-e-dlq.md | Alternativa descartada | Limite de 3 tentativas | TRANSCRICAO | [09:16] Bruno; [09:16] Diego |
| ADR-004-ALT-02 | docs/adrs/ADR-004-retry-com-backoff-e-dlq.md | Alternativa descartada | Retry sem limite, com backoff | TRANSCRICAO | [09:15] Diego |
| ADR-004-ALT-03 | docs/adrs/ADR-004-retry-com-backoff-e-dlq.md | Alternativa descartada | Marcar a falha permanente na própria outbox | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| ADR-005 | docs/adrs/ADR-005-entrega-at-least-once-com-x-event-id.md | Decisão | Entrega at-least-once, com deduplicação pelo cliente via X-Event-Id | TRANSCRICAO | [09:26] Larissa; [09:25] Diego |
| ADR-005-ALT-01 | docs/adrs/ADR-005-entrega-at-least-once-com-x-event-id.md | Alternativa descartada | Garantir entrega exactly-once | TRANSCRICAO | [09:25] Diego |
| ADR-006 | docs/adrs/ADR-006-hmac-sha256-com-secret-por-endpoint.md | Decisão | HMAC-SHA256 sobre o corpo, secret por endpoint e rotação com 24 horas em paralelo | TRANSCRICAO | [09:22] Sofia |
| ADR-006-ALT-01 | docs/adrs/ADR-006-hmac-sha256-com-secret-por-endpoint.md | Alternativa descartada | Uma secret global da plataforma | TRANSCRICAO | [09:21] Sofia |
| ADR-007 | docs/adrs/ADR-007-reuso-dos-padroes-do-projeto.md | Decisão | Webhooks como módulo comum, com reuso dos padrões do projeto e do controle de acesso | TRANSCRICAO | [09:30] Larissa; [09:36] Larissa; [09:37] Sofia |
| ADR-007-ALT-01 | docs/adrs/ADR-007-reuso-dos-padroes-do-projeto.md | Alternativa descartada | Serviço separado, com estrutura própria (inferido, não discutida) | CODIGO | src/app.ts; src/modules/orders/order.routes.ts |
