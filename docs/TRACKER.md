# Tracker de Rastreabilidade

Liga cada item dos documentos à sua origem na transcrição ou no código.

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| ADR-001 | docs/adrs/ADR-001-outbox-no-mysql.md | Decisão | Outbox no MySQL, gravada na transação que muda o status | TRANSCRICAO | [09:06] Diego; [09:08] Larissa |
| ADR-001-ALT-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Chamada síncrona no service de pedidos | TRANSCRICAO | [09:04] Bruno; [09:06] Diego |
| ADR-001-ALT-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Redis Streams ou outra fila externa | TRANSCRICAO | [09:07] Larissa; [09:07] Diego |
| ADR-001-ALT-03 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Filtrar o status na hora da entrega | TRANSCRICAO | [09:34] Diego; [09:34] Bruno |
| ADR-002 | docs/adrs/ADR-002-worker-separado-com-polling.md | Decisão | Worker único em processo separado, com polling de 2 segundos | TRANSCRICAO | [09:10] Larissa; [09:11] Diego; [09:12] Diego; [09:13] Larissa |
| ADR-002-ALT-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Trigger do banco para avisar o worker | TRANSCRICAO | [09:09] Bruno; [09:09] Diego |
| ADR-002-ALT-02 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Worker dentro do processo da API | TRANSCRICAO | [09:11] Diego |
| ADR-002-ALT-03 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Vários workers em paralelo | TRANSCRICAO | [09:12] Diego; [09:13] Diego |
| ADR-003 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Decisão | 5 tentativas, lidas como 1 inicial e até 5 retentativas, com backoff de 1m, 5m, 30m, 2h e 12h, depois DLQ em tabela separada | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:48] Larissa; [09:18] Diego |
| ADR-003-ALT-01 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Três retentativas | TRANSCRICAO | [09:16] Bruno; [09:16] Diego |
| ADR-003-ALT-02 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Retentar sem limite | TRANSCRICAO | [09:15] Diego |
| ADR-003-ALT-03 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Marcar a falha na própria outbox | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| ADR-004 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Decisão | Entrega at-least-once, com deduplicação pelo `X-Event-Id` | TRANSCRICAO | [09:25] Diego; [09:26] Larissa |
| ADR-004-ALT-01 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Alternativa descartada | Garantia exactly-once | TRANSCRICAO | [09:25] Diego |
| ADR-005 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Decisão | HMAC-SHA256 sobre o corpo, secret por endpoint e rotação com 24 horas de convivência | TRANSCRICAO | [09:22] Sofia |
| ADR-005-ALT-01 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Alternativa descartada | Secret global da plataforma | TRANSCRICAO | [09:21] Sofia |
| ADR-006 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Decisão | Reuso dos padrões do projeto, com prefixo `WEBHOOK_` nos códigos de erro | TRANSCRICAO | [09:30] Larissa; [09:29] Larissa |
| ADR-006-ALT-01 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Alternativa descartada | Estrutura e bibliotecas próprias para webhooks (inferido, não discutida) | CODIGO | src/modules/customers/customer.service.ts; src/shared/errors/app-error.ts |
| ADR-006-ALT-02 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Alternativa descartada | Passar o repository de webhooks para o service de pedidos | TRANSCRICAO | [09:41] Bruno; [09:41] Diego |
| ADR-007 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Decisão | Payload montado e gravado na outbox no momento da mudança de status | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno |
| ADR-007-ALT-01 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Alternativa descartada | Guardar só o identificador e montar o payload na entrega | TRANSCRICAO | [09:51] Bruno; [09:52] Larissa |
| RFC-PROP-01 | docs/RFC.md | Decisão | Outbox no MySQL, gravada na transação do pedido | TRANSCRICAO | [09:08] Larissa; [09:40] Bruno |
| RFC-PROP-02 | docs/RFC.md | Decisão | Worker único em processo próprio, com consulta a cada 2 segundos | TRANSCRICAO | [09:10] Larissa; [09:11] Diego; [09:12] Diego |
| RFC-PROP-03 | docs/RFC.md | Decisão | 5 tentativas, lidas como 1 inicial e até 5 retentativas, e DLQ com reprocessamento por `ADMIN` | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:48] Larissa; [09:18] Diego; [09:36] Larissa |
| RFC-PROP-04 | docs/RFC.md | Decisão | Entrega at-least-once com identificador único por evento | TRANSCRICAO | [09:25] Diego; [09:26] Larissa |
| RFC-PROP-05 | docs/RFC.md | Decisão | HMAC-SHA256 do corpo, secret por webhook e 24 horas de convivência na rotação | TRANSCRICAO | [09:22] Sofia |
| RFC-PROP-06 | docs/RFC.md | Decisão | Webhooks como módulo, com os padrões existentes do projeto | TRANSCRICAO | [09:30] Larissa; [09:36] Larissa |
| RFC-PROP-07 | docs/RFC.md | Decisão | Conteúdo do evento gravado pronto na hora da mudança | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno |
| RFC-ALT-01 | docs/RFC.md | Alternativa descartada | Chamada síncrona ao cliente na mudança de status | TRANSCRICAO | [09:04] Bruno; [09:06] Diego |
| RFC-ALT-02 | docs/RFC.md | Alternativa descartada | Redis Streams | TRANSCRICAO | [09:07] Larissa; [09:07] Diego |
| RFC-ALT-03 | docs/RFC.md | Alternativa descartada | Trigger do banco para acordar o worker | TRANSCRICAO | [09:09] Bruno; [09:09] Diego |
| RFC-ALT-04 | docs/RFC.md | Alternativa descartada | Garantia exactly-once | TRANSCRICAO | [09:25] Diego |
| RFC-QA-01 | docs/RFC.md | Questão em aberto | Quem pode cadastrar webhook para qual cliente | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| RFC-QA-02 | docs/RFC.md | Questão em aberto | Headers de horário e identificador fora da assinatura e secret vazada que vale por 24 horas | TRANSCRICAO | [09:22] Sofia; [09:44] Diego; [09:21] Sofia |
| RFC-QA-03 | docs/RFC.md | Questão em aberto | Eventos duplicados na origem em mudanças simultâneas do mesmo pedido | CODIGO | src/modules/orders/order.service.ts |
| RFC-QA-04 | docs/RFC.md | Questão em aberto | Ordem dos eventos de um pedido durante as retentativas | TRANSCRICAO | [09:12] Diego; [09:13] Larissa |
| RFC-QA-05 | docs/RFC.md | Questão em aberto | Limite de chamadas por cliente | TRANSCRICAO | [09:38] Diego; [09:39] Larissa |
| RFC-IMP-01 | docs/RFC.md | Impacto | A transação que muda o status passa a gravar o evento | TRANSCRICAO | [09:40] Bruno |
| RFC-IMP-02 | docs/RFC.md | Impacto | Mais um processo para implantar e monitorar | TRANSCRICAO | [09:11] Diego |
| RFC-IMP-03 | docs/RFC.md | Impacto | Cliente expõe https, confere a assinatura e descarta repetições | TRANSCRICAO | [09:23] Sofia; [09:20] Sofia; [09:25] Diego |
| RFC-RISCO-01 | docs/RFC.md | Risco | Cliente que não responde atrasa os demais | TRANSCRICAO | [09:42] Diego; [09:12] Diego |
| RFC-RISCO-02 | docs/RFC.md | Risco | Webhook que aponta para a rede interna | TRANSCRICAO | [09:23] Sofia |
| RFC-RISCO-03 | docs/RFC.md | Risco | Log não esconde a secret e cadastro público aceita `ADMIN` | CODIGO | src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts |
| RFC-RISCO-04 | docs/RFC.md | Risco | Três sprints podem não caber no prazo da Atlas | TRANSCRICAO | [09:45] Marcos; [09:46] Larissa; [09:46] Sofia |
