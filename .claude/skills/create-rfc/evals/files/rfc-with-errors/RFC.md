# RFC: Webhooks de notificação de pedidos

## Metadados

| Campo | Valor |
| --- | --- |
| **Autor** | Equipe de Pedidos |
| **Status** | Em revisão |
| **Data** | 10/11/2025 |
| **Revisores** | Larissa (Tech Lead), Marcos (Product Manager), Bruno (Engenheiro Pleno), Diego (Engenheiro Sênior) |

## Resumo executivo (TL;DR)

Três clientes B2B consultam nossa API de tempos em tempos para saber se um pedido mudou de status. Propomos avisá-los por webhook. A mudança de status grava um evento em uma tabela outbox no MySQL, e um worker separado lê essa tabela a cada 5 segundos e chama o endereço do cliente. Cada envio é assinado com HMAC-SHA256, e as falhas são tentadas de novo até 5 vezes antes de ir para uma tabela de falhas permanentes. O envio é limitado a 30 chamadas por minuto por cliente.

**O que pedimos na revisão:** confirmar o formato do payload (RFC-QA-01) e o plano para vários workers (RFC-QA-02).

## Contexto e problema

Atlas Comercial, MaxDistribuição e Nova Cargo pediram para ser notificados quando o status dos pedidos muda. Hoje eles consultam `GET /orders` repetidamente, o que deixa a integração lenta e cara. A Atlas indicou que pode migrar para um concorrente se isso não for entregue até o fim do trimestre.

Para os clientes, qualquer atraso abaixo de 10 segundos já conta como tempo real. O fluxo é só de saída: eles recebem, não enviam.

A mudança de status acontece em `changeStatus`, em `src/modules/orders/order.service.ts`. A transação já atualiza o pedido, grava o histórico e movimenta o estoque, então o aviso não pode deixá-la mais lenta por causa de um sistema externo.

## Proposta técnica

Quando o status muda, a mesma transação grava o evento na outbox. Se a transação é desfeita, o evento some junto. Um worker em processo separado busca os eventos pendentes, envia e marca o resultado.

```mermaid
flowchart LR
  A[API de pedidos] -->|mesma transação| B[(Outbox no MySQL)]
  B -->|polling| C[Worker]
  C -->|HTTPS assinado| D[Sistema do cliente]
  C -->|falha permanente| E[(DLQ)]
```

| ID | O que propomos | Por quê |
| --- | --- | --- |
| RFC-PROP-01 | Outbox no MySQL, gravada na transação que muda o status | Nenhum status muda sem o evento correspondente |
| RFC-PROP-02 | Worker único em processo separado, com polling de 5 segundos | Simples e dentro do prazo de 10 segundos |
| RFC-PROP-03 | Retry com backoff (1m, 5m, 30m, 2h, 12h), até 5 tentativas, e depois DLQ em tabela separada | Cobre quedas de algumas horas sem deixar evento pendurado |
| RFC-PROP-04 | Assinatura HMAC-SHA256 com uma secret por endpoint. Na troca, a antiga vale por mais 48 horas | Um vazamento fica restrito a um endpoint |
| RFC-PROP-05 | Entrega at-least-once, com `X-Event-Id` para o cliente descartar repetições | Exactly-once exigiria coordenação dos dois lados |
| RFC-PROP-06 | Limite de 30 envios por minuto por cliente | Evita sobrecarregar o cliente em picos |

### Modelo de dados

A outbox é criada com a estrutura abaixo. O serviço em `src/modules/webhooks/webhook.service.ts` já cuida da gravação.

```sql
CREATE TABLE webhook_outbox (
  id CHAR(36) NOT NULL PRIMARY KEY,
  webhook_id CHAR(36) NOT NULL,
  event_id CHAR(36) NOT NULL,
  order_id CHAR(36) NOT NULL,
  payload MEDIUMTEXT NOT NULL,
  status ENUM('PENDING','PROCESSING','FAILED','DELIVERED') NOT NULL DEFAULT 'PENDING',
  attempts INT NOT NULL DEFAULT 0,
  next_attempt_at DATETIME(3) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_status_created (status, created_at)
);
```

A tabela de falhas permanentes repete as colunas da outbox e acrescenta o motivo da falha, o último status HTTP recebido e o momento em que o evento foi movido. O índice por status e data de criação permite que o worker leia só os pendentes, em lotes de 20 linhas. A coluna `next_attempt_at` recebe a data da próxima tentativa, calculada a partir do intervalo correspondente ao número de tentativas já feitas.

### Formato do envio

```json
{
  "event_id": "3f2b8c1e-5d4a-4f6b-9c7d-8e9f0a1b2c3d",
  "event_type": "order.status_changed",
  "timestamp": "2025-11-10T14:32:05.123Z",
  "order_id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
  "order_number": "ORD-000123",
  "from_status": "PAID",
  "to_status": "PROCESSING",
  "customer_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "total_cents": 125000
}
```

| Header | Conteúdo |
| --- | --- |
| `Content-Type` | `application/json` |
| `X-Event-Id` | UUID do evento |
| `X-Signature` | HMAC-SHA256 do corpo, em hexadecimal |
| `X-Timestamp` | Momento do envio |
| `X-Webhook-Id` | Identificador do cadastro |

### Endpoints

