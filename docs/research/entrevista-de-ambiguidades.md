# Entrevista de ambiguidades: webhooks de notificação de pedidos

**Data:** 22/12/2026
**Participantes:** autor do repositório e Claude (IA)
**Base:** `TRANSCRICAO.md`, o código da aplicação e as pesquisas em `docs/research/`

A reunião decidiu a arquitetura da feature, mas deixou pontos sem resposta. Esta entrevista passou por eles em quatro rodadas, com 33 perguntas. Os termos usados aqui estão em `GLOSSARY.md` (Q5), e este arquivo é o registro combinado na Q32.

## Como usar este registro

Cada item tem uma situação, e ela define como ele entra nos documentos (Q1):

| Situação | Significado | Como entra |
| --- | --- | --- |
| **Reunião** | A equipe disse ou decidiu | Requisito, decisão ou restrição |
| **Interpretação** | Leitura de uma fala ambígua | Segue a fala citada, com a leitura explicada |
| **Proposta** | A reunião não tratou do assunto | Questão em aberto no RFC ou premissa a confirmar no FDD. Nunca como decisão da equipe |

No Tracker, uma proposta aponta para a fala ou o arquivo que mostra a lacuna.

## 1. Comportamento da feature

| # | Assunto | Resultado | Situação | Origem |
| --- | --- | --- | --- | --- |
| Q3 | Número de tentativas | 1 tentativa inicial e até 5 retentativas, com intervalos de 1m, 5m, 30m, 2h e 12h. Da primeira falha à última tentativa: 14h36 | Interpretação | [09:17] Diego, [09:17] Larissa |
| Q7 | Cliente com vários webhooks | Uma entrega por webhook, com tentativas e DLQ próprias e o mesmo `X-Event-Id`. A outbox guarda uma linha por evento e webhook | Proposta | [09:44] Sofia, [09:34] Bruno |
| Q8 | Ordem durante as retentativas | Os eventos seguintes do pedido saem mesmo com um anterior aguardando. A ordem por pedido vale enquanto não há falha | Proposta | [09:12] Diego, [09:13] Larissa |
| Q10 | Pedido novo | Não gera evento, porque a reunião só trata de mudança de status | Interpretação | [09:40] Bruno, `src/modules/orders/order.service.ts` |
| Q10 | `PENDING` na lista de status | O cadastro recusa, porque nenhuma mudança leva a esse status | Proposta | [09:33] Marcos, `src/modules/orders/order.status.ts` |
| Q13 | Webhook desativado ou excluído | As entregas pendentes são canceladas e o histórico fica. A exclusão marca a linha, sem apagar | Proposta | [09:21] Bruno, [09:33] Bruno |
| Q14 | Pedido excluído com entrega pendente | A entrega continua. A outbox não tem chave estrangeira para o pedido | Proposta | [09:52] Larissa, `src/modules/orders/order.service.ts` |
| Q25 | Horários | `timestamp` do payload é o da mudança de status, igual em todas as tentativas. `X-Timestamp` é o de cada envio | Interpretação | [09:43] Diego, [09:44] Diego, [09:52] Larissa |

## 2. Operação

| # | Assunto | Resultado | Situação | Origem |
| --- | --- | --- | --- | --- |
| Q15 | Critério de sucesso | Resposta 2xx encerra a entrega. Todo o resto, inclusive redirecionamento, vira retentativa | Proposta | [09:42] Diego |
| Q16 | Worker que morre no meio do envio | A marca "processando" tem prazo, maior que 10 segundos. Vencido o prazo, a entrega volta à fila | Proposta | [09:08] Diego, [09:24] Diego |
| Q17 | Cliente lento | O worker único envia algumas entregas em paralelo, com limite por webhook e nunca duas do mesmo pedido para o mesmo webhook. O limite depende do volume, que não se sabe | Proposta | [09:12] Diego, [09:42] Diego, [09:02] Marcos |
| Q18 | Payload acima de 64 KB | Não é enviado. O status do pedido muda mesmo assim, e a entrega vai direto para a DLQ, com log de erro | Proposta | [09:23] Sofia, [09:24] Larissa |
| Q19 | Consulta à DLQ | `GET /admin/webhooks/dead-letter`, só para `ADMIN` | Proposta | [09:18] Diego, [09:36] Sofia |
| Q20 | Reprocessamento | Volta como pendente, com ciclo novo e o mesmo `X-Event-Id`. O item fica na DLQ com quem reprocessou e quando | Proposta | [09:18] Diego, [09:36] Sofia |
| Q21 | Histórico de entregas | As 100 entregas mais recentes, cada uma com suas tentativas. A resposta do cliente é cortada, em tamanho a definir | Proposta | [09:34] Marcos |
| Q27 | Observabilidade | Métricas calculadas a partir dos logs do Pino e rastreamento pelo `event_id`, sem ferramenta nova | Proposta | [09:29] Bruno, `src/shared/logger/index.ts` |

