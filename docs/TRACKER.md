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
| FDD-FLUXO-03 | docs/FDD.md | Fluxo | Retentativas com backoff | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:42] Diego |
| FDD-FLUXO-04 | docs/FDD.md | Fluxo | DLQ e reprocessamento por `ADMIN` | TRANSCRICAO | [09:18] Diego; [09:35] Diego; [09:36] Sofia |
| FDD-FLUXO-05 | docs/FDD.md | Fluxo | Ciclo de vida do webhook e rotação da secret | TRANSCRICAO | [09:21] Sofia; [09:31] Marcos; [09:33] Bruno |
| FDD-DADO-01 | docs/FDD.md | Modelo de dados | Tabela `webhooks` | TRANSCRICAO | [09:21] Bruno; [09:21] Sofia |
| FDD-DADO-02 | docs/FDD.md | Modelo de dados | Tabela `webhook_outbox` | TRANSCRICAO | [09:06] Diego; [09:08] Diego; [09:51] Larissa; [09:52] Larissa |
| FDD-DADO-03 | docs/FDD.md | Modelo de dados | Tabela com as tentativas de cada entrega | TRANSCRICAO | [09:34] Marcos |
| FDD-DADO-04 | docs/FDD.md | Modelo de dados | Tabela `webhook_dead_letter` | TRANSCRICAO | [09:18] Diego |
| FDD-CONTRATO-01 | docs/FDD.md | Contrato | Cadastrar webhook | TRANSCRICAO | [09:31] Marcos; [09:32] Larissa; [09:37] Sofia |
| FDD-CONTRATO-02 | docs/FDD.md | Contrato | Listar webhooks de um cliente | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-03 | docs/FDD.md | Contrato | Editar webhook | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-04 | docs/FDD.md | Contrato | Remover webhook | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-05 | docs/FDD.md | Contrato | Rotacionar a secret | TRANSCRICAO | [09:21] Sofia |
| FDD-CONTRATO-06 | docs/FDD.md | Contrato | Histórico das 100 entregas mais recentes | TRANSCRICAO | [09:34] Marcos |
| FDD-CONTRATO-07 | docs/FDD.md | Proposta | Listar a DLQ | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-CONTRATO-08 | docs/FDD.md | Contrato | Reprocessar um item da DLQ | TRANSCRICAO | [09:35] Diego; [09:36] Larissa |
| FDD-CONTRATO-09 | docs/FDD.md | Contrato | Entrega enviada ao cliente, com payload e headers | TRANSCRICAO | [09:43] Diego; [09:44] Diego; [09:44] Sofia; [09:22] Sofia; [09:26] Larissa |
| FDD-CONTRATO-10 | docs/FDD.md | Contrato | Função que grava o evento recebendo a transação | TRANSCRICAO | [09:41] Bruno; [09:41] Diego |
| FDD-ERRO-01 | docs/FDD.md | Erro | `WEBHOOK_NOT_FOUND` | TRANSCRICAO | [09:28] Bruno |
| FDD-ERRO-02 | docs/FDD.md | Erro | `WEBHOOK_INVALID_URL` | TRANSCRICAO | [09:28] Bruno; [09:23] Sofia |
| FDD-ERRO-03 | docs/FDD.md | Erro | `WEBHOOK_SECRET_REQUIRED`, lido como erro interno do worker | TRANSCRICAO | [09:28] Bruno; [09:31] Marcos |
| FDD-ERRO-04 | docs/FDD.md | Proposta | `WEBHOOK_DEAD_LETTER_NOT_FOUND` | TRANSCRICAO | [09:35] Diego; [09:29] Larissa |
| FDD-ERRO-05 | docs/FDD.md | Proposta | `WEBHOOK_ALREADY_REPLAYED` | TRANSCRICAO | [09:18] Diego; [09:29] Larissa |
| FDD-ERRO-06 | docs/FDD.md | Proposta | `WEBHOOK_INACTIVE` | TRANSCRICAO | [09:21] Bruno; [09:29] Larissa |
| FDD-ERRO-07 | docs/FDD.md | Proposta | `WEBHOOK_PAYLOAD_TOO_LARGE` | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| FDD-ERRO-08 | docs/FDD.md | Proposta | `WEBHOOK_DELIVERY_TIMEOUT` | TRANSCRICAO | [09:42] Diego |
| FDD-ERRO-09 | docs/FDD.md | Proposta | `WEBHOOK_DELIVERY_FAILED` | TRANSCRICAO | [09:15] Diego; [09:29] Larissa |
| FDD-ERRO-10 | docs/FDD.md | Proposta | `WEBHOOK_URL_NOT_ALLOWED`, para endereço da rede interna | TRANSCRICAO | [09:23] Sofia |
| FDD-ERRO-11 | docs/FDD.md | Erro | `VALIDATION_ERROR`, já existente | CODIGO | src/middlewares/validate.middleware.ts |
| FDD-ERRO-12 | docs/FDD.md | Erro | `UNAUTHORIZED`, já existente | CODIGO | src/middlewares/auth.middleware.ts |
| FDD-ERRO-13 | docs/FDD.md | Erro | `FORBIDDEN` nas rotas de administração | TRANSCRICAO | [09:36] Larissa |
| FDD-ERRO-14 | docs/FDD.md | Erro | `NOT_FOUND` para cliente inexistente | CODIGO | src/modules/orders/order.service.ts |
| FDD-ERRO-15 | docs/FDD.md | Proposta | `INVALID_STATUS_TRANSITION` em mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| FDD-ERRO-16 | docs/FDD.md | Erro | `INTERNAL_SERVER_ERROR` quando a outbox falha | TRANSCRICAO | [09:40] Bruno |
| FDD-ERRO-17 | docs/FDD.md | Proposta | `WEBHOOK_ROTATION_IN_PROGRESS` | TRANSCRICAO | [09:21] Sofia; [09:29] Larissa |
| FDD-RES-01 | docs/FDD.md | Resiliência | Timeout de 10 segundos | TRANSCRICAO | [09:42] Diego |
| FDD-RES-02 | docs/FDD.md | Resiliência | Até 5 retentativas, com 1m, 5m, 30m, 2h e 12h | TRANSCRICAO | [09:17] Diego; [09:17] Larissa; [09:48] Larissa |
| FDD-RES-03 | docs/FDD.md | Resiliência | DLQ e reprocessamento manual | TRANSCRICAO | [09:18] Diego |
| FDD-RES-04 | docs/FDD.md | Proposta | Entregas em paralelo, com limite por webhook | TRANSCRICAO | [09:12] Diego; [09:42] Diego; [09:02] Marcos |
| FDD-RES-05 | docs/FDD.md | Proposta | Reserva com prazo de 30 segundos | TRANSCRICAO | [09:08] Diego; [09:42] Diego |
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
| FDD-OBS-13 | docs/FDD.md | Proposta | Alerta de item novo na DLQ ou secret ilegível | TRANSCRICAO | [09:18] Diego |
| FDD-OBS-14 | docs/FDD.md | Proposta | Alerta de worker parado | TRANSCRICAO | [09:11] Diego |
| FDD-DEP-01 | docs/FDD.md | Dependência | Node.js 20 ou superior | CODIGO | package.json |
| FDD-DEP-02 | docs/FDD.md | Dependência | MySQL 8.0 | CODIGO | docker-compose.yml |
| FDD-DEP-03 | docs/FDD.md | Dependência | Prisma 5.22.0, com instância própria no worker | CODIGO | package.json; src/config/database.ts |
| FDD-DEP-04 | docs/FDD.md | Dependência | Express, Zod, jsonwebtoken e Pino, sem mudança de versão | CODIGO | package.json |
| FDD-DEP-05 | docs/FDD.md | Dependência | Corrigir as mudanças simultâneas em `changeStatus` | CODIGO | src/modules/orders/order.service.ts |
| FDD-DEP-06 | docs/FDD.md | Dependência | Esconder a secret e a assinatura no log | CODIGO | src/shared/logger/index.ts |
| FDD-DEP-07 | docs/FDD.md | Dependência | Impedir o cadastro público de `ADMIN` | CODIGO | src/modules/auth/auth.schemas.ts |
| FDD-DEP-08 | docs/FDD.md | Compatibilidade | Respostas novas na mudança de status e no cadastro de usuário | CODIGO | src/modules/orders/order.service.ts; src/modules/orders/order.routes.ts; src/modules/auth/auth.schemas.ts |
| FDD-DEP-09 | docs/FDD.md | Compatibilidade | Cliente com webhook não pode ser apagado | CODIGO | prisma/schema.prisma; src/modules/customers/customer.service.ts |
| FDD-DEP-10 | docs/FDD.md | Proposta | Ordem de implantação | TRANSCRICAO | [09:11] Diego; [09:28] Bruno |
| FDD-CFG-01 | docs/FDD.md | Configuração | Polling de 2 segundos | TRANSCRICAO | [09:10] Larissa |
| FDD-CFG-02 | docs/FDD.md | Configuração | Timeout de 10 segundos | TRANSCRICAO | [09:42] Diego |
| FDD-CFG-03 | docs/FDD.md | Proposta | Chave para cifrar as secrets | CODIGO | src/config/env.ts |
| FDD-CFG-04 | docs/FDD.md | Proposta | Tamanho do lote | TRANSCRICAO | [09:08] Diego |
| FDD-CFG-05 | docs/FDD.md | Proposta | Entregas simultâneas no worker | TRANSCRICAO | [09:42] Diego; [09:02] Marcos |
| FDD-CFG-06 | docs/FDD.md | Proposta | Entregas simultâneas por webhook | TRANSCRICAO | [09:42] Diego; [09:38] Diego |
| FDD-ACEITE-01 | docs/FDD.md | Critério de aceite | Mudança de status grava a entrega | TRANSCRICAO | [09:06] Diego; [09:43] Diego |
| FDD-ACEITE-02 | docs/FDD.md | Critério de aceite | Status não pedido não grava nada | TRANSCRICAO | [09:34] Bruno |
| FDD-ACEITE-03 | docs/FDD.md | Critério de aceite | Falha na outbox desfaz a mudança | TRANSCRICAO | [09:40] Bruno |
| FDD-ACEITE-04 | docs/FDD.md | Critério de aceite | Mudanças simultâneas geram um só evento | CODIGO | src/modules/orders/order.service.ts |
| FDD-ACEITE-05 | docs/FDD.md | Critério de aceite | Primeira tentativa em menos de 10 segundos, mesmo com cliente parado | TRANSCRICAO | [09:02] Marcos |
| FDD-ACEITE-06 | docs/FDD.md | Critério de aceite | Reiniciar a API não interrompe entregas | TRANSCRICAO | [09:11] Diego |
| FDD-ACEITE-07 | docs/FDD.md | Critério de aceite | Tentativas, esperas e ida para a DLQ | TRANSCRICAO | [09:17] Larissa; [09:17] Diego; [09:18] Diego |
| FDD-ACEITE-08 | docs/FDD.md | Critério de aceite | Timeout conta como falha | TRANSCRICAO | [09:42] Diego |
| FDD-ACEITE-09 | docs/FDD.md | Critério de aceite | Queda do worker não perde a entrega | TRANSCRICAO | [09:24] Diego; [09:25] Diego |
| FDD-ACEITE-10 | docs/FDD.md | Critério de aceite | Assinatura confere com o corpo | TRANSCRICAO | [09:22] Sofia |
| FDD-ACEITE-11 | docs/FDD.md | Critério de aceite | Duas secrets válidas por 24 horas | TRANSCRICAO | [09:21] Sofia |
| FDD-ACEITE-12 | docs/FDD.md | Critério de aceite | URL sem https é recusada | TRANSCRICAO | [09:23] Sofia |
| FDD-ACEITE-13 | docs/FDD.md | Critério de aceite | Só `ADMIN` acessa a DLQ | TRANSCRICAO | [09:36] Sofia; [09:36] Larissa |
| FDD-ACEITE-14 | docs/FDD.md | Critério de aceite | Reprocessamento registra quem pediu e só vale uma vez | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-ACEITE-15 | docs/FDD.md | Critério de aceite | A secret só aparece no cadastro e na rotação | TRANSCRICAO | [09:31] Marcos; [09:21] Sofia |
| FDD-ACEITE-16 | docs/FDD.md | Critério de aceite | Dois webhooks recebem entregas independentes | TRANSCRICAO | [09:44] Sofia; [09:25] Diego |
| FDD-ACEITE-17 | docs/FDD.md | Critério de aceite | Endereço da rede interna é recusado | TRANSCRICAO | [09:23] Sofia |
| FDD-ACEITE-18 | docs/FDD.md | Critério de aceite | Histórico com no máximo 100 entregas | TRANSCRICAO | [09:34] Marcos |
| FDD-ACEITE-19 | docs/FDD.md | Critério de aceite | Payload grande vai para a DLQ sem impedir o status | TRANSCRICAO | [09:24] Larissa; [09:23] Sofia |
| FDD-ACEITE-20 | docs/FDD.md | Critério de aceite | Desativar ou remover cancela pendências e mantém o histórico | TRANSCRICAO | [09:21] Bruno; [09:33] Bruno |
| FDD-ACEITE-21 | docs/FDD.md | Critério de aceite | Mudanças seguidas do mesmo pedido chegam na ordem | TRANSCRICAO | [09:12] Larissa; [09:12] Diego; [09:13] Larissa |
| FDD-ACEITE-22 | docs/FDD.md | Critério de aceite | Cadastro público de usuário recusa `ADMIN` | CODIGO | src/modules/auth/auth.schemas.ts |
| FDD-ACEITE-23 | docs/FDD.md | Critério de aceite | Rotações simultâneas não encurtam as 24 horas | TRANSCRICAO | [09:21] Sofia |
| FDD-RISCO-01 | docs/FDD.md | Risco | Webhook cadastrado para o cliente errado | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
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
| FDD-INT-07 | docs/FDD.md | Integração | Cadastro público de usuário | CODIGO | src/modules/auth/auth.schemas.ts |
| FDD-INT-08 | docs/FDD.md | Integração | Reuso do logger, com mais campos escondidos | TRANSCRICAO | [09:29] Bruno |
| FDD-INT-09 | docs/FDD.md | Integração | Variáveis de ambiente novas | CODIGO | src/config/env.ts |
| FDD-INT-10 | docs/FDD.md | Integração | Modelo para o ponto de entrada do worker | TRANSCRICAO | [09:11] Larissa |
| FDD-INT-11 | docs/FDD.md | Integração | Instância própria do Prisma no worker | TRANSCRICAO | [09:30] Bruno |
| FDD-INT-12 | docs/FDD.md | Integração | Montagem do módulo e registro das rotas | CODIGO | src/app.ts; src/routes/index.ts |
| FDD-INT-13 | docs/FDD.md | Integração | Quatro tabelas novas e migração | CODIGO | prisma/schema.prisma |
| FDD-INT-14 | docs/FDD.md | Integração | Limpeza das tabelas novas nos testes | CODIGO | tests/setup.ts; tests/helpers/factories.ts |
| FDD-ABERTO-01 | docs/FDD.md | Questão em aberto | Quem cadastra webhook para qual cliente | TRANSCRICAO | [09:37] Sofia; [09:32] Marcos |
| FDD-ABERTO-02 | docs/FDD.md | Questão em aberto | O que a assinatura cobre e secret vazada | TRANSCRICAO | [09:22] Sofia; [09:44] Diego; [09:21] Sofia |
| FDD-ABERTO-03 | docs/FDD.md | Questão em aberto | Quem corrige as mudanças simultâneas | CODIGO | src/modules/orders/order.service.ts |
| FDD-ABERTO-04 | docs/FDD.md | Questão em aberto | Ordem durante as retentativas | TRANSCRICAO | [09:12] Diego; [09:13] Larissa |
| FDD-ABERTO-05 | docs/FDD.md | Questão em aberto | Limite de chamadas por minuto | TRANSCRICAO | [09:38] Diego; [09:39] Larissa |
| FDD-ABERTO-06 | docs/FDD.md | Questão em aberto | 5 ou 6 tentativas ao todo | TRANSCRICAO | [09:48] Larissa; [09:17] Diego |
| FDD-PREM-01 | docs/FDD.md | Proposta | Uma entrega por webhook, com o mesmo identificador | TRANSCRICAO | [09:44] Sofia; [09:34] Bruno |
| FDD-PREM-02 | docs/FDD.md | Proposta | Cadastro recusa `PENDING` | TRANSCRICAO | [09:33] Marcos |
| FDD-PREM-03 | docs/FDD.md | Proposta | Desativar cancela pendências e mantém o histórico | TRANSCRICAO | [09:21] Bruno; [09:33] Bruno |
| FDD-PREM-04 | docs/FDD.md | Proposta | Entrega continua se o pedido for apagado | TRANSCRICAO | [09:52] Larissa |
| FDD-PREM-05 | docs/FDD.md | Proposta | Só 2xx é sucesso | TRANSCRICAO | [09:42] Diego |
| FDD-PREM-06 | docs/FDD.md | Proposta | Reserva de 30 segundos | TRANSCRICAO | [09:08] Diego; [09:42] Diego |
| FDD-PREM-07 | docs/FDD.md | Proposta | Paralelismo de 10 no total e 2 por webhook | TRANSCRICAO | [09:12] Diego; [09:42] Diego; [09:02] Marcos |
| FDD-PREM-08 | docs/FDD.md | Proposta | Payload grande vai para a DLQ sem travar o status | TRANSCRICAO | [09:23] Sofia; [09:24] Larissa |
| FDD-PREM-09 | docs/FDD.md | Proposta | Endpoint para listar a DLQ | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
| FDD-PREM-10 | docs/FDD.md | Proposta | Reprocessamento em ciclo novo, com o item mantido | TRANSCRICAO | [09:18] Diego; [09:36] Sofia |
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
