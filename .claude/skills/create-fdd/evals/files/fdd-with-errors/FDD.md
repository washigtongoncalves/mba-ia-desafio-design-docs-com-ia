# FDD: Webhooks de notificação de pedidos

Versão: 0.1
Data: quinta-feira (data completa não informada na transcrição)
Responsável: Larissa

Itens marcados com "(proposta)" são escolhas deste documento, ainda não confirmadas pelo time. "(inferido)" indica dedução a partir das fontes.

---

## 1. Contexto e motivação técnica

Clientes B2B consultam a API repetidamente para saber se um pedido mudou de status. A feature passa a avisá-los por HTTP. O evento é gravado na mesma transação que muda o status, e um processo separado faz o envio.

---

## 2. Objetivos técnicos

- **FDD-OBJ-01:** Iniciar a entrega em menos de 10 segundos após a mudança de status, no caminho sem falhas.
- **FDD-OBJ-02:** Nenhuma mudança de status confirmada fica sem evento quando há webhook interessado.
- **FDD-OBJ-03:** Responder às rotas de cadastro com p95 abaixo de 200 ms.

---

## 3. Escopo e exclusões

**Incluído**
- Cadastro de webhooks, envio com novas tentativas, fila de falhas permanentes e reprocessamento manual

**Excluído**
- **FDD-EXC-01:** Aviso por e-mail quando o webhook falha. Adiado para a próxima fase.
- **FDD-EXC-02:** Painel visual. Projeto separado do time de frontend.

---

## 4. Fluxos detalhados e diagramas

### FDD-FLUXO-01: Criação do evento

1. `changeStatus` valida a transição, ajusta o estoque quando preciso, atualiza o pedido e grava o histórico.
2. Na mesma transação, busca os webhooks ativos do cliente que querem o novo status.
3. Se houver algum, grava o id do pedido em `webhook_outbox`, com status pendente.

**Variações e falhas**
- Nenhum webhook interessado: nada é gravado.
- Falha ao gravar o evento: a transação inteira é desfeita.

### FDD-FLUXO-02: Envio pelo worker

1. A cada 2 segundos, o worker busca os eventos pendentes mais antigos.
2. Lê o pedido, monta o payload com os dados atuais, assina o corpo e faz um `POST` na URL do webhook, com limite de 30 segundos.
3. Com resposta 2xx (proposta), marca o evento como entregue.

**Variações e falhas**
- Sem resposta em 30 segundos: conta como falha e segue o FDD-FLUXO-03.

### FDD-FLUXO-03: Novas tentativas e falha permanente

1. Depois de uma falha, o evento volta a pendente com a próxima tentativa em 1 minuto, 5 minutos, 30 minutos, 2 horas e 6 horas.
2. Esgotado o limite de 5 tentativas, o evento vai para `webhook_dead_letter`, com payload, motivo e horário.
3. Um administrador pode devolvê-lo à outbox pelo FDD-CONTRATO-04.

### Modelo de dados

#### FDD-DADO-01: `webhook_outbox`

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | UUID | chave primária, também usada como `X-Event-Id` |
| `order_id` | UUID | pedido usado para montar o payload no envio |
| `status` | enum | pendente, processando, falhou ou entregue, com índice |
| `created_at` | data e hora | com índice |

---

## 5. Contratos públicos