| Método e rota | Corpo | Respostas |
| --- | --- | --- |
| `POST /api/v1/webhooks` | `customer_id`, `url`, `events` | 201 com a secret, 400 `VALIDATION_ERROR`, 401 |
| `GET /api/v1/webhooks?customer_id=` | sem corpo | 200 com a lista paginada, 401 |
| `PATCH /api/v1/webhooks/:id` | `url`, `events`, `active` | 200, 400, 404 `WEBHOOK_NOT_FOUND` |
| `DELETE /api/v1/webhooks/:id` | sem corpo | 204, 404 `WEBHOOK_NOT_FOUND` |
| `POST /api/v1/webhooks/:id/rotate-secret` | sem corpo | 200 com a nova secret, 404 |
| `GET /api/v1/webhooks/:id/deliveries` | sem corpo | 200 com os últimos 100 envios, 404 |
| `POST /api/v1/admin/webhooks/dead-letter/:id/replay` | sem corpo | 202, 403, 404 |

O worker processa cada evento nesta ordem: marca a linha como `PROCESSING`, monta os headers, calcula a assinatura, envia com timeout de 10 segundos, e grava `DELIVERED` se a resposta estiver entre 200 e 299. Em qualquer outro caso soma 1 em `attempts`, calcula `next_attempt_at` e volta a linha para `PENDING`. Quando `attempts` chega ao limite, copia a linha para a tabela de falhas permanentes e a remove da outbox. O replay copia a linha de volta com `attempts` em zero.

**Limites conhecidos:** a ordem dos eventos vale só por pedido e enquanto houver um único worker.

**Fora desta proposta:** aviso por email ao cliente e painel visual.

## Alternativas consideradas

| ID | Alternativa | O que ganharíamos | Por que descartamos |
| --- | --- | --- | --- |
| RFC-ALT-01 | Chamada HTTP síncrona na mudança de status | Menos componentes e aviso imediato (inferido) | A biblioteca HTTP disponível no projeto não suporta chamadas dentro de transação ([09:04] Bruno) |
| RFC-ALT-02 | Kafka | Distribuição de eventos sem polling (inferido) | Mais uma infraestrutura para um time pequeno, e o MySQL existente resolve ([09:07] Larissa) |
| RFC-ALT-03 | Trigger do banco para avisar o worker | Reação imediata, sem polling | A trigger do MySQL só executa SQL e não avisa outro processo sem improviso. O polling já atende o prazo ([09:09] Diego) |

## Questões em aberto

### RFC-QA-01: O payload deve ser gravado pronto na outbox ou montado na hora do envio?
A resposta define se o cliente recebe o estado do pedido no momento da mudança ou no momento do envio.
- **Recomendação:** montar na hora do envio, para o dado chegar atualizado (proposta)
- **Quem responde:** Larissa. **Origem:** não respondida na reunião ([09:51] Bruno)

### RFC-QA-02: Como manter a ordem por pedido com mais de um worker?
Com vários workers, dois eventos do mesmo pedido podem ser enviados ao mesmo tempo.
- **Recomendação:** particionar por pedido quando o volume exigir (proposta)
- **Quem responde:** Diego. **Origem:** adiada na reunião ([09:13] Diego)

### RFC-QA-03: Quem assina o envio enquanto as duas secrets são válidas?
Se o envio usar só a secret nova, o cliente que ainda não migrou rejeita as requisições.
- **Recomendação:** enviar uma assinatura para cada secret ativa (proposta)
- **Quem responde:** Sofia. **Origem:** surgiu na análise ([09:21] Sofia)

## Impacto e riscos

| ID | O que muda | Para quem |
| --- | --- | --- |
| RFC-IMP-01 | `changeStatus`, em `src/modules/orders/order.service.ts`, passa a gravar o evento na mesma transação | Time de Pedidos |
| RFC-IMP-02 | Um processo novo para implantar e monitorar | Time de Plataforma |
| RFC-IMP-03 | Entrega em duas sprints, com pelo menos dois dias úteis para a revisão de segurança | Todos |

| ID | Risco | Probabilidade | Impacto | Mitigação |
| --- | --- | --- | --- | --- |
| RFC-RISCO-01 | O worker para e ninguém percebe, porque os pedidos continuam funcionando (inferido) | Média | Alto | Alerta pela idade do evento pendente mais antigo (proposta) |
| RFC-RISCO-02 | Um cliente fora do ar ocupa o worker por até 10 segundos por envio e atrasa os outros (inferido) | Média | Alto | Separar o envio por cliente (proposta) |
| RFC-RISCO-03 | O cliente não descarta eventos repetidos | Média | Médio | Destaque na documentação do portal de desenvolvedor |

## Decisões relacionadas

- [ADR-001: Outbox no MySQL](./adrs/ADR-001-outbox-no-mysql.md): registra a RFC-PROP-01
- [ADR-002: Worker separado com polling](./adrs/ADR-002-worker-separado-com-polling.md): registra a RFC-PROP-02
- [ADR-004: Retry com backoff e DLQ](./adrs/ADR-004-retry-com-backoff.md): registra a RFC-PROP-03
- [ADR-005: Entrega at-least-once](./adrs/ADR-005-entrega-at-least-once-com-x-event-id.md): registra a RFC-PROP-05
- [ADR-006: HMAC-SHA256 com secret por endpoint](./adrs/ADR-006-hmac-sha256-com-secret-por-endpoint.md): registra a RFC-PROP-04
