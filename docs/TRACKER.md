# Tracker de Rastreabilidade

Liga cada item dos documentos à sua origem na transcrição ou no código. Quando há mais de uma origem, elas vêm separadas por ponto e vírgula.

Nem tudo foi dito na reunião. No tipo "Proposta" e nos itens marcados com "(proposta)" ou "(inferido)", a localização mostra a fala ou o arquivo de onde o item parte ou em que a lacuna aparece, e não uma decisão da equipe.

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| ADR-001 | docs/adrs/ADR-001-outbox-no-mysql.md | Decisão | Outbox no MySQL, gravada na transação que muda o status | TRANSCRICAO | [09:06] Diego; [09:08] Larissa |
| ADR-001-ALT-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Chamada síncrona no service de pedidos | TRANSCRICAO | [09:04] Bruno; [09:06] Diego |
| ADR-001-ALT-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Redis Streams ou outra fila externa | TRANSCRICAO | [09:07] Larissa; [09:07] Diego |
| ADR-001-ALT-03 | docs/adrs/ADR-001-outbox-no-mysql.md | Alternativa descartada | Filtrar o status na hora da entrega | TRANSCRICAO | [09:34] Diego; [09:34] Bruno |
| ADR-001-CONS-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência positiva | Mudança de status e registro do evento são atômicos | TRANSCRICAO | [09:06] Diego; [09:40] Bruno |
| ADR-001-CONS-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência positiva | Nenhum serviço novo para operar | TRANSCRICAO | [09:07] Diego |
| ADR-001-CONS-03 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência positiva | Cliente lento não atrasa a mudança de status | TRANSCRICAO | [09:04] Bruno; [09:06] Diego |
| ADR-001-CONS-04 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência negativa | Transação de `changeStatus` com uma consulta e gravações a mais (inferido) | TRANSCRICAO | [09:40] Bruno; [09:34] Bruno |
| ADR-001-CONS-05 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência negativa | Problema na outbox impede a mudança de status | TRANSCRICAO | [09:40] Bruno |
| ADR-001-CONS-06 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência negativa | Tabela da outbox cresce sem parar | TRANSCRICAO | [09:07] Bruno; [09:08] Diego |
| ADR-001-CONS-07 | docs/adrs/ADR-001-outbox-no-mysql.md | Consequência negativa | Webhook cadastrado depois da mudança não recebe o evento (inferido) | TRANSCRICAO | [09:34] Bruno |
| ADR-001-TRADE-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Trade-off | Mais trabalho na transação de pedidos em troca de nunca perder evento | TRANSCRICAO | [09:40] Bruno; [09:07] Diego |
| ADR-001-ABERTO-01 | docs/adrs/ADR-001-outbox-no-mysql.md | Questão em aberto | Mudanças simultâneas do mesmo pedido gerariam vários eventos (ver RFC-QA-03) | CODIGO | src/modules/orders/order.service.ts |
| ADR-001-ABERTO-02 | docs/adrs/ADR-001-outbox-no-mysql.md | Questão em aberto | Uma linha na outbox por evento ou por evento e webhook (ver FDD-PREM-01) | TRANSCRICAO | [09:34] Bruno; [09:44] Sofia |
| ADR-002 | docs/adrs/ADR-002-worker-separado-com-polling.md | Decisão | Worker único em processo separado, com polling de 2 segundos | TRANSCRICAO | [09:10] Larissa; [09:11] Diego; [09:12] Diego; [09:13] Larissa |
| ADR-002-ALT-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Trigger do banco para avisar o worker | TRANSCRICAO | [09:09] Bruno; [09:09] Diego |
| ADR-002-ALT-02 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Worker dentro do processo da API | TRANSCRICAO | [09:11] Diego |
| ADR-002-ALT-03 | docs/adrs/ADR-002-worker-separado-com-polling.md | Alternativa descartada | Vários workers em paralelo | TRANSCRICAO | [09:12] Diego; [09:13] Diego |
| ADR-002-CONS-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência positiva | Espera de no máximo 2 segundos pela próxima consulta | TRANSCRICAO | [09:09] Diego; [09:10] Larissa |
| ADR-002-CONS-02 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência positiva | API e worker reiniciam de forma independente | TRANSCRICAO | [09:11] Diego |
| ADR-002-CONS-03 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência positiva | Ordem por pedido enquanto nenhuma entrega falha | TRANSCRICAO | [09:12] Diego; [09:15] Diego |
| ADR-002-CONS-04 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência negativa | Mais um processo para implantar e monitorar (inferido) | TRANSCRICAO | [09:11] Larissa; [09:11] Diego |
| ADR-002-CONS-05 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência negativa | Consultas ao banco a cada 2 segundos, mesmo sem eventos (inferido) | TRANSCRICAO | [09:09] Diego |
| ADR-002-CONS-06 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência negativa | Worker é ponto único de falha das entregas (inferido) | TRANSCRICAO | [09:12] Diego; [09:11] Diego |
| ADR-002-CONS-07 | docs/adrs/ADR-002-worker-separado-com-polling.md | Consequência negativa | Capacidade de entrega limitada a um processo | TRANSCRICAO | [09:12] Diego; [09:13] Diego |
| ADR-002-TRADE-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Trade-off | Até 2 segundos de espera e um só worker em troca de simplicidade e ordem | TRANSCRICAO | [09:10] Larissa; [09:13] Larissa |
| ADR-002-ABERTO-01 | docs/adrs/ADR-002-worker-separado-com-polling.md | Questão em aberto | Cliente lento atrasa os demais (ver FDD-PREM-07) | TRANSCRICAO | [09:42] Diego; [09:12] Diego |
| ADR-002-ABERTO-02 | docs/adrs/ADR-002-worker-separado-com-polling.md | Questão em aberto | Saída do estado "processando" se o worker cair (ver FDD-PREM-06) | TRANSCRICAO | [09:08] Diego |
| ADR-002-ABERTO-03 | docs/adrs/ADR-002-worker-separado-com-polling.md | Questão em aberto | Encerramento atual, se copiado para o worker, interrompe entregas (ver FDD-FLUXO-02) | CODIGO | src/server.ts |
| ADR-003 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Decisão | 5 tentativas, lidas como 1 inicial e até 5 retentativas, com backoff de 1m, 5m, 30m, 2h e 12h, depois DLQ em tabela separada | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:48] Larissa; [09:18] Diego; [09:36] Sofia; [09:36] Larissa |
| ADR-003-ALT-01 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Três retentativas | TRANSCRICAO | [09:16] Bruno; [09:16] Diego |
| ADR-003-ALT-02 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Retentar sem limite | TRANSCRICAO | [09:15] Diego |
| ADR-003-ALT-03 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Alternativa descartada | Marcar a falha na própria outbox | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| ADR-003-CONS-01 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência positiva | Parada de algumas horas não perde entrega | TRANSCRICAO | [09:16] Diego; [09:17] Diego |
| ADR-003-CONS-02 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência positiva | Toda entrega termina em sucesso ou na DLQ | TRANSCRICAO | [09:15] Diego |
| ADR-003-CONS-03 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência positiva | Falhas definitivas guardadas com o motivo | TRANSCRICAO | [09:18] Diego |
| ADR-003-CONS-04 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência negativa | Espera de até 12 horas pela próxima retentativa (inferido) | TRANSCRICAO | [09:17] Diego |
| ADR-003-CONS-05 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência negativa | Depois da última retentativa, só ação manual | TRANSCRICAO | [09:18] Diego |
| ADR-003-CONS-06 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência negativa | Parada maior que 14h36 leva entregas para a DLQ (inferido) | TRANSCRICAO | [09:17] Diego; [09:17] Marcos |
| ADR-003-CONS-07 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Consequência negativa | Cliente não é avisado de que o webhook está falhando | TRANSCRICAO | [09:37] Marcos; [09:37] Larissa |
| ADR-003-TRADE-01 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Trade-off | Trabalho manual nas falhas longas em troca de um limite claro | TRANSCRICAO | [09:15] Diego; [09:17] Marcos; [09:18] Diego |
| ADR-003-ABERTO-01 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Questão em aberto | 5 ou 6 tentativas ao todo (ver FDD-ABERTO-06) | TRANSCRICAO | [09:48] Larissa; [09:17] Diego |
| ADR-003-ABERTO-02 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Questão em aberto | Ordem dos eventos durante as retentativas (ver RFC-QA-04) | TRANSCRICAO | [09:12] Diego; [09:13] Larissa |
| ADR-003-ABERTO-03 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Questão em aberto | Cadastro público aceita `ADMIN` e enfraquece o reprocessamento (ver FDD-DEP-07) | CODIGO | src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| ADR-003-ABERTO-04 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Questão em aberto | Como o administrador descobre os itens da DLQ (ver FDD-PREM-09) | TRANSCRICAO | [09:18] Diego; [09:35] Diego |
| ADR-003-ABERTO-05 | docs/adrs/ADR-003-retry-com-backoff-e-dlq.md | Questão em aberto | O que conta como falha, além do prazo de 10 segundos (ver FDD-PREM-05) | TRANSCRICAO | [09:42] Diego |
| ADR-004 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Decisão | Entrega at-least-once, com deduplicação pelo `X-Event-Id` | TRANSCRICAO | [09:25] Diego; [09:26] Larissa |
| ADR-004-ALT-01 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Alternativa descartada | Garantia exactly-once | TRANSCRICAO | [09:25] Diego |
| ADR-004-CONS-01 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Consequência positiva | Na dúvida, o worker tenta de novo | TRANSCRICAO | [09:24] Diego |
| ADR-004-CONS-02 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Consequência positiva | Regra simples: identificador repetido, evento já recebido | TRANSCRICAO | [09:25] Diego |
| ADR-004-CONS-03 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Consequência negativa | Deduplicação fica com o cliente | TRANSCRICAO | [09:25] Sofia |
| ADR-004-CONS-04 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Consequência negativa | Cliente precisa guardar os identificadores recebidos (inferido) | TRANSCRICAO | [09:25] Diego |
| ADR-004-CONS-05 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Consequência negativa | Regra precisa ser conhecida, com destaque no portal | TRANSCRICAO | [09:26] Marcos |
| ADR-004-TRADE-01 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Trade-off | Deduplicação com o cliente em troca de não descartar uma entrega na dúvida | TRANSCRICAO | [09:25] Sofia; [09:25] Diego |
| ADR-004-ABERTO-01 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Questão em aberto | Por quanto tempo o cliente guarda os identificadores | TRANSCRICAO | [09:25] Diego; [09:17] Diego; [09:18] Diego |
| ADR-004-ABERTO-02 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Questão em aberto | Identificador se mantém no reprocessamento (ver FDD-PREM-10) | TRANSCRICAO | [09:25] Diego; [09:18] Diego |
| ADR-004-ABERTO-03 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Questão em aberto | Mesmo evento em dois webhooks do cliente (ver FDD-PREM-01) | TRANSCRICAO | [09:25] Diego; [09:44] Sofia |
| ADR-004-ABERTO-04 | docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md | Questão em aberto | Eventos duplicados na origem não podem ser deduplicados (ver RFC-QA-03) | CODIGO | src/modules/orders/order.service.ts |
| ADR-005 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Decisão | HMAC-SHA256 sobre o corpo, secret por endpoint e rotação com 24 horas de convivência | TRANSCRICAO | [09:22] Sofia |
| ADR-005-ALT-01 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Alternativa descartada | Secret global da plataforma | TRANSCRICAO | [09:21] Sofia |
| ADR-005-CONS-01 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência positiva | Cliente confirma a origem e a integridade da entrega | TRANSCRICAO | [09:19] Sofia; [09:20] Sofia |
| ADR-005-CONS-02 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência positiva | Vazamento atinge um webhook, não a plataforma | TRANSCRICAO | [09:21] Sofia |
| ADR-005-CONS-03 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência positiva | 24 horas para trocar a secret sem parar a integração (ver ADR-005-ABERTO-03) | TRANSCRICAO | [09:21] Sofia |
| ADR-005-CONS-04 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência negativa | Plataforma guarda o valor original da secret, não um hash (inferido) | TRANSCRICAO | [09:20] Sofia; [09:21] Bruno |
| ADR-005-CONS-05 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência negativa | Secret vazada vale por até 24 horas depois da rotação (inferido) | TRANSCRICAO | [09:21] Sofia; [09:22] Diego |
| ADR-005-CONS-06 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Consequência negativa | Duas secrets do mesmo webhook durante 24 horas | TRANSCRICAO | [09:21] Sofia |
| ADR-005-TRADE-01 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Trade-off | Uma secret por webhook para guardar e girar em troca de isolar vazamentos | TRANSCRICAO | [09:21] Sofia; [09:22] Diego |
| ADR-005-ABERTO-01 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Questão em aberto | `X-Timestamp` fora da assinatura (ver RFC-QA-02) | TRANSCRICAO | [09:44] Diego; [09:22] Sofia |
| ADR-005-ABERTO-02 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Questão em aberto | Troca imediata em caso de vazamento (ver RFC-QA-02) | TRANSCRICAO | [09:21] Sofia; [09:22] Diego |
| ADR-005-ABERTO-03 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Questão em aberto | Com qual secret assinar durante a rotação (ver FDD-PREM-14) | TRANSCRICAO | [09:21] Sofia |
| ADR-005-ABERTO-04 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Questão em aberto | Como guardar a secret (ver FDD-PREM-13) | TRANSCRICAO | [09:21] Bruno |
| ADR-005-ABERTO-05 | docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md | Questão em aberto | Log não esconde a secret (ver FDD-DEP-06) | CODIGO | src/shared/logger/index.ts |
| ADR-006 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Decisão | Reuso dos padrões do projeto, com prefixo `WEBHOOK_` nos códigos de erro | TRANSCRICAO | [09:30] Larissa; [09:29] Larissa; [09:41] Bruno; [09:41] Diego; [09:51] Larissa |
| ADR-006-ALT-01 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Alternativa descartada | Estrutura e bibliotecas próprias para webhooks (inferido, não discutida) | CODIGO | src/modules/customers/customer.service.ts; src/shared/errors/app-error.ts |
| ADR-006-ALT-02 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Alternativa descartada | Passar o repository de webhooks para o service de pedidos | TRANSCRICAO | [09:41] Bruno; [09:41] Diego |
| ADR-006-CONS-01 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência positiva | Quem conhece um módulo entende o de webhooks | TRANSCRICAO | [09:27] Bruno; [09:30] Larissa |
| ADR-006-CONS-02 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência positiva | Autenticação, validação e formato de erro iguais aos do resto da API | TRANSCRICAO | [09:30] Larissa; [09:32] Larissa |
| ADR-006-CONS-03 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência positiva | Nenhuma dependência nova para log, validação ou erro | TRANSCRICAO | [09:29] Bruno; [09:30] Larissa |
| ADR-006-CONS-04 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência negativa | Módulo herda os limites do que reaproveita | CODIGO | src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts; src/middlewares/error.middleware.ts; src/shared/errors/http-errors.ts; src/middlewares/validate.middleware.ts |
| ADR-006-CONS-05 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência negativa | Corrigir o código compartilhado afeta os outros módulos (inferido) | CODIGO | src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts; src/middlewares/error.middleware.ts |
| ADR-006-CONS-06 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Consequência negativa | Função de webhooks chamada sem passar pelo construtor (inferido) | TRANSCRICAO | [09:41] Bruno; [09:41] Diego |
| ADR-006-TRADE-01 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Trade-off | Limites do código compartilhado em troca de consistência | CODIGO | src/shared/logger/index.ts; src/middlewares/error.middleware.ts; src/modules/auth/auth.schemas.ts |
| ADR-006-ABERTO-01 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Questão em aberto | Correções no código compartilhado entram na feature ou antes dela (ver FDD-DEP-06, FDD-DEP-07 e FDD-RISCO-09) | CODIGO | src/middlewares/error.middleware.ts; src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts |
| ADR-006-ABERTO-02 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Questão em aberto | Código de erro para URL sem https (ver FDD-ERRO-02) | TRANSCRICAO | [09:23] Sofia; [09:28] Bruno |
| ADR-006-ABERTO-03 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Questão em aberto | Erros de formato sem o prefixo `WEBHOOK_` (ver FDD-PREM-19) | TRANSCRICAO | [09:29] Larissa |
| ADR-006-ABERTO-04 | docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md | Questão em aberto | Quem gerencia webhook de qual cliente (ver RFC-QA-01) | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| ADR-007 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Decisão | Payload montado e gravado na outbox no momento da mudança de status | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno |
| ADR-007-ALT-01 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Alternativa descartada | Guardar só o identificador e montar o payload na entrega | TRANSCRICAO | [09:51] Bruno; [09:52] Larissa |
| ADR-007-CONS-01 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Consequência positiva | Todas as tentativas levam o mesmo conteúdo | TRANSCRICAO | [09:52] Larissa |
| ADR-007-CONS-02 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Consequência positiva | Worker não consulta as tabelas de pedido (inferido) | TRANSCRICAO | [09:52] Larissa |
| ADR-007-CONS-03 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Consequência negativa | Outbox ocupa mais espaço, com cópia de dados do pedido (inferido) | TRANSCRICAO | [09:51] Bruno; [09:52] Larissa |
| ADR-007-CONS-04 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Consequência negativa | Entregas pendentes mantêm o formato antigo do payload (inferido) | TRANSCRICAO | [09:52] Larissa |
| ADR-007-CONS-05 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Consequência negativa | Cliente pode receber dados já superados (inferido) | TRANSCRICAO | [09:52] Larissa |
| ADR-007-TRADE-01 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Trade-off | Dados do pedido duplicados em troca de um evento fiel ao momento | TRANSCRICAO | [09:52] Larissa; [09:52] Diego |
| ADR-007-ABERTO-01 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Questão em aberto | Payload acima de 64 KB pode impedir a mudança de status (ver FDD-PREM-08) | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| ADR-007-ABERTO-02 | docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md | Questão em aberto | Pedido apagado com entrega pendente (ver FDD-PREM-04) | CODIGO | prisma/schema.prisma; src/modules/orders/order.service.ts |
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
| RFC-RISCO-03 | docs/RFC.md | Risco | Log não esconde a secret e cadastro público aceita `ADMIN` | CODIGO | src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| RFC-RISCO-04 | docs/RFC.md | Risco | Três sprints podem não caber no prazo da Atlas | TRANSCRICAO | [09:45] Marcos; [09:46] Larissa; [09:46] Sofia |
| FDD-OBJ-01 | docs/FDD.md | Objetivo | Primeira tentativa em menos de 10 segundos | TRANSCRICAO | [09:02] Marcos; [09:10] Marcos |
| FDD-OBJ-02 | docs/FDD.md | Objetivo | Status e evento gravados juntos, ou nenhum dos dois | TRANSCRICAO | [09:40] Bruno; [09:06] Diego |
| FDD-OBJ-03 | docs/FDD.md | Objetivo | Entregar ao menos uma vez ou guardar na DLQ | TRANSCRICAO | [09:24] Diego; [09:26] Larissa; [09:18] Diego |
| FDD-OBJ-04 | docs/FDD.md | Objetivo | Cliente confirma origem e integridade | TRANSCRICAO | [09:19] Sofia |
| FDD-OBJ-05 | docs/FDD.md | Objetivo | Entregas independentes da API | TRANSCRICAO | [09:11] Diego |
| FDD-EXC-01 | docs/FDD.md | Fora de escopo | Aviso por e-mail ao cliente | TRANSCRICAO | [09:37] Larissa |
| FDD-EXC-02 | docs/FDD.md | Fora de escopo | Painel visual | TRANSCRICAO | [09:40] Larissa |
| FDD-EXC-03 | docs/FDD.md | Fora de escopo | Limite de chamadas por cliente, a observar | TRANSCRICAO | [09:39] Diego; [09:39] Larissa |
| FDD-EXC-04 | docs/FDD.md | Fora de escopo | Arquivamento das linhas entregues | TRANSCRICAO | [09:08] Diego |
| FDD-EXC-05 | docs/FDD.md | Fora de escopo | Vários workers em paralelo | TRANSCRICAO | [09:12] Diego; [09:13] Diego |
| FDD-EXC-06 | docs/FDD.md | Fora de escopo | Receber webhooks dos clientes | TRANSCRICAO | [09:02] Marcos |
| FDD-FLUXO-01 | docs/FDD.md | Fluxo | Criação do evento na outbox, na transação do pedido | TRANSCRICAO | [09:06] Diego; [09:34] Bruno; [09:40] Bruno; [09:52] Larissa |
| FDD-FLUXO-02 | docs/FDD.md | Fluxo | Busca, reserva e entrega pelo worker | TRANSCRICAO | [09:09] Diego; [09:08] Diego; [09:11] Diego |
| FDD-FLUXO-03 | docs/FDD.md | Fluxo | Retentativas com backoff | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:42] Diego; [09:48] Larissa |
| FDD-FLUXO-04 | docs/FDD.md | Fluxo | DLQ e reprocessamento por `ADMIN` | TRANSCRICAO | [09:18] Diego; [09:35] Diego; [09:36] Sofia |
| FDD-FLUXO-05 | docs/FDD.md | Fluxo | Ciclo de vida do webhook e rotação da secret | TRANSCRICAO | [09:21] Sofia; [09:31] Marcos; [09:33] Bruno |
| FDD-DADO-01 | docs/FDD.md | Modelo de dados | Tabela `webhooks` | TRANSCRICAO | [09:21] Bruno; [09:21] Sofia |
| FDD-DADO-02 | docs/FDD.md | Modelo de dados | Tabela `webhook_outbox` | TRANSCRICAO | [09:06] Diego; [09:08] Diego; [09:51] Larissa; [09:52] Larissa |
| FDD-DADO-03 | docs/FDD.md | Proposta | Tabela com as tentativas de cada entrega | TRANSCRICAO | [09:34] Marcos |
| FDD-DADO-04 | docs/FDD.md | Modelo de dados | Tabela `webhook_dead_letter` | TRANSCRICAO | [09:18] Diego |
| FDD-CONTRATO-01 | docs/FDD.md | Contrato | Cadastrar webhook | TRANSCRICAO | [09:31] Marcos; [09:32] Larissa; [09:37] Sofia |
| FDD-CONTRATO-02 | docs/FDD.md | Contrato | Listar webhooks de um cliente | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-03 | docs/FDD.md | Contrato | Editar webhook | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-04 | docs/FDD.md | Contrato | Remover webhook | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-05 | docs/FDD.md | Contrato | Rotacionar a secret | TRANSCRICAO | [09:21] Sofia |
| FDD-CONTRATO-06 | docs/FDD.md | Contrato | Histórico das 100 entregas mais recentes | TRANSCRICAO | [09:34] Marcos |
| FDD-CONTRATO-07 | docs/FDD.md | Proposta | Listar a DLQ | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-CONTRATO-08 | docs/FDD.md | Contrato | Reprocessar um item da DLQ | TRANSCRICAO | [09:35] Diego; [09:36] Larissa; [09:36] Sofia |
| FDD-CONTRATO-09 | docs/FDD.md | Contrato | Entrega enviada ao cliente, com payload e headers | TRANSCRICAO | [09:43] Diego; [09:44] Diego; [09:44] Sofia; [09:22] Sofia; [09:26] Larissa |
| FDD-CONTRATO-10 | docs/FDD.md | Contrato | Função que grava o evento recebendo a transação | TRANSCRICAO | [09:41] Bruno; [09:41] Diego |
| FDD-ERRO-01 | docs/FDD.md | Erro | `WEBHOOK_NOT_FOUND` | TRANSCRICAO | [09:28] Bruno |
| FDD-ERRO-02 | docs/FDD.md | Erro | `WEBHOOK_INVALID_URL` | TRANSCRICAO | [09:28] Bruno; [09:23] Sofia |
| FDD-ERRO-03 | docs/FDD.md | Erro | `WEBHOOK_SECRET_REQUIRED`, lido como erro interno do worker (ver FDD-PREM-16) | TRANSCRICAO | [09:28] Bruno; [09:31] Marcos |
| FDD-ERRO-04 | docs/FDD.md | Proposta | `WEBHOOK_DEAD_LETTER_NOT_FOUND` | TRANSCRICAO | [09:35] Diego; [09:29] Larissa |
| FDD-ERRO-05 | docs/FDD.md | Proposta | `WEBHOOK_ALREADY_REPLAYED` | TRANSCRICAO | [09:18] Diego; [09:29] Larissa |
| FDD-ERRO-06 | docs/FDD.md | Proposta | `WEBHOOK_INACTIVE` | TRANSCRICAO | [09:21] Bruno; [09:29] Larissa |
| FDD-ERRO-07 | docs/FDD.md | Proposta | `WEBHOOK_PAYLOAD_TOO_LARGE` | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| FDD-ERRO-08 | docs/FDD.md | Proposta | `WEBHOOK_DELIVERY_TIMEOUT` | TRANSCRICAO | [09:42] Diego |
| FDD-ERRO-09 | docs/FDD.md | Proposta | `WEBHOOK_DELIVERY_FAILED` | TRANSCRICAO | [09:15] Diego; [09:29] Larissa |
| FDD-ERRO-10 | docs/FDD.md | Proposta | `WEBHOOK_URL_NOT_ALLOWED`, para endereço da rede interna | TRANSCRICAO | [09:23] Sofia |
| FDD-ERRO-11 | docs/FDD.md | Erro | `VALIDATION_ERROR`, já existente | CODIGO | src/middlewares/validate.middleware.ts; src/shared/errors/http-errors.ts |
| FDD-ERRO-12 | docs/FDD.md | Erro | `UNAUTHORIZED`, já existente | CODIGO | src/middlewares/auth.middleware.ts; src/shared/errors/http-errors.ts |
| FDD-ERRO-13 | docs/FDD.md | Erro | `FORBIDDEN` nas rotas de administração | TRANSCRICAO | [09:36] Larissa |
| FDD-ERRO-14 | docs/FDD.md | Erro | `NOT_FOUND` para cliente inexistente | CODIGO | src/modules/orders/order.service.ts |
| FDD-ERRO-15 | docs/FDD.md | Proposta | `INVALID_STATUS_TRANSITION` em mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| FDD-ERRO-16 | docs/FDD.md | Erro | Mudança de status desfeita quando a outbox falha, com `INTERNAL_SERVER_ERROR` | TRANSCRICAO | [09:40] Bruno |
| FDD-ERRO-17 | docs/FDD.md | Proposta | `WEBHOOK_ROTATION_IN_PROGRESS` | TRANSCRICAO | [09:21] Sofia; [09:29] Larissa |
| FDD-ERRO-18 | docs/FDD.md | Proposta | `WEBHOOK_ATTEMPT_INTERRUPTED` | TRANSCRICAO | [09:08] Diego; [09:29] Larissa |
| FDD-RES-01 | docs/FDD.md | Resiliência | Timeout de 10 segundos | TRANSCRICAO | [09:42] Diego |
| FDD-RES-02 | docs/FDD.md | Resiliência | Até 5 retentativas, com 1m, 5m, 30m, 2h e 12h | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:48] Larissa |
| FDD-RES-03 | docs/FDD.md | Resiliência | DLQ e reprocessamento manual | TRANSCRICAO | [09:18] Diego |
| FDD-RES-04 | docs/FDD.md | Proposta | Entregas em paralelo, com limite por webhook | TRANSCRICAO | [09:12] Diego; [09:42] Diego; [09:02] Marcos |
| FDD-RES-05 | docs/FDD.md | Proposta | Reserva com prazo, e tentativa interrompida como falha | TRANSCRICAO | [09:08] Diego; [09:42] Diego |
| FDD-RES-06 | docs/FDD.md | Invariante | Nenhum status muda sem o evento pedido | TRANSCRICAO | [09:40] Bruno; [09:06] Diego |
| FDD-RES-07 | docs/FDD.md | Proposta | Nenhuma transação aberta durante a chamada ao cliente | TRANSCRICAO | [09:04] Bruno |
| FDD-RES-08 | docs/FDD.md | Proposta | A secret nunca aparece em log, listagem ou erro | TRANSCRICAO | [09:21] Sofia; [09:22] Diego |
| FDD-OBS-01 | docs/FDD.md | Proposta | Métrica do atraso até a primeira tentativa | TRANSCRICAO | [09:02] Marcos |
| FDD-OBS-02 | docs/FDD.md | Proposta | Métrica de tentativas por resultado | TRANSCRICAO | [09:34] Marcos |
| FDD-OBS-03 | docs/FDD.md | Proposta | Métrica da duração das tentativas | TRANSCRICAO | [09:34] Marcos; [09:42] Diego |
| FDD-OBS-04 | docs/FDD.md | Proposta | Métrica de pendências na outbox | TRANSCRICAO | [09:07] Bruno |
| FDD-OBS-05 | docs/FDD.md | Proposta | Métrica de itens abertos na DLQ | TRANSCRICAO | [09:18] Diego |
| FDD-OBS-06 | docs/FDD.md | Proposta | Log do evento gravado | TRANSCRICAO | [09:29] Bruno |
| FDD-OBS-07 | docs/FDD.md | Proposta | Log de cada tentativa | TRANSCRICAO | [09:29] Bruno; [09:34] Marcos |
| FDD-OBS-08 | docs/FDD.md | Proposta | Log da ida para a DLQ | TRANSCRICAO | [09:18] Diego |
| FDD-OBS-09 | docs/FDD.md | Observabilidade | Log de quem reprocessou | TRANSCRICAO | [09:36] Sofia |
| FDD-OBS-10 | docs/FDD.md | Proposta | Log periódico do worker | TRANSCRICAO | [09:11] Diego |
| FDD-OBS-11 | docs/FDD.md | Proposta | Rastreamento pelo `eventId` e pelo `orderId` | CODIGO | src/middlewares/request-logger.middleware.ts |
| FDD-OBS-12 | docs/FDD.md | Proposta | Alerta de entrega atrasada | TRANSCRICAO | [09:02] Marcos |
| FDD-OBS-13 | docs/FDD.md | Proposta | Alerta de item novo na DLQ ou secret ilegível | TRANSCRICAO | [09:18] Diego; [09:28] Bruno |
| FDD-OBS-14 | docs/FDD.md | Proposta | Alerta de worker parado | TRANSCRICAO | [09:11] Diego |
| FDD-DEP-01 | docs/FDD.md | Dependência | Node.js 20 ou superior | CODIGO | package.json |
| FDD-DEP-02 | docs/FDD.md | Dependência | MySQL 8.0 | CODIGO | docker-compose.yml |
| FDD-DEP-03 | docs/FDD.md | Dependência | Prisma 5.22.0, com instância própria no worker | CODIGO | package.json; src/config/database.ts |
| FDD-DEP-04 | docs/FDD.md | Dependência | Express, Zod, jsonwebtoken e Pino, sem mudança de versão | CODIGO | package.json |
| FDD-DEP-05 | docs/FDD.md | Dependência | Corrigir as mudanças simultâneas em `changeStatus` | CODIGO | src/modules/orders/order.service.ts |
| FDD-DEP-06 | docs/FDD.md | Dependência | Esconder a secret e a assinatura no log | CODIGO | src/shared/logger/index.ts |
| FDD-DEP-07 | docs/FDD.md | Dependência | Impedir o cadastro público de `ADMIN` e revisar os que já existem | CODIGO | src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| FDD-DEP-08 | docs/FDD.md | Compatibilidade | Respostas novas na mudança de status, no cadastro de usuário e na exclusão de cliente | CODIGO | src/modules/orders/order.service.ts; src/modules/orders/order.routes.ts; src/modules/auth/auth.schemas.ts; src/modules/customers/customer.service.ts |
| FDD-DEP-09 | docs/FDD.md | Compatibilidade | Cliente com webhook não pode ser apagado | CODIGO | prisma/schema.prisma; src/modules/customers/customer.service.ts |
| FDD-DEP-10 | docs/FDD.md | Proposta | Ordem de implantação | TRANSCRICAO | [09:11] Diego; [09:28] Bruno |
| FDD-CFG-01 | docs/FDD.md | Configuração | Polling de 2 segundos | TRANSCRICAO | [09:10] Larissa |
| FDD-CFG-02 | docs/FDD.md | Configuração | Timeout de 10 segundos | TRANSCRICAO | [09:42] Diego |
| FDD-CFG-03 | docs/FDD.md | Proposta | Chave para cifrar as secrets | TRANSCRICAO | [09:21] Bruno |
| FDD-CFG-04 | docs/FDD.md | Proposta | Tamanho do lote | TRANSCRICAO | [09:08] Diego |
| FDD-CFG-05 | docs/FDD.md | Proposta | Entregas simultâneas no worker | TRANSCRICAO | [09:42] Diego; [09:02] Marcos |
| FDD-CFG-06 | docs/FDD.md | Proposta | Entregas simultâneas por webhook | TRANSCRICAO | [09:42] Diego; [09:38] Diego |
| FDD-ACEITE-01 | docs/FDD.md | Critério de aceite | Mudança de status grava a entrega | TRANSCRICAO | [09:06] Diego; [09:43] Diego |
| FDD-ACEITE-02 | docs/FDD.md | Critério de aceite | Status não pedido não grava nada | TRANSCRICAO | [09:34] Bruno |
| FDD-ACEITE-03 | docs/FDD.md | Critério de aceite | Falha na outbox desfaz a mudança | TRANSCRICAO | [09:40] Bruno |
| FDD-ACEITE-04 | docs/FDD.md | Critério de aceite | Mudanças simultâneas geram um só evento (proposta) | CODIGO | src/modules/orders/order.service.ts |
| FDD-ACEITE-05 | docs/FDD.md | Critério de aceite | Primeira tentativa em menos de 10 segundos, mesmo com cliente parado (proposta) | TRANSCRICAO | [09:02] Marcos; [09:42] Diego; [09:12] Diego |
| FDD-ACEITE-06 | docs/FDD.md | Critério de aceite | Reiniciar a API não interrompe entregas | TRANSCRICAO | [09:11] Diego |
| FDD-ACEITE-07 | docs/FDD.md | Critério de aceite | Tentativas, esperas e ida para a DLQ | TRANSCRICAO | [09:17] Larissa; [09:17] Diego; [09:18] Diego; [09:48] Larissa |
| FDD-ACEITE-08 | docs/FDD.md | Critério de aceite | Timeout conta como falha | TRANSCRICAO | [09:42] Diego |
| FDD-ACEITE-09 | docs/FDD.md | Critério de aceite | Queda do worker conta como falha e não perde a entrega (proposta) | TRANSCRICAO | [09:24] Diego; [09:25] Diego |
| FDD-ACEITE-10 | docs/FDD.md | Critério de aceite | Assinatura confere com o corpo | TRANSCRICAO | [09:22] Sofia |
| FDD-ACEITE-11 | docs/FDD.md | Critério de aceite | Duas secrets válidas por 24 horas | TRANSCRICAO | [09:21] Sofia |
| FDD-ACEITE-12 | docs/FDD.md | Critério de aceite | URL sem https é recusada (proposta) | TRANSCRICAO | [09:23] Sofia |
| FDD-ACEITE-13 | docs/FDD.md | Critério de aceite | Só `ADMIN` acessa a DLQ (proposta) | TRANSCRICAO | [09:36] Sofia; [09:36] Larissa |
| FDD-ACEITE-14 | docs/FDD.md | Critério de aceite | Reprocessamento registra quem pediu e só vale uma vez (proposta) | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-ACEITE-15 | docs/FDD.md | Critério de aceite | A secret só aparece no cadastro e na rotação (proposta) | TRANSCRICAO | [09:31] Marcos; [09:21] Sofia |
| FDD-ACEITE-16 | docs/FDD.md | Critério de aceite | Dois webhooks recebem entregas independentes (proposta) | TRANSCRICAO | [09:44] Sofia; [09:25] Diego |
| FDD-ACEITE-17 | docs/FDD.md | Critério de aceite | Endereço da rede interna é recusado (proposta) | TRANSCRICAO | [09:23] Sofia |
| FDD-ACEITE-18 | docs/FDD.md | Critério de aceite | Histórico com no máximo 100 entregas (proposta) | TRANSCRICAO | [09:34] Marcos |
| FDD-ACEITE-19 | docs/FDD.md | Critério de aceite | Payload grande vai para a DLQ sem impedir o status (proposta) | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| FDD-ACEITE-20 | docs/FDD.md | Critério de aceite | Desativar ou remover cancela pendências e mantém o histórico (proposta) | TRANSCRICAO | [09:21] Bruno; [09:33] Bruno |
| FDD-ACEITE-21 | docs/FDD.md | Critério de aceite | Mudanças seguidas do mesmo pedido chegam na ordem | TRANSCRICAO | [09:12] Larissa; [09:12] Diego; [09:13] Larissa |
| FDD-ACEITE-22 | docs/FDD.md | Critério de aceite | Cadastro público de usuário recusa `ADMIN` (proposta) | CODIGO | src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| FDD-ACEITE-23 | docs/FDD.md | Critério de aceite | Rotações simultâneas não encurtam as 24 horas (proposta) | TRANSCRICAO | [09:21] Sofia |
| FDD-RISCO-01 | docs/FDD.md | Risco | Alguém mexe no webhook de outra empresa | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| FDD-RISCO-02 | docs/FDD.md | Risco | Eventos duplicados por mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| FDD-RISCO-03 | docs/FDD.md | Risco | Secret no log | CODIGO | src/shared/logger/index.ts |
| FDD-RISCO-04 | docs/FDD.md | Risco | Cadastro público de `ADMIN` | CODIGO | src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| FDD-RISCO-05 | docs/FDD.md | Risco | Webhook que aponta para a rede interna | TRANSCRICAO | [09:23] Sofia |
| FDD-RISCO-06 | docs/FDD.md | Risco | Clientes lentos ou parados atrasam entregas | TRANSCRICAO | [09:42] Diego; [09:12] Diego; [09:38] Diego |
| FDD-RISCO-07 | docs/FDD.md | Risco | Worker parado sem ninguém perceber | TRANSCRICAO | [09:11] Diego; [09:12] Diego |
| FDD-RISCO-08 | docs/FDD.md | Risco | Transação de `changeStatus` mais longa | TRANSCRICAO | [09:04] Bruno; [09:40] Bruno |
| FDD-RISCO-09 | docs/FDD.md | Risco | Valor duplicado quebra o middleware de erro | CODIGO | src/middlewares/error.middleware.ts |
| FDD-RISCO-10 | docs/FDD.md | Risco | Outbox e histórico crescem sem limite | TRANSCRICAO | [09:07] Bruno; [09:08] Diego |
| FDD-RISCO-11 | docs/FDD.md | Risco | Três sprints podem não bastar | TRANSCRICAO | [09:45] Marcos; [09:46] Larissa; [09:46] Sofia; [09:00] Marcos |
| FDD-INT-01 | docs/FDD.md | Integração | `changeStatus` grava o evento | TRANSCRICAO | [09:40] Bruno; [09:41] Bruno |
| FDD-INT-02 | docs/FDD.md | Integração | Lista de status usa o enum existente | CODIGO | src/modules/orders/order.status.ts |
| FDD-INT-03 | docs/FDD.md | Integração | Reuso das classes de erro | TRANSCRICAO | [09:28] Bruno; [09:30] Larissa |
| FDD-INT-04 | docs/FDD.md | Integração | Reuso do middleware de erro | TRANSCRICAO | [09:29] Bruno |
| FDD-INT-05 | docs/FDD.md | Integração | Validação com Zod | TRANSCRICAO | [09:23] Sofia; [09:30] Larissa |
| FDD-INT-06 | docs/FDD.md | Integração | Reuso de `authenticate` e `requireRole` | TRANSCRICAO | [09:36] Larissa |
| FDD-INT-07 | docs/FDD.md | Integração | Cadastro público de usuário | CODIGO | src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| FDD-INT-08 | docs/FDD.md | Integração | Reuso do logger, com mais campos escondidos | CODIGO | src/shared/logger/index.ts |
| FDD-INT-09 | docs/FDD.md | Integração | Variáveis de ambiente novas | CODIGO | src/config/env.ts |
| FDD-INT-10 | docs/FDD.md | Integração | Modelo para o ponto de entrada do worker | TRANSCRICAO | [09:11] Larissa |
| FDD-INT-11 | docs/FDD.md | Integração | Instância própria do Prisma no worker | TRANSCRICAO | [09:30] Bruno |
| FDD-INT-12 | docs/FDD.md | Integração | Montagem do módulo e registro das rotas | CODIGO | src/app.ts; src/routes/index.ts |
| FDD-INT-13 | docs/FDD.md | Integração | Quatro tabelas novas e migração | CODIGO | prisma/schema.prisma |
| FDD-INT-14 | docs/FDD.md | Integração | Limpeza das tabelas novas nos testes | CODIGO | tests/setup.ts; tests/helpers/factories.ts |
| FDD-INT-15 | docs/FDD.md | Integração | Limpeza das tabelas novas no seed | CODIGO | prisma/seed.ts |
| FDD-ABERTO-01 | docs/FDD.md | Questão em aberto | Quem cadastra webhook para qual cliente | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| FDD-ABERTO-02 | docs/FDD.md | Questão em aberto | O que a assinatura cobre e secret vazada | TRANSCRICAO | [09:22] Sofia; [09:44] Diego; [09:21] Sofia |
| FDD-ABERTO-03 | docs/FDD.md | Questão em aberto | Como evitar eventos duplicados em mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| FDD-ABERTO-04 | docs/FDD.md | Questão em aberto | Ordem durante as retentativas | TRANSCRICAO | [09:12] Diego; [09:13] Larissa |
| FDD-ABERTO-05 | docs/FDD.md | Questão em aberto | Limite de chamadas por minuto | TRANSCRICAO | [09:38] Diego; [09:39] Larissa |
| FDD-ABERTO-06 | docs/FDD.md | Questão em aberto | 5 ou 6 tentativas ao todo | TRANSCRICAO | [09:48] Larissa; [09:17] Diego |
| FDD-ABERTO-07 | docs/FDD.md | Questão em aberto | O que fazer com um webhook que nunca responde | TRANSCRICAO | [09:42] Diego; [09:37] Marcos |
| FDD-PREM-01 | docs/FDD.md | Proposta | Uma entrega por webhook, com o mesmo identificador | TRANSCRICAO | [09:44] Sofia; [09:34] Bruno; [09:25] Diego |
| FDD-PREM-02 | docs/FDD.md | Proposta | Cadastro recusa `PENDING` | CODIGO | src/modules/orders/order.status.ts |
| FDD-PREM-03 | docs/FDD.md | Proposta | Desativar cancela pendências e mantém o histórico | TRANSCRICAO | [09:21] Bruno; [09:33] Bruno |
| FDD-PREM-04 | docs/FDD.md | Proposta | Entrega continua se o pedido for apagado | CODIGO | src/modules/orders/order.service.ts; prisma/schema.prisma |
| FDD-PREM-05 | docs/FDD.md | Proposta | Só 2xx é sucesso | TRANSCRICAO | [09:42] Diego |
| FDD-PREM-06 | docs/FDD.md | Proposta | Reserva de 30 segundos, e tentativa interrompida como falha | TRANSCRICAO | [09:08] Diego; [09:42] Diego |
| FDD-PREM-07 | docs/FDD.md | Proposta | Paralelismo de 10 no total e 2 por webhook | TRANSCRICAO | [09:12] Diego; [09:42] Diego; [09:02] Marcos |
| FDD-PREM-08 | docs/FDD.md | Proposta | Payload grande vai para a DLQ sem travar o status | TRANSCRICAO | [09:23] Sofia; [09:24] Larissa |
| FDD-PREM-09 | docs/FDD.md | Proposta | Endpoint para listar a DLQ | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-PREM-10 | docs/FDD.md | Proposta | Reprocessamento em ciclo novo, com o mesmo identificador e o item mantido | TRANSCRICAO | [09:18] Diego; [09:36] Sofia; [09:25] Diego |
| FDD-PREM-11 | docs/FDD.md | Proposta | Histórico conta entregas e corta a resposta em 1 KB | TRANSCRICAO | [09:34] Marcos |
| FDD-PREM-12 | docs/FDD.md | Proposta | Métricas a partir dos logs | TRANSCRICAO | [09:29] Bruno |
| FDD-PREM-13 | docs/FDD.md | Proposta | Secret cifrada, mostrada só no cadastro e na rotação | TRANSCRICAO | [09:21] Bruno; [09:31] Marcos |
| FDD-PREM-14 | docs/FDD.md | Proposta | Formato da assinatura e duas assinaturas na rotação | TRANSCRICAO | [09:21] Sofia; [09:20] Sofia |
| FDD-PREM-15 | docs/FDD.md | Proposta | Worker recusa a rede interna | TRANSCRICAO | [09:23] Sofia |
| FDD-PREM-16 | docs/FDD.md | Proposta | `WEBHOOK_SECRET_REQUIRED` como erro interno | TRANSCRICAO | [09:28] Bruno; [09:31] Marcos |
| FDD-PREM-17 | docs/FDD.md | Proposta | Cliente no corpo do cadastro e na query da listagem | TRANSCRICAO | [09:32] Larissa |
| FDD-PREM-18 | docs/FDD.md | Proposta | Nova rotação recusada enquanto a secret anterior vale | TRANSCRICAO | [09:21] Sofia |
| FDD-PREM-19 | docs/FDD.md | Proposta | Erros genéricos ficam sem o prefixo `WEBHOOK_` | TRANSCRICAO | [09:29] Larissa |
| FDD-PREM-20 | docs/FDD.md | Proposta | Nome da rota de rotação | TRANSCRICAO | [09:21] Sofia |
| FDD-PREM-21 | docs/FDD.md | Proposta | Entrega que falhou continua na outbox, com cópia na DLQ | TRANSCRICAO | [09:08] Diego; [09:18] Diego |
| FDD-PREM-22 | docs/FDD.md | Proposta | URL sem https recusada pelo service | TRANSCRICAO | [09:23] Sofia; [09:28] Bruno |
| PRD-PROB-01 | docs/PRD.md | Problema | Consultas repetidas deixam a integração lenta e cara | TRANSCRICAO | [09:00] Marcos |
| PRD-PROB-02 | docs/PRD.md | Problema | Risco de perder a Atlas para um concorrente | TRANSCRICAO | [09:00] Marcos |
| PRD-OBJ-01 | docs/PRD.md | Objetivo | Primeira tentativa em menos de 10 segundos | TRANSCRICAO | [09:02] Marcos |
| PRD-OBJ-02 | docs/PRD.md | Objetivo | Zero mudanças de status sem o evento pedido | TRANSCRICAO | [09:40] Bruno |
| PRD-OBJ-03 | docs/PRD.md | Objetivo | Os 3 clientes que pediram com webhook ativo | TRANSCRICAO | [09:00] Marcos |
| PRD-OUT-01 | docs/PRD.md | Fora de escopo | E-mail ao cliente quando o webhook falha | TRANSCRICAO | [09:37] Larissa; [09:37] Marcos |
| PRD-OUT-02 | docs/PRD.md | Fora de escopo | Painel visual para o cliente | TRANSCRICAO | [09:40] Larissa |
| PRD-OUT-03 | docs/PRD.md | Fora de escopo | Limite de chamadas por minuto, a observar | TRANSCRICAO | [09:39] Diego; [09:39] Larissa |
| PRD-OUT-04 | docs/PRD.md | Fora de escopo | Receber webhooks dos clientes | TRANSCRICAO | [09:02] Marcos |
| PRD-OUT-05 | docs/PRD.md | Fora de escopo | Arquivamento das entregas antigas | TRANSCRICAO | [09:08] Diego |
| PRD-OUT-06 | docs/PRD.md | Fora de escopo | Ordem garantida entre pedidos diferentes | TRANSCRICAO | [09:13] Larissa; [09:14] Marcos |
| PRD-FR-01 | docs/PRD.md | Requisito Funcional | Cadastrar webhook, com secret gerada pela plataforma | TRANSCRICAO | [09:31] Marcos; [09:32] Larissa; [09:23] Sofia |
| PRD-FR-02 | docs/PRD.md | Requisito Funcional | Listar webhooks de um cliente | TRANSCRICAO | [09:33] Bruno |
| PRD-FR-03 | docs/PRD.md | Requisito Funcional | Editar webhook | TRANSCRICAO | [09:33] Bruno; [09:21] Bruno |
| PRD-FR-04 | docs/PRD.md | Requisito Funcional | Remover webhook | TRANSCRICAO | [09:33] Bruno |
| PRD-FR-05 | docs/PRD.md | Requisito Funcional | Escolher quais status geram aviso | TRANSCRICAO | [09:33] Marcos; [09:34] Bruno |
| PRD-FR-06 | docs/PRD.md | Requisito Funcional | Avisar a mudança de status com os dados do momento | TRANSCRICAO | [09:00] Marcos; [09:43] Diego; [09:52] Larissa; [09:44] Sofia |
| PRD-FR-07 | docs/PRD.md | Requisito Funcional | Confirmar a origem do aviso pela assinatura | TRANSCRICAO | [09:19] Sofia; [09:20] Sofia |
| PRD-FR-08 | docs/PRD.md | Requisito Funcional | Trocar a secret com 24 horas de convivência | TRANSCRICAO | [09:21] Sofia |
| PRD-FR-09 | docs/PRD.md | Requisito Funcional | Reconhecer avisos repetidos pelo identificador | TRANSCRICAO | [09:25] Diego; [09:26] Larissa |
| PRD-FR-10 | docs/PRD.md | Requisito Funcional | Retentativas com intervalos crescentes | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:42] Diego; [09:48] Larissa |
| PRD-FR-11 | docs/PRD.md | Requisito Funcional | Guardar as falhas definitivas na DLQ | TRANSCRICAO | [09:18] Diego |
| PRD-FR-12 | docs/PRD.md | Requisito Funcional | Reprocessar uma falha, com registro de quem pediu | TRANSCRICAO | [09:18] Diego; [09:36] Sofia; [09:36] Larissa |
| PRD-FR-13 | docs/PRD.md | Requisito Funcional | Consultar as últimas 100 entregas | TRANSCRICAO | [09:34] Marcos |
| PRD-NFR-01 | docs/PRD.md | Requisito Não Funcional | Primeira tentativa em menos de 10 segundos | TRANSCRICAO | [09:02] Marcos |
| PRD-NFR-02 | docs/PRD.md | Requisito Não Funcional | 10 segundos para o cliente responder | TRANSCRICAO | [09:42] Diego |
| PRD-NFR-03 | docs/PRD.md | Requisito Não Funcional | Conteúdo de no máximo 64 KB | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| PRD-NFR-04 | docs/PRD.md | Requisito Não Funcional | Reiniciar a API não interrompe as entregas | TRANSCRICAO | [09:11] Diego |
| PRD-NFR-05 | docs/PRD.md | Requisito Não Funcional | Só endereços https | TRANSCRICAO | [09:23] Sofia |
| PRD-NFR-06 | docs/PRD.md | Requisito Não Funcional | Uma secret por webhook | TRANSCRICAO | [09:21] Sofia |
| PRD-NFR-07 | docs/PRD.md | Requisito Não Funcional | Autenticação para gerenciar e `ADMIN` para reprocessar | TRANSCRICAO | [09:37] Sofia; [09:36] Larissa |
| PRD-NFR-08 | docs/PRD.md | Requisito Não Funcional | Status e evento juntos, sem depender do cliente | TRANSCRICAO | [09:40] Bruno; [09:06] Diego; [09:04] Bruno |
| PRD-NFR-09 | docs/PRD.md | Requisito Não Funcional | Entrega pelo menos uma vez ou DLQ | TRANSCRICAO | [09:24] Diego; [09:26] Larissa; [09:18] Diego |
| PRD-NFR-10 | docs/PRD.md | Requisito Não Funcional | Ordem por pedido, com um só processo de entrega | TRANSCRICAO | [09:12] Diego; [09:13] Larissa |
| PRD-NFR-11 | docs/PRD.md | Requisito Não Funcional | Registro de quem reprocessou | TRANSCRICAO | [09:36] Sofia |
| PRD-NFR-12 | docs/PRD.md | Requisito Não Funcional | Banco e padrões existentes, sem infraestrutura nova | TRANSCRICAO | [09:07] Diego; [09:30] Larissa |
| PRD-DEC-01 | docs/PRD.md | Decisão | Registrar o evento no banco atual, junto com a mudança | TRANSCRICAO | [09:08] Larissa; [09:06] Diego; [09:07] Diego |
| PRD-DEC-02 | docs/PRD.md | Decisão | Processo separado que verifica a cada 2 segundos | TRANSCRICAO | [09:10] Larissa; [09:11] Diego; [09:13] Larissa |
| PRD-DEC-03 | docs/PRD.md | Decisão | Desistir depois de quase 15 horas e guardar a falha | TRANSCRICAO | [09:17] Larissa; [09:17] Diego; [09:15] Diego; [09:48] Larissa |
| PRD-DEC-04 | docs/PRD.md | Decisão | Aceitar repetição em vez de arriscar perder | TRANSCRICAO | [09:26] Larissa; [09:25] Diego |
| PRD-DEC-05 | docs/PRD.md | Decisão | Assinatura com uma secret por webhook | TRANSCRICAO | [09:22] Sofia; [09:21] Sofia |
| PRD-DEC-06 | docs/PRD.md | Decisão | Seguir os padrões do projeto | TRANSCRICAO | [09:30] Larissa |
| PRD-DEC-07 | docs/PRD.md | Decisão | Enviar os dados do momento da mudança | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno |
| PRD-DEP-01 | docs/PRD.md | Dependência | Revisão de segurança de pelo menos dois dias úteis | TRANSCRICAO | [09:46] Sofia; [09:49] Sofia |
| PRD-DEP-02 | docs/PRD.md | Dependência | Documentação no portal do desenvolvedor | TRANSCRICAO | [09:26] Marcos; [09:40] Marcos |
| PRD-DEP-03 | docs/PRD.md | Dependência | Revisão do desenho antes de codar | TRANSCRICAO | [09:50] Larissa |
| PRD-DEP-04 | docs/PRD.md | Dependência | Cliente expõe https, confere a assinatura e descarta repetições | TRANSCRICAO | [09:23] Sofia; [09:20] Sofia; [09:25] Diego |
| PRD-DEP-05 | docs/PRD.md | Dependência | A mudança de status passa a registrar o evento | TRANSCRICAO | [09:40] Bruno |
| PRD-DEP-06 | docs/PRD.md | Dependência | Corrigir três defeitos do código atual | CODIGO | src/modules/orders/order.service.ts; src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| PRD-RISK-01 | docs/PRD.md | Risco | Avisos de pedidos de outra empresa | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| PRD-RISK-02 | docs/PRD.md | Risco | Clientes que não respondem atrasam os outros | TRANSCRICAO | [09:42] Diego; [09:12] Diego |
| PRD-RISK-03 | docs/PRD.md | Risco | Prazo da Atlas | TRANSCRICAO | [09:45] Marcos; [09:46] Larissa; [09:46] Sofia; [09:00] Marcos; [09:47] Marcos |
| PRD-RISK-04 | docs/PRD.md | Risco | Log e cadastro de usuário não protegem como se espera | CODIGO | src/shared/logger/index.ts; src/modules/auth/auth.schemas.ts; src/modules/auth/auth.routes.ts |
| PRD-RISK-05 | docs/PRD.md | Risco | Mudanças simultâneas geram avisos duplicados | CODIGO | src/modules/orders/order.service.ts |
| PRD-RISK-06 | docs/PRD.md | Risco | Cliente não descarta repetições | TRANSCRICAO | [09:25] Sofia; [09:26] Marcos |
| PRD-RISK-07 | docs/PRD.md | Risco | Cliente não sabe que o webhook parou | TRANSCRICAO | [09:37] Marcos; [09:37] Larissa |
| PRD-RISK-08 | docs/PRD.md | Risco | Webhook que aponta para a rede interna | TRANSCRICAO | [09:23] Sofia |
| PRD-AC-01 | docs/PRD.md | Critério de aceite | Cadastro devolve a secret e recusa http | TRANSCRICAO | [09:31] Marcos; [09:23] Sofia |
| PRD-AC-02 | docs/PRD.md | Critério de aceite | Listagem só do cliente informado, sem secret | TRANSCRICAO | [09:33] Bruno; [09:31] Marcos |
| PRD-AC-03 | docs/PRD.md | Critério de aceite | Edição vale para as mudanças seguintes, e http é recusado | TRANSCRICAO | [09:33] Bruno; [09:33] Marcos; [09:23] Sofia; [09:21] Bruno |
| PRD-AC-04 | docs/PRD.md | Critério de aceite | Webhook removido não recebe avisos | TRANSCRICAO | [09:33] Bruno |
| PRD-AC-05 | docs/PRD.md | Critério de aceite | Status fora da lista não gera aviso | TRANSCRICAO | [09:33] Marcos |
| PRD-AC-06 | docs/PRD.md | Critério de aceite | Primeira tentativa em menos de 10 segundos, mesmo com clientes parados | TRANSCRICAO | [09:02] Marcos; [09:42] Diego; [09:12] Diego |
| PRD-AC-07 | docs/PRD.md | Critério de aceite | Aviso com os dados do momento, o cadastro que o recebeu e sem itens | TRANSCRICAO | [09:43] Diego; [09:52] Larissa; [09:44] Sofia |
| PRD-AC-08 | docs/PRD.md | Critério de aceite | Assinatura confere e acusa alteração | TRANSCRICAO | [09:19] Sofia; [09:22] Sofia |
| PRD-AC-09 | docs/PRD.md | Critério de aceite | Duas secrets válidas por 24 horas | TRANSCRICAO | [09:21] Sofia |
| PRD-AC-10 | docs/PRD.md | Critério de aceite | Mesmo identificador em todas as tentativas | TRANSCRICAO | [09:25] Diego |
| PRD-AC-11 | docs/PRD.md | Critério de aceite | Retentativas nos cinco intervalos e DLQ no fim | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| PRD-AC-12 | docs/PRD.md | Critério de aceite | Só `ADMIN` reprocessa, com registro, e gerenciar exige autenticação | TRANSCRICAO | [09:36] Sofia; [09:36] Larissa; [09:32] Larissa |
| PRD-AC-13 | docs/PRD.md | Critério de aceite | Histórico com até 100 entregas | TRANSCRICAO | [09:34] Marcos |
| PRD-AC-14 | docs/PRD.md | Critério de aceite | Falha no registro desfaz a mudança, e cliente fora do ar não | TRANSCRICAO | [09:40] Bruno; [09:04] Bruno |
| PRD-AC-15 | docs/PRD.md | Critério de aceite | Sem resposta em 10 segundos conta como falha | TRANSCRICAO | [09:42] Diego |
| PRD-AC-16 | docs/PRD.md | Critério de aceite | Conteúdo acima de 64 KB não é enviado | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| PRD-AC-17 | docs/PRD.md | Critério de aceite | Reiniciar a API não interrompe entregas | TRANSCRICAO | [09:11] Diego |
| PRD-TEST-01 | docs/PRD.md | Teste | Testes de ponta a ponta | TRANSCRICAO | [09:46] Larissa |
| PRD-TEST-02 | docs/PRD.md | Teste | Testes de integração da API | CODIGO | tests/orders.test.ts; package.json |
| PRD-TEST-03 | docs/PRD.md | Teste | Testes de falha do cliente | TRANSCRICAO | [09:42] Diego; [09:15] Diego |
| PRD-TEST-04 | docs/PRD.md | Teste | Testes de mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| PRD-TEST-05 | docs/PRD.md | Teste | Revisão de segurança antes do lançamento | TRANSCRICAO | [09:46] Sofia |