### FDD-CONTRATO-01: Cadastrar webhook

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/webhooks`
- **Autorização:** qualquer usuário autenticado
- **Semântica:** o cliente é identificado pelo JWT de quem chama. A secret é gerada pelo sistema e devolvida só na criação (proposta).

**Requisição**

```json
{
  "url": "https://integracao.cliente.com.br/pedidos",
  "statuses": ["SHIPPED", "DELIVERED"]
}
```

**Resposta**

```json
{
  "id": "0b8c2f7a-6f0e-4a52-8f4c-2f2a5d1c9e33",
  "customerId": "7d0f3c1e-52b7-4a53-9f0e-0f4f4f0f8a11",
  "url": "https://integracao.cliente.com.br/pedidos",
  "statuses": ["SHIPPED", "DELIVERED"],
  "active": true,
  "secret": "exemplo-de-secret-gerada"
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 201 | cadastro criado | |
| 400 | URL sem https ou campo inválido | `VALIDATION_ERROR` |

### FDD-CONTRATO-02: Listar webhooks de um cliente

- **Tipo:** endpoint
- **Rota ou assinatura:** `GET /api/v1/webhooks?customerId=7d0f3c1e-52b7-4a53-9f0e-0f4f4f0f8a11`
- **Autorização:** qualquer usuário autenticado
- **Semântica:** não devolve a secret (proposta).

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "data": [
    {
      "id": "0b8c2f7a-6f0e-4a52-8f4c-2f2a5d1c9e33",
      "url": "https://integracao.cliente.com.br/pedidos",
      "statuses": ["SHIPPED", "DELIVERED"],
      "active": true
    }
  ],
  "pagination": { "page": 1, "pageSize": 20, "total": 1, "totalPages": 1 }
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | consulta feita | |

### FDD-CONTRATO-03: Trocar a secret

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/webhooks/:id/rotate-secret` (proposta)
- **Autorização:** qualquer usuário autenticado
- **Semântica:** gera uma secret nova. A antiga continua válida por 24 horas.

**Requisição**

Sem corpo.

**Resposta**

```json
{ "secret": "exemplo-de-secret-nova" }
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | secret trocada | |
| 404 | webhook não encontrado | `WEBHOOK_NOT_FOUND` |

### FDD-CONTRATO-04: Reprocessar falha permanente

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/admin/webhooks/dead-letter/:id/replay`
- **Autorização:** `ADMIN` ou `OPERATOR`
- **Semântica:** devolve o evento à outbox como pendente e registra em log quem fez a operação.

**Requisição**

Sem corpo.

**Resposta**

```json
{ "id": "4f7f0f52-0c8f-4b0e-9d0b-6b6f1c0a7d21", "status": "PENDING" }
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 202 | evento recolocado na outbox (proposta) | |
| 403 | usuário sem papel permitido | `FORBIDDEN` |

### FDD-CONTRATO-05: Aviso enviado ao cliente

- **Tipo:** webhook
- **Rota ou assinatura:** `POST` na URL cadastrada
- **Autorização:** assinatura HMAC-SHA256 do corpo, no header `X-Signature`
- **Semântica:** o cliente pode receber o mesmo evento mais de uma vez e deve descartar repetições pelo `X-Event-Id`. Outros headers: `X-Timestamp`, `X-Webhook-Id` e `Content-Type: application/json`. Limite de 64 KB.

**Requisição**

```json
{
  "event_id": "9a1f6f0e-3a57-4a8e-8a53-5d8a0c6f7b10",
  "event_type": "order.status_changed",
  "timestamp": "2025-01-10T12:00:00.000Z",
  "order_id": "c5a2d3b4-7e6f-4c1a-9b8d-2e3f4a5b6c7d",
  "order_number": "ORD-000123",
  "from_status": "PROCESSING",
  "to_status": "SHIPPED",
  "customer_id": "7d0f3c1e-52b7-4a53-9f0e-0f4f4f0f8a11",
  "total_cents": 15990,
  "items": [{ "product_id": "e1d2c3b4-a5f6-4789-9abc-def012345678", "quantity": 2 }]
}
```

---

## 6. Erros, exceções e fallback

### Matriz de erros previstos

| ID | Código | HTTP | Condição | Tratamento |
| --- | --- | --- | --- | --- |
| FDD-ERRO-01 | `WEBHOOK_NOT_FOUND` | 404 | webhook inexistente | responde o erro, sem efeito |
| FDD-ERRO-02 | `VALIDATION_ERROR` | 400 | URL sem https ou campo inválido | responde o erro, com a lista de campos |
| FDD-ERRO-03 | `WEBHOOK_PAYLOAD_TOO_LARGE` (proposta) | não se aplica | payload acima de 64 KB | não envia e registra o erro |

### Estratégias de resiliência

- **FDD-RES-01 (timeout):** 30 segundos por chamada.
- **FDD-RES-02 (retry e backoff):** 5 tentativas, com intervalos de 1 minuto, 5 minutos, 30 minutos, 2 horas e 6 horas.
- **FDD-RES-03 (fallback):** depois do limite, o evento fica em `webhook_dead_letter` até um reprocessamento manual.

- **FDD-RES-05 (limite de envios):** no máximo 10 chamadas por minuto para cada cliente. O excedente espera o minuto seguinte.

### Invariantes

- **FDD-RES-04:** o payload reflete sempre o estado atual do pedido no momento do envio.

---

## 7. Observabilidade

**Métricas**
- **FDD-OBS-01:** `webhook_deliveries_total` (contador, por resultado) (proposta): quantos envios deram certo ou falharam.

**Logs**
- **FDD-OBS-02:** `webhook_replay_requested`, nível info, com o usuário e o evento. A secret nunca pode ser registrada.

**Tracing**
- **FDD-OBS-03:** o `X-Event-Id` liga a mudança de status a cada envio (proposta). O projeto não tem ferramenta de tracing.

---

## 8. Dependências e compatibilidade

| ID | Componente | Versão | Observação |
| --- | --- | --- | --- |
| FDD-DEP-01 | MySQL | 8.0 | já usado pelo projeto |

**Configuração**

| ID | Parâmetro | Valor padrão | Uso |
| --- | --- | --- | --- |
| FDD-CFG-01 | `WEBHOOK_TIMEOUT_MS` (proposta) | 30000 | limite de cada chamada |

---

## 9. Critérios de aceite técnicos

- [ ] **FDD-ACEITE-01:** uma chamada sem resposta em 30 segundos é registrada como falha (cobre FDD-FLUXO-02).
- [ ] **FDD-ACEITE-02:** uma falha ao gravar o evento desfaz a mudança de status (cobre FDD-FLUXO-01).
- [ ] **FDD-ACEITE-03:** um usuário `OPERATOR` consegue reprocessar um evento (cobre FDD-CONTRATO-04).

---

## 10. Riscos e mitigação

### FDD-RISCO-01: Um cliente lento atrasa os demais
- **Probabilidade:** média (inferido)
- **Impacto:** alto (inferido), porque um único worker envia todos os eventos
- **Mitigação:** limite de 30 segundos por chamada
- **Plano de contingência:** Não definido na reunião

---

## 11. Integração com o sistema existente

### FDD-INT-01: `src/modules/orders/order.service.ts`
- **Hoje:** `changeStatus` muda o status, ajusta o estoque quando preciso e grava o histórico em uma transação.
- **Mudança:** chama a função de publicação do evento, passando o cliente da transação.

### FDD-INT-02: `src/shared/errors/http-errors.ts`
- **Hoje:** `NotFoundError` recebe o código de erro como parâmetro.
- **Mudança:** nenhuma. Basta chamar `NotFoundError` com o código `WEBHOOK_NOT_FOUND`.

### FDD-INT-03: `src/middlewares/auth.middleware.ts`
- **Hoje:** `requireRole` libera ou bloqueia uma rota conforme o papel.
- **Mudança:** nenhuma. É usado na rota de reprocessamento.

### FDD-INT-04: `src/modules/webhooks/webhook.service.ts`
- **Hoje:** já concentra as regras de cadastro de webhooks.
- **Mudança:** recebe também a troca de secret.

### FDD-INT-05: `src/server.ts`
- **Hoje:** inicia a API e encerra ao receber `SIGINT` ou `SIGTERM`.
- **Mudança:** nenhuma. Serve de modelo para o ponto de entrada do worker, que roda em outro processo.
