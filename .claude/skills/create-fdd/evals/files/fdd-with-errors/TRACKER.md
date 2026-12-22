# Tracker

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
| --- | --- | --- | --- | --- | --- |
| PRD-FR-01 | docs/PRD.md | Requisito Funcional | Cadastrar webhook | TRANSCRICAO | [09:31] Marcos |
| FDD-OBJ-01 | docs/FDD.md | Objetivo | Entrega iniciada em menos de 10 segundos | TRANSCRICAO | [09:02] Marcos |
| FDD-OBJ-02 | docs/FDD.md | Objetivo | Nenhuma mudança de status sem evento | TRANSCRICAO | [09:40] Bruno |
| FDD-OBJ-03 | docs/FDD.md | Objetivo | p95 abaixo de 200 ms nas rotas de cadastro | TRANSCRICAO | [09:02] Marcos |
| FDD-EXC-01 | docs/FDD.md | Exclusão | Aviso por e-mail | TRANSCRICAO | [09:37] Larissa |
| FDD-EXC-02 | docs/FDD.md | Exclusão | Painel visual | TRANSCRICAO | [09:40] Larissa |
| FDD-FLUXO-01 | docs/FDD.md | Fluxo | Evento gravado na transação de mudança de status | TRANSCRICAO | [09:40] Bruno; [09:34] Bruno; [09:52] Larissa |
| FDD-FLUXO-02 | docs/FDD.md | Fluxo | Worker envia os eventos pendentes a cada 2 segundos | TRANSCRICAO | [09:09] Diego; [09:10] Larissa |
| FDD-FLUXO-03 | docs/FDD.md | Fluxo | Novas tentativas e falha permanente | TRANSCRICAO | [09:17] Larissa; [09:18] Diego |
| FDD-DADO-01 | docs/FDD.md | Modelo de dados | Tabela webhook_outbox | TRANSCRICAO | [09:08] Diego; [09:51] Larissa |
| FDD-CONTRATO-01 | docs/FDD.md | Contrato | Cadastrar webhook | TRANSCRICAO | [09:31] Marcos |
| FDD-CONTRATO-02 | docs/FDD.md | Contrato | Listar webhooks de um cliente | TRANSCRICAO | [09:33] Bruno |
| FDD-CONTRATO-03 | docs/FDD.md | Contrato | Trocar a secret, com 24 horas em paralelo | TRANSCRICAO | [09:21] Sofia |
| FDD-CONTRATO-04 | docs/FDD.md | Contrato | Reprocessar falha permanente, ADMIN ou OPERATOR | TRANSCRICAO | [09:35] Diego; [09:36] Larissa |
| FDD-CONTRATO-05 | docs/FDD.md | Contrato | Aviso enviado ao cliente, com itens | TRANSCRICAO | [09:43] Diego; [09:44] Diego; [09:44] Sofia |
| FDD-ERRO-01 | docs/FDD.md | Erro | Webhook inexistente | TRANSCRICAO | [09:28] Bruno |
| FDD-ERRO-02 | docs/FDD.md | Erro | URL sem https ou campo inválido | CODIGO | src/middlewares/validate.middleware.ts |
| FDD-ERRO-03 | docs/FDD.md | Erro | Payload acima de 64 KB | TRANSCRICAO | [09:24] Larissa |
| FDD-RES-01 | docs/FDD.md | Resiliência | Timeout de 30 segundos | TRANSCRICAO | [09:42] Diego |
| FDD-RES-02 | docs/FDD.md | Resiliência | 5 tentativas com backoff 1m/5m/30m/2h/6h | TRANSCRICAO | [09:17] Larissa |
| FDD-RES-03 | docs/FDD.md | Resiliência | Falha permanente em tabela separada | TRANSCRICAO | [09:18] Diego |
| FDD-RES-04 | docs/FDD.md | Invariante | Payload montado no envio | TRANSCRICAO | [09:52] Larissa; [09:52] Bruno |
| FDD-RES-05 | docs/FDD.md | Resiliência | Limite de 10 envios por minuto por cliente | TRANSCRICAO | [09:38] Diego |
| FDD-OBS-01 | docs/FDD.md | Proposta | Métrica de envios por resultado | TRANSCRICAO | [09:34] Marcos |
| FDD-OBS-02 | docs/FDD.md | Log | Registro de quem reprocessou | TRANSCRICAO | [09:36] Sofia |
| FDD-OBS-03 | docs/FDD.md | Proposta | X-Event-Id como ligação entre registros | TRANSCRICAO | [09:25] Diego |
| FDD-DEP-01 | docs/FDD.md | Dependência | MySQL já existente | CODIGO | docker-compose.yml |
| FDD-CFG-01 | docs/FDD.md | Proposta | Parâmetro do timeout | TRANSCRICAO | [09:42] Diego |
| FDD-ACEITE-01 | docs/FDD.md | Critério de aceite | Chamada sem resposta em 30 segundos é falha | TRANSCRICAO | [09:42] Diego |
| FDD-ACEITE-02 | docs/FDD.md | Critério de aceite | Falha no evento desfaz a mudança | TRANSCRICAO | [09:40] Bruno |
| FDD-ACEITE-03 | docs/FDD.md | Critério de aceite | OPERATOR consegue reprocessar | TRANSCRICAO | [09:36] Larissa |
| FDD-RISCO-01 | docs/FDD.md | Risco | Cliente lento atrasa os demais | TRANSCRICAO | [09:42] Diego; [09:12] Diego |
| FDD-INT-01 | docs/FDD.md | Integração | Publicação do evento em changeStatus | CODIGO | src/modules/orders/order.service.ts |
| FDD-INT-02 | docs/FDD.md | Integração | NotFoundError com o código WEBHOOK_NOT_FOUND | CODIGO | src/shared/errors/http-errors.ts |
| FDD-INT-03 | docs/FDD.md | Integração | Reuso do requireRole | CODIGO | src/middlewares/auth.middleware.ts |
| FDD-INT-04 | docs/FDD.md | Integração | Regras de cadastro de webhooks | CODIGO | src/modules/webhooks/webhook.service.ts |
| FDD-INT-05 | docs/FDD.md | Integração | Modelo para o ponto de entrada do worker | CODIGO | src/server.ts |