## 3. Segurança

| # | Assunto | Resultado | Situação | Origem |
| --- | --- | --- | --- | --- |
| Q9 | Quem cadastra webhook para qual cliente | Qualquer usuário autenticado, por enquanto. Entra como risco alto e questão em aberto, porque o código não liga usuário a cliente | Reunião | [09:37] Sofia, [09:32] Larissa, `prisma/schema.prisma` |
| Q22 | Como guardar a secret | Cifrada, com chave própria em variável de ambiente. Aparece só na criação e na rotação | Proposta | [09:21] Bruno, `src/config/env.ts` |
| Q23 | Assinatura durante a rotação | O `X-Signature` leva as duas assinaturas nas 24 horas | Proposta | [09:21] Sofia |

Três pontos ficam para a revisão da Sofia (Q24), sem mudar o que foi decidido:

1. O `X-Timestamp` está fora da assinatura, que cobre só o corpo ([09:22] Sofia). Ele não protege contra replay como se esperava ([09:44] Diego). É o mais urgente, porque mudar a assinatura depois quebra quem já integrou.
2. Uma secret vazada continua valendo por 24 horas depois da rotação ([09:21] Sofia, [09:22] Diego).
3. Um webhook pode apontar para um endereço da rede interna, porque a única exigência é https ([09:23] Sofia).

## 4. Contratos

| Ação | Rota | Situação |
| --- | --- | --- |
| Cadastrar | `POST /webhooks`, com `customerId` no corpo | Reunião ([09:31] Marcos). Cliente no corpo: proposta |
| Listar os de um cliente | `GET /webhooks?customerId=...` | Reunião ([09:33] Bruno). Cliente na query: proposta |
| Editar e excluir | `PATCH` e `DELETE /webhooks/:id` | Reunião ([09:33] Bruno) |
| Trocar a secret | `POST /webhooks/:id/rotate-secret` | Reunião ([09:21] Sofia). Nome da rota: proposta |
| Histórico | `GET /webhooks/:id/deliveries` | Reunião ([09:34] Marcos) |
| Consultar a DLQ | `GET /admin/webhooks/dead-letter` | Proposta (Q19) |
| Reprocessar | `POST /admin/webhooks/dead-letter/:id/replay` | Reunião ([09:35] Diego) |

- **Cliente na query (Q26):** a reunião deixou "no body ou no path" ([09:32] Larissa). A listagem usa a query porque `GET /orders` já filtra por `customerId` assim.
- **Nomes de campos (Q26):** a API segue em `camelCase`. Só o payload enviado ao cliente usa `snake_case` ([09:43] Diego).
- **URL sem https (Q11):** um schema Zod checado no service lança `WEBHOOK_INVALID_URL`. Atende a [09:23] Sofia e a [09:28] Bruno. Os outros erros de formato seguem como `VALIDATION_ERROR`.
- **`WEBHOOK_SECRET_REQUIRED` (Q12):** vira erro interno do worker, para um webhook sem secret utilizável. O cliente nunca envia a secret ([09:31] Marcos), então o código citado em [09:28] Bruno não teria uso no cadastro. É proposta.

## 5. Defeitos do código atual

Entram como riscos com mitigação, citando o arquivo, sem virar requisito da feature (Q2). Os que derrubam uma garantia aparecem também como dependência no FDD.

| Defeito | Arquivo | Dependência |
| --- | --- | --- |
| Mudanças simultâneas do mesmo pedido são todas aceitas | `src/modules/orders/order.service.ts` | Sim: geraria eventos repetidos |
| O log não esconde `secret` | `src/shared/logger/index.ts` | Sim: exporia a secret |
| Qualquer pessoa se cadastra como `ADMIN` | `src/modules/auth/auth.schemas.ts` | Sim: anula a restrição do reprocessamento |
| Valor duplicado quebra o middleware de erro | `src/middlewares/error.middleware.ts` | Não |

As evidências estão em `docs/research/estado-atual-do-codigo/deep-research.md`.

## 6. Documentos

**ADRs (Q4).** Sete, todos sobre decisões da reunião:

1. Outbox no MySQL ([09:08] Larissa)
2. Worker em processo separado, com polling de 2 segundos ([09:10] Larissa, [09:11] Diego)
3. Retry com backoff e DLQ ([09:17] Larissa, [09:18] Diego)
4. Entrega at-least-once com `X-Event-Id` ([09:26] Larissa)
5. HMAC-SHA256 com secret por endpoint e rotação de 24 horas ([09:22] Sofia)
6. Reuso dos padrões do projeto ([09:30] Larissa)
7. Payload gravado pronto na outbox ([09:52] Bruno)

**Questões em aberto no RFC (Q29).** As demais propostas vão para a tabela "Premissas a confirmar" do FDD.

- Limite de envio por cliente ([09:39] Larissa)
- Quem cadastra webhook para qual cliente
- Proteção do `X-Timestamp` e secret vazada
- Ordem durante as retentativas
- Mudanças simultâneas do mesmo pedido

**Metas do PRD (Q28).**

| Objetivo | Meta | Origem |
| --- | --- | --- |
| Avisar rápido | Menos de 10 segundos entre a mudança e a primeira tentativa | [09:02] Marcos |
| Não perder evento | Zero mudanças de status sem o evento que um webhook ativo pediu | [09:40] Bruno |
| Atender quem pediu | Os 3 clientes com webhook ativo, no lugar das consultas repetidas | [09:00] Marcos |

Nenhum percentual de tolerância foi combinado. O PRD registra que falta acertar isso com o Marcos.

**Capa (Q30, Q31).** O autor do repositório assina, e os cinco participantes da reunião são os revisores. ADRs saem como "Aceito", e RFC, FDD e PRD como "Em revisão". A data é a de produção, porque a transcrição só diz "quinta-feira". O prazo aparece como foi dito, "fim de novembro" ([09:45] Marcos), e entra como risco: são três sprints ([09:46] Larissa), com pelo menos dois dias úteis para a revisão de segurança ([09:46] Sofia).

## 7. Tarefas

As tarefas são para produzir os documentos, não para implementar a feature (Q6, Q33). O código da aplicação não muda neste desafio.

| # | Tarefa | Pronta quando |
| --- | --- | --- |
| 1 | Escrever os 7 ADRs | Cada um tem as cinco seções e uma alternativa real |
| 2 | Escrever o RFC | Tem de 2 a 4 páginas e links para os ADRs |
| 3 | Escrever o FDD | Traz contratos, erros `WEBHOOK_` e integração com o código |
| 4 | Escrever o PRD | Tem ao menos 8 requisitos funcionais e as metas da seção 6 |
| 5 | Fechar o Tracker | Cobre ao menos 80% dos itens, com 70% das linhas vindas da transcrição |
| 6 | Escrever o README do processo | Mostra 2 prompts e 2 ajustes concretos |
| 7 | Revisão final | Todos os critérios de aceite conferidos |

O Tracker recebe linhas a cada documento, e a tarefa 5 é a conferência final. Cada tarefa vira um PR, menos a 7, que só gera PR se houver correções.

## 8. O que continua sem resposta

Nada aqui impede os documentos, mas só a equipe pode responder:

- volume de pedidos e de eventos no pico;
- onde a aplicação roda e quantas instâncias existem;
- tolerância para entregas acima de 10 segundos;
- por quanto tempo guardar histórico e DLQ;
- o que fazer com um webhook que nunca responde, já que o aviso por e-mail ficou para depois ([09:37] Larissa);
- tamanho do corte da resposta guardada e limite de entregas em paralelo.
