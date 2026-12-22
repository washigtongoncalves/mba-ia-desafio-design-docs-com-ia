# FDD: Webhooks de notificação de pedidos

Versão: 1.0
Data: 22/12/2026
Status: Em revisão
Responsável: Washigton Gonçalves
Revisores: Larissa (Tech Lead), Marcos (Product Manager), Bruno (Engenheiro Pleno, Pedidos), Diego (Engenheiro Sênior, Plataforma), Sofia (Engenheira de Segurança)

Itens marcados com "(proposta)" são escolhas deste documento, ainda não confirmadas pelo time. "(inferido)" indica dedução a partir das fontes. Os termos seguem o [glossário](../GLOSSARY.md): um **webhook** é o cadastro do cliente, uma **entrega** é o envio de um evento a um webhook, e uma **tentativa** é cada chamada dentro da entrega.

---

## 1. Contexto e motivação técnica

Clientes B2B consultam `GET /orders` de tempos em tempos para saber se um pedido mudou de status. Esta feature inverte o caminho: a plataforma chama o cliente quando o status muda.

O sistema atual é uma API Express com um só processo (`src/server.ts`) e sem tarefas em segundo plano. A mudança de status acontece em `changeStatus`, em `src/modules/orders/order.service.ts`, dentro de uma transação que atualiza o pedido, grava o histórico e às vezes ajusta o estoque.

A feature acrescenta três partes:

- um módulo `webhooks`, com a mesma divisão de `src/modules/customers`, para o cadastro, a consulta e a lógica das entregas;
- uma função que grava o evento na outbox, chamada por `changeStatus` na mesma transação;
- um processo worker, com ponto de entrada próprio ao lado de `src/server.ts`. Ele só inicia e encerra o processo: a lógica fica no módulo.

A proposta geral está no [RFC](./RFC.md), e o motivo de cada decisão, nos ADRs: [001](./adrs/ADR-001-outbox-no-mysql.md), [002](./adrs/ADR-002-worker-separado-com-polling.md), [003](./adrs/ADR-003-retry-com-backoff-e-dlq.md), [004](./adrs/ADR-004-entrega-at-least-once-com-x-event-id.md), [005](./adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md), [006](./adrs/ADR-006-reuso-dos-padroes-do-projeto.md) e [007](./adrs/ADR-007-payload-gravado-pronto-na-outbox.md).

---

## 2. Objetivos técnicos

- **FDD-OBJ-01:** fazer a primeira tentativa em menos de 10 segundos depois da mudança de status.
- **FDD-OBJ-02:** nunca confirmar uma mudança de status sem gravar o evento que um webhook ativo pediu, nem gravar evento de uma mudança desfeita.
- **FDD-OBJ-03:** entregar cada evento pelo menos uma vez, ou guardar a falha definitiva na DLQ. A exceção é a entrega cancelada porque o webhook foi desativado ou removido (FDD-PREM-03).
- **FDD-OBJ-04:** permitir que o cliente confirme a origem e a integridade de cada entrega.
- **FDD-OBJ-05:** manter as entregas independentes do ciclo de vida da API.

---

## 3. Escopo e exclusões

**Incluído**
- Cadastro, edição, remoção e listagem de webhooks, com filtro por status.
- Rotação da secret.
- Gravação do evento na outbox dentro de `changeStatus`.
- Worker com polling, retentativas, DLQ e reprocessamento por `ADMIN`.
- Histórico de entregas por webhook.

**Excluído**
- **FDD-EXC-01:** aviso por e-mail ao cliente quando o webhook falha. Adiado para uma próxima fase.
- **FDD-EXC-02:** painel visual para o cliente. É projeto separado, do time de frontend.
- **FDD-EXC-03:** limite de chamadas por cliente. Adiado: a equipe vai observar e decidir depois (FDD-ABERTO-05).
- **FDD-EXC-04:** arquivamento das linhas já entregues. Fora do escopo desta feature.
- **FDD-EXC-05:** vários workers em paralelo. Adiado, porque quebra a ordem por pedido.
- **FDD-EXC-06:** receber webhooks dos clientes. A feature só envia.

---

## 4. Fluxos detalhados e diagramas

```mermaid
sequenceDiagram
    participant U as Usuário da API
    participant P as Service de pedidos
    participant DB as MySQL
    participant W as Worker
    participant C as Cliente
    U->>P: muda o status do pedido
    P->>DB: atualiza pedido, histórico e outbox (uma transação)
    P-->>U: 200
    loop a cada 2 segundos
        W->>DB: busca e reserva entregas pendentes
        W->>C: POST assinado
        alt resposta 2xx
            W->>DB: DELIVERED
        else falha e ainda há retentativa
            W->>DB: PENDING, com próximo horário
        else falha na última
            W->>DB: FAILED e cópia na DLQ
        end
    end
```

Estados de uma entrega na outbox:

| Estado | Significado | Próximo |
| --- | --- | --- |
| `PENDING` | Aguarda a primeira tentativa ou a próxima retentativa | `PROCESSING`, `CANCELLED` |
| `PROCESSING` | Reservada pelo worker | `DELIVERED`, `PENDING`, `FAILED`, `CANCELLED` |
| `DELIVERED` | Entregue | Final |
| `FAILED` | Falha definitiva, com cópia na DLQ | `PENDING`, só por reprocessamento |
| `CANCELLED` (proposta) | O webhook foi desativado ou removido | Final |

### FDD-FLUXO-01: Criação do evento na outbox

1. `changeStatus` valida a transição, atualiza o pedido, ajusta o estoque e grava o histórico. Em relação a hoje, mudam duas coisas: a atualização vem antes do estoque e exige que o status ainda seja o que foi lido (FDD-DEP-05).
2. Depois disso, na mesma transação, chama a função do FDD-CONTRATO-10, passando a transação, o pedido e os dois status.
3. A função busca os webhooks ativos do cliente do pedido e fica com os que pediram o novo status. Se não sobrar nenhum, termina sem gravar nada.
4. Gera um `event_id` (UUID) e o horário do evento, uma vez só, e monta o payload do FDD-CONTRATO-09 como texto.
5. Grava uma linha `PENDING` por webhook, todas com o mesmo `event_id` e o mesmo payload (proposta, FDD-PREM-01). O próximo horário de tentativa é o atual.
6. A transação confirma tudo ou desfaz tudo.

**Variações e falhas**
- Erro ao gravar na outbox: a transação é desfeita, o status não muda e a API responde 500.
- Payload acima de 64 KB (65.536 bytes em UTF-8): a mudança de status segue. A linha nasce `FAILED`, com cópia na DLQ e log de erro, e nada é enviado (proposta).
- Outra requisição mudou o pedido antes: a API responde 409, e nenhum evento é gravado (FDD-ERRO-15).
- Criação de pedido: não gera evento, porque não é mudança de status e não passa por `changeStatus`.

### FDD-FLUXO-02: Processamento pelo worker

1. A cada 2 segundos, o worker busca as entregas que já podem sair, das mais antigas para as mais novas, em lote pequeno: as `PENDING` com horário vencido e as `PROCESSING` com reserva vencida. Também busca quando uma entrega termina e libera uma vaga, e logo depois de um lote que fez ao menos uma reserva, descartou alguma entrega pelo limite do webhook e ainda deixou vaga no total. Sem essa última regra, cada webhook parado somaria 2 segundos de atraso aos demais. Nunca há duas buscas ao mesmo tempo (proposta, exceto o intervalo, a ordem e o lote pequeno).
2. A consulta já deixa de fora os webhooks no limite de entregas simultâneas e os pares de pedido e webhook com entrega em andamento, ou seja, `PROCESSING` com reserva ainda válida. Se o filtro viesse depois, um webhook parado com muitas pendências ocuparia o lote inteiro. Do resultado, fica só a entrega mais antiga de cada par. As outras esperam uma próxima busca, o que evita que duas mudanças do mesmo pedido saiam juntas ou trocadas (proposta).
3. Percorre o lote na ordem. Para cada entrega, se há vaga no total e no webhook, faz a reserva com uma atualização condicional: ela só passa a `PROCESSING` se ainda estiver como foi lida. A reserva grava um código, o prazo e soma 1 ao contador de tentativas. O total conta só as chamadas do processo atual, para que as reservas de um worker que caiu não parem as entregas. Quem não consegue vaga é descartado do lote e volta na próxima busca (proposta).
4. Lê o webhook. Se foi desativado ou removido, a entrega vira `CANCELLED`.
5. Assina o corpo com a secret do webhook, confere se o endereço é público e envia o POST do FDD-CONTRATO-09, sem seguir redirecionamentos (proposta). Nenhuma transação de banco fica aberta durante a chamada.
6. Grava a tentativa e o novo estado em uma transação curta, só se o código de reserva ainda for o seu. Depois segue o FDD-FLUXO-03.
7. As chamadas correm em paralelo. A busca seguinte não espera por elas (proposta).

A chamada usa `https.request`, que não segue redirecionamento, com `AbortSignal.timeout` e uma função `lookup` própria, que recusa IP não público antes de conectar. O Node chama essa função com `all: true`, então ela recebe e devolve uma lista, e basta um IP não público para recusar. Não público quer dizer loopback, rede privada, link-local, multicast ou faixa reservada, em IPv4 e em IPv6. Se a URL traz o IP escrito direto, o Node não chama `lookup`, então esse caso precisa de uma conferência à parte (proposta).

**Variações e falhas**
- Endereço que não é público: não conecta, e a tentativa falha com `WEBHOOK_URL_NOT_ALLOWED`.
- Worker cai durante a chamada: a reserva vence, e a entrega volta a ser buscada. O cliente pode receber de novo o mesmo evento.
- Reserva vencida já na sexta tentativa: a entrega vai direto para a DLQ, sem nova chamada, com o motivo `WEBHOOK_DELIVERY_FAILED` (proposta).
- Resposta chega depois de a reserva vencer: o resultado não é gravado, porque o código mudou.
- Encerramento (`SIGTERM`): o worker para de buscar, espera as chamadas em andamento por até 15 segundos, que é o timeout mais uma folga para gravar o resultado, e só então desconecta do banco (proposta).
- Banco fora do ar: registra o erro e tenta no próximo ciclo, sem encerrar o processo (proposta).

### FDD-FLUXO-03: Retentativas

1. Resposta 2xx encerra a entrega como `DELIVERED`. Qualquer outro resultado é falha: outro status, redirecionamento, erro de rede ou de TLS, ou nenhuma resposta em 10 segundos (proposta, exceto o tempo).
2. Com menos de 6 tentativas, a entrega volta para `PENDING`, com o próximo horário contado a partir do fim da tentativa que falhou:

| Falhou a tentativa | Espera | Tempo desde a primeira falha |
| --- | --- | --- |
| 1 | 1 minuto | 1 min |
| 2 | 5 minutos | 6 min |
| 3 | 30 minutos | 36 min |
| 4 | 2 horas | 2 h 36 min |
| 5 | 12 horas | 14 h 36 min |

3. Se a sexta tentativa falhar, segue o FDD-FLUXO-04.

A equipe fechou "5 tentativas". Este documento lê isso como 1 tentativa e até 5 retentativas (FDD-ABERTO-06).

**Variações e falhas**
- Outro evento do mesmo pedido fica pronto enquanto este aguarda: ele sai normalmente e pode chegar antes (FDD-ABERTO-04).
- URL ou secret trocada durante a espera: a próxima tentativa usa os valores atuais do webhook (proposta).

### FDD-FLUXO-04: DLQ e reprocessamento

1. Na falha definitiva, a mesma transação marca a entrega como `FAILED` e cria um item na DLQ com o payload, o motivo e o horário.
2. Um `ADMIN` lista os itens (FDD-CONTRATO-07) e pede o reprocessamento de um deles (FDD-CONTRATO-08).
3. Em uma transação, a API marca o item como reprocessado, com quem pediu e quando, e devolve a entrega para `PENDING`. O contador de tentativas volta a zero, começa um ciclo novo, e o `event_id` é o mesmo (proposta).
4. O worker trata a entrega como qualquer outra.

**Variações e falhas**
- O ciclo novo também falha: cria outro item na DLQ. O antigo fica como registro.
- Dois pedidos de reprocessamento do mesmo item: só o primeiro vale, por atualização condicional. O segundo recebe 409.
- Webhook desativado ou removido, ou payload acima do limite: 409, e nada muda.

### FDD-FLUXO-05: Ciclo de vida do webhook e da secret

1. No cadastro, a API confere o cliente, a URL e a lista de status, gera a secret com 32 bytes aleatórios e a grava cifrada. O valor aparece só nesta resposta (proposta).
2. Na rotação, a secret atual passa a ser a anterior, válida por mais 24 horas, e uma nova é gerada e devolvida. Vale também para webhook desativado (proposta). A gravação é uma atualização condicional: só acontece se não houver secret anterior ainda válida.
3. Enquanto as duas valem, cada entrega leva as duas assinaturas (proposta, FDD-PREM-14). Vencidas as 24 horas, o worker ignora a anterior.
4. Ao desativar ou remover, as entregas `PENDING` do webhook viram `CANCELLED` na mesma transação. A remoção marca a linha e mantém o histórico (proposta).

**Variações e falhas**
- Nova rotação antes de as 24 horas acabarem, ou duas ao mesmo tempo: só a primeira vale, e a outra recebe 409. Aceitar a segunda encerraria antes da hora a secret que o cliente ainda usa (proposta, FDD-PREM-18).
- Reativar um webhook não recupera entregas canceladas (proposta).

### Modelo de dados

Os nomes seguem o padrão de `prisma/schema.prisma`: UUID em `Char(36)`, campos em `camelCase` e tabela em `snake_case`. Vieram da reunião:

- os nomes `webhook_outbox` e `webhook_dead_letter`, e o `id` em UUID;
- url, secret, cliente, estado ativo e lista de status no cadastro;
- o identificador do evento, em UUID;
- os estados pendente, processando, falhou e entregue, com índice no status e na data de criação;
- o payload pronto na outbox, e payload, motivo e horário na DLQ.

Tipos, os outros nomes e o que não está nessa lista são (proposta).

#### FDD-DADO-01: `webhooks`

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | `Char(36)` | Chave, UUID. Vai no header `X-Webhook-Id` |
| `customerId` | `Char(36)` | Chave estrangeira para `customers`, com índice |
| `url` | `VarChar(2048)` | Só https |
| `statuses` | `Json` | Lista de valores de `OrderStatus`, sem `PENDING` |
| `active` | `Boolean` | Padrão `true` |
| `secretEncrypted` | `VarChar(255)` | Secret atual, cifrada |
| `previousSecretEncrypted` | `VarChar(255)`, opcional | Secret anterior, cifrada |
| `previousSecretExpiresAt` | `DateTime`, opcional | Fim das 24 horas |
| `deletedAt` | `DateTime`, opcional | Remoção sem apagar a linha |
| `createdAt`, `updatedAt` | `DateTime` | Como nas outras tabelas |

#### FDD-DADO-02: `webhook_outbox`

Uma linha por entrega.

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | `Char(36)` | Chave, UUID. Identifica a entrega |
| `eventId` | `Char(36)` | Igual em todas as entregas do mesmo evento, com índice |
| `webhookId` | `Char(36)` | Chave estrangeira para `webhooks`. Índice com `createdAt`, para o histórico |
| `orderId` | `Char(36)` | Sem chave estrangeira: um pedido apagado não apaga a entrega |
| `payload` | `MediumText` | Texto exato que será assinado e enviado. O tipo `Json` do MySQL poderia mudar a ordem dos campos, e `Text` não comporta 64 KB completos |
| `status` | Enum | Os estados da seção 4 |
| `attempts` | `Int` | Tentativas do ciclo atual |
| `cycle` | `Int` | 1 na criação, soma 1 a cada reprocessamento |
| `nextAttemptAt` | `DateTime` | Índice com `status` e `createdAt`, para a busca do worker |
| `reservationId`, `reservedUntil` | `Char(36)`, `DateTime`, opcionais | Reserva do worker |
| `createdAt`, `deliveredAt` | `DateTime` | `deliveredAt` é opcional |

#### FDD-DADO-03: `webhook_delivery_attempts`

Uma linha por tentativa concluída, para o histórico.

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | `Char(36)` | Chave, UUID |
| `outboxId` | `Char(36)` | Chave estrangeira para a entrega, com índice |
| `cycle`, `number` | `Int` | Ciclo e número da tentativa, a partir de 1 |
| `startedAt`, `durationMs` | `DateTime`, `Int` | Início e tempo de resposta |
| `responseStatus` | `Int`, opcional | Vazio quando não houve resposta |
| `responseBody` | `Text`, opcional | Cortado em 1 KB |
| `errorCode` | `VarChar(64)`, opcional | Código da matriz de erros |

#### FDD-DADO-04: `webhook_dead_letter`

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | `Char(36)` | Chave, UUID. Usado no reprocessamento |
| `outboxId` | `Char(36)` | Chave estrangeira para a entrega, com índice |
| `payload` | `MediumText` | Cópia do que seria enviado |
| `reason` | `VarChar(64)` | Código da matriz de erros |
| `failedAt` | `DateTime` | Com índice, para a listagem |
| `replayedAt`, `replayedById` | `DateTime`, `Char(36)`, opcionais | Quem reprocessou e quando |

---

## 5. Contratos públicos

A API fica sob `/api/v1`, como em `src/app.ts`, com campos em `camelCase` e autenticação por JWT. A reunião citou as rotas sem esse prefixo. O payload enviado ao cliente usa `snake_case`, como Diego definiu.

Todos os endpoints podem responder 401 (FDD-ERRO-12) e, com dados em formato errado, 400 `VALIDATION_ERROR` (FDD-ERRO-11). Um corpo que nem é JSON válido responde 500, como no resto da API hoje. As tabelas abaixo listam só o que é próprio de cada um. Nomes de campos, status HTTP, paginação e respostas de exemplo que a reunião não citou são (proposta).

### FDD-CONTRATO-01: Cadastrar webhook

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/webhooks`
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** cria o webhook ativo e devolve a secret, que não aparece em nenhuma outra leitura. Repetir a chamada cria outro webhook. `statuses` tem ao menos um valor, sem repetição, e recusa `PENDING`, porque nenhuma mudança leva a esse status (proposta, FDD-PREM-02)

**Requisição**

```json
{
  "customerId": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
  "url": "https://integracao.cliente.example/pedidos",
  "statuses": ["SHIPPED", "DELIVERED"]
}
```

**Resposta**

```json
{
  "id": "b4a1f1de-6d5a-4f0e-8a43-0f3c5e0c7a21",
  "customerId": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
  "url": "https://integracao.cliente.example/pedidos",
  "statuses": ["SHIPPED", "DELIVERED"],
  "active": true,
  "secret": "exemplo-de-secret",
  "previousSecretExpiresAt": null,
  "createdAt": "2026-01-15T12:00:00.000Z",
  "updatedAt": "2026-01-15T12:00:00.000Z"
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 201 | Webhook criado | |
| 400 | A URL não é https ou não é válida | `WEBHOOK_INVALID_URL` |
| 404 | O cliente não existe | `NOT_FOUND` |

### FDD-CONTRATO-02: Listar webhooks de um cliente

- **Tipo:** endpoint
- **Rota ou assinatura:** `GET /api/v1/webhooks?customerId={uuid}&page=1&pageSize=20`
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** `customerId` é obrigatório. Não mostra webhooks removidos nem secrets. A paginação é a de `src/shared/http/response.ts`

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "data": [
    {
      "id": "b4a1f1de-6d5a-4f0e-8a43-0f3c5e0c7a21",
      "customerId": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
      "url": "https://integracao.cliente.example/pedidos",
      "statuses": ["SHIPPED", "DELIVERED"],
      "active": true,
      "previousSecretExpiresAt": null,
      "createdAt": "2026-01-15T12:00:00.000Z",
      "updatedAt": "2026-01-15T12:00:00.000Z"
    }
  ],
  "pagination": { "page": 1, "pageSize": 20, "total": 1, "totalPages": 1 }
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | Lista devolvida, mesmo vazia | |

### FDD-CONTRATO-03: Editar webhook

- **Tipo:** endpoint
- **Rota ou assinatura:** `PATCH /api/v1/webhooks/{id}`
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** altera `url`, `statuses` e `active`, todos opcionais. Trocar `statuses` só vale para eventos novos. `active: false` cancela as entregas pendentes (FDD-FLUXO-05). Repetir a chamada dá o mesmo resultado

**Requisição**

```json
{
  "statuses": ["PAID", "SHIPPED", "DELIVERED"],
  "active": true
}
```

**Resposta**

```json
{
  "id": "b4a1f1de-6d5a-4f0e-8a43-0f3c5e0c7a21",
  "customerId": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
  "url": "https://integracao.cliente.example/pedidos",
  "statuses": ["PAID", "SHIPPED", "DELIVERED"],
  "active": true,
  "previousSecretExpiresAt": null,
  "createdAt": "2026-01-15T12:00:00.000Z",
  "updatedAt": "2026-01-16T09:30:00.000Z"
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | Webhook alterado | |
| 400 | A URL nova não é https ou não é válida | `WEBHOOK_INVALID_URL` |
| 404 | O webhook não existe ou foi removido | `WEBHOOK_NOT_FOUND` |

### FDD-CONTRATO-04: Remover webhook

- **Tipo:** endpoint
- **Rota ou assinatura:** `DELETE /api/v1/webhooks/{id}`
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** marca o webhook como removido e cancela as entregas pendentes (proposta, FDD-PREM-03). Repetir a chamada responde 404

**Requisição**

Sem corpo.

**Resposta**

Sem corpo.

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 204 | Webhook removido | |
| 404 | O webhook não existe ou já foi removido | `WEBHOOK_NOT_FOUND` |

### FDD-CONTRATO-05: Rotacionar a secret

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/webhooks/{id}/rotate-secret` (nome: proposta)
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** gera uma secret nova e a devolve só nesta resposta. A anterior vale por mais 24 horas, e uma nova rotação só é aceita depois disso (proposta, FDD-PREM-18)

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "id": "b4a1f1de-6d5a-4f0e-8a43-0f3c5e0c7a21",
  "secret": "exemplo-de-secret-nova",
  "previousSecretExpiresAt": "2026-01-17T09:30:00.000Z"
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | Secret trocada | |
| 404 | O webhook não existe ou foi removido | `WEBHOOK_NOT_FOUND` |
| 409 | A secret anterior ainda está nas 24 horas | `WEBHOOK_ROTATION_IN_PROGRESS` |

### FDD-CONTRATO-06: Consultar o histórico de entregas

- **Tipo:** endpoint
- **Rota ou assinatura:** `GET /api/v1/webhooks/{id}/deliveries`
- **Autorização:** qualquer usuário autenticado (FDD-ABERTO-01)
- **Semântica:** devolve as 100 entregas mais recentes, da mais nova para a mais antiga, cada uma com suas tentativas (proposta, FDD-PREM-11). Não tem paginação. Continua respondendo depois que o webhook é removido (proposta)

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "data": [
    {
      "id": "0a6d3c1e-52f7-4c7b-9a51-6f1f0c9b8d44",
      "eventId": "f1a7c0b2-8e64-4d0b-b0a5-3c9d2e7f6a18",
      "status": "DELIVERED",
      "payload": {
        "event_id": "f1a7c0b2-8e64-4d0b-b0a5-3c9d2e7f6a18",
        "event_type": "order.status_changed",
        "timestamp": "2026-01-16T10:00:00.000Z",
        "order_id": "3d9b7a10-1c2f-4a7e-8d55-90b1e6c4f233",
        "order_number": "ORD-000123",
        "from_status": "PROCESSING",
        "to_status": "SHIPPED",
        "customer_id": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
        "total_cents": 15990
      },
      "createdAt": "2026-01-16T10:00:00.000Z",
      "deliveredAt": "2026-01-16T10:01:12.500Z",
      "attempts": [
        {
          "cycle": 1,
          "number": 1,
          "startedAt": "2026-01-16T10:00:01.400Z",
          "durationMs": 10000,
          "responseStatus": null,
          "responseBody": null,
          "errorCode": "WEBHOOK_DELIVERY_TIMEOUT"
        },
        {
          "cycle": 1,
          "number": 2,
          "startedAt": "2026-01-16T10:01:12.300Z",
          "durationMs": 180,
          "responseStatus": 200,
          "responseBody": "ok",
          "errorCode": null
        }
      ]
    }
  ]
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | Histórico devolvido, mesmo vazio | |
| 404 | O webhook nunca existiu | `WEBHOOK_NOT_FOUND` |

### FDD-CONTRATO-07: Listar a DLQ (proposta)

- **Tipo:** endpoint
- **Rota ou assinatura:** `GET /api/v1/admin/webhooks/dead-letter?page=1&pageSize=20`
- **Autorização:** papel `ADMIN`
- **Semântica:** lista os itens, do mais novo para o mais antigo, incluindo os já reprocessados. Sem este endpoint, o administrador não teria como descobrir o identificador que o reprocessamento pede

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "data": [
    {
      "id": "c8e2f7a4-0b1d-4e39-a6c2-71d5b3f09e66",
      "deliveryId": "5b7e9d20-4f3a-4b18-8c60-2ad1e4c7f905",
      "webhookId": "b4a1f1de-6d5a-4f0e-8a43-0f3c5e0c7a21",
      "eventId": "9c4d1b7a-2e5f-4a80-b3c6-d8f7e0a1524b",
      "reason": "WEBHOOK_DELIVERY_FAILED",
      "failedAt": "2026-01-17T00:36:40.000Z",
      "replayedAt": null,
      "replayedById": null
    }
  ],
  "pagination": { "page": 1, "pageSize": 20, "total": 1, "totalPages": 1 }
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 200 | Lista devolvida, mesmo vazia | |
| 403 | O usuário não é `ADMIN` | `FORBIDDEN` |

### FDD-CONTRATO-08: Reprocessar um item da DLQ

- **Tipo:** endpoint
- **Rota ou assinatura:** `POST /api/v1/admin/webhooks/dead-letter/{id}/replay`
- **Autorização:** papel `ADMIN`
- **Semântica:** devolve a entrega à outbox como pendente e registra quem pediu. A entrega acontece depois, pelo worker. Cada item só pode ser reprocessado uma vez (proposta, FDD-PREM-10)

**Requisição**

Sem corpo.

**Resposta**

```json
{
  "id": "c8e2f7a4-0b1d-4e39-a6c2-71d5b3f09e66",
  "deliveryId": "5b7e9d20-4f3a-4b18-8c60-2ad1e4c7f905",
  "eventId": "9c4d1b7a-2e5f-4a80-b3c6-d8f7e0a1524b",
  "status": "PENDING",
  "replayedAt": "2026-01-17T11:00:00.000Z",
  "replayedById": "e21c5f3b-7a90-4d6e-9b12-48f0c3d7a655"
}
```

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 202 | Entrega devolvida à outbox | |
| 403 | O usuário não é `ADMIN` | `FORBIDDEN` |
| 404 | O item não existe | `WEBHOOK_DEAD_LETTER_NOT_FOUND` |
| 409 | O item já foi reprocessado | `WEBHOOK_ALREADY_REPLAYED` |
| 409 | O webhook está desativado ou removido | `WEBHOOK_INACTIVE` |
| 409 | O payload passa do limite | `WEBHOOK_PAYLOAD_TOO_LARGE` |

### FDD-CONTRATO-09: Entrega enviada ao cliente

- **Tipo:** webhook
- **Rota ou assinatura:** `POST {url do webhook}`
- **Autorização:** assinatura HMAC-SHA256 no header `X-Signature`
- **Semântica:** at-least-once. O cliente responde 2xx em até 10 segundos e descarta repetições pelo `X-Event-Id`. A ordem por pedido só vale enquanto nenhuma tentativa falha

**Requisição**

| Header | Valor |
| --- | --- |
| `Content-Type` | `application/json` |
| `X-Event-Id` | UUID do evento, igual em todas as tentativas. Se o cliente tem dois webhooks, é o mesmo nos dois (proposta, FDD-PREM-01) |
| `X-Webhook-Id` | Identificador do cadastro que recebeu o evento |
| `X-Timestamp` | Horário desta tentativa, em ISO 8601 (formato: proposta). Muda a cada tentativa |
| `X-Signature` | `sha256=` e o HMAC em hexadecimal. Durante a rotação, duas assinaturas completas, separadas por vírgula, primeiro a da secret nova: `sha256=aaa...,sha256=bbb...` (proposta) |

```json
{
  "event_id": "f1a7c0b2-8e64-4d0b-b0a5-3c9d2e7f6a18",
  "event_type": "order.status_changed",
  "timestamp": "2026-01-16T10:00:00.000Z",
  "order_id": "3d9b7a10-1c2f-4a7e-8d55-90b1e6c4f233",
  "order_number": "ORD-000123",
  "from_status": "PROCESSING",
  "to_status": "SHIPPED",
  "customer_id": "7f0c2a51-3b7e-4c55-9d1f-2f4c7d3a9b10",
  "total_cents": 15990
}
```

Regras para quem envia e para quem confere:

- a assinatura cobre os bytes exatos do corpo, sem reformatar o JSON;
- a chave do HMAC é o texto da secret, em UTF-8, como foi devolvido no cadastro ou na rotação (proposta);
- o cliente aceita se qualquer assinatura do header bater com a secret dele;
- quem recebe dois webhooks no mesmo sistema descarta repetições pelo par `X-Event-Id` e `X-Webhook-Id`. Só pelo primeiro, perderia a segunda entrega (proposta, FDD-PREM-01);
- `timestamp` é o horário da mudança de status, igual em todas as tentativas;
- os itens do pedido não vão. O cliente busca detalhes em `GET /api/v1/orders/{id}`.

**Resposta**

O corpo é ignorado, mas o primeiro 1 KB fica no histórico (proposta).

**Status**

| Status | Quando | Código de erro |
| --- | --- | --- |
| 2xx | Entrega concluída | |
| Outro | Falha, com retentativa | `WEBHOOK_DELIVERY_FAILED` |
| Sem resposta em 10 segundos | Falha, com retentativa | `WEBHOOK_DELIVERY_TIMEOUT` |

### FDD-CONTRATO-10: Função que grava o evento

- **Tipo:** função
- **Rota ou assinatura:** `publishWebhookEvent(tx, order, fromStatus, toStatus): Promise<void>`
- **Autorização:** uso interno, chamada só por `changeStatus`
- **Semântica:** faz os passos 3 a 5 do FDD-FLUXO-01 usando sempre a transação recebida. Não captura erros de banco: eles precisam desfazer a mudança de status. Não faz chamada de rede

---

## 6. Erros, exceções e fallback

### Matriz de erros previstos

Os códigos `WEBHOOK_NOT_FOUND`, `WEBHOOK_INVALID_URL` e `WEBHOOK_SECRET_REQUIRED` foram citados na reunião. Os demais com o prefixo são (proposta).

| ID | Código | HTTP | Condição | Tratamento |
| --- | --- | --- | --- | --- |
| FDD-ERRO-01 | `WEBHOOK_NOT_FOUND` | 404 | O webhook não existe ou foi removido. No histórico, só quando nunca existiu | Responde o erro |
| FDD-ERRO-02 | `WEBHOOK_INVALID_URL` | 400 | URL fora do formato ou sem https | Responde o erro. O service confere a URL, porque o middleware de validação sempre devolve `VALIDATION_ERROR` |
| FDD-ERRO-03 | `WEBHOOK_SECRET_REQUIRED` | não se aplica | O worker não consegue ler a secret do webhook | Conta como falha da tentativa e segue as retentativas, com log de erro (proposta) |
| FDD-ERRO-04 | `WEBHOOK_DEAD_LETTER_NOT_FOUND` | 404 | O item da DLQ não existe | Responde o erro |
| FDD-ERRO-05 | `WEBHOOK_ALREADY_REPLAYED` | 409 | O item já foi reprocessado | Responde o erro, sem mudar a entrega |
| FDD-ERRO-06 | `WEBHOOK_INACTIVE` | 409 | Reprocessamento de webhook desativado ou removido | Responde o erro, sem mudar a entrega |
| FDD-ERRO-07 | `WEBHOOK_PAYLOAD_TOO_LARGE` | 409 só no reprocessamento | Payload acima de 64 KB | Na gravação, vai direto para a DLQ. No reprocessamento, responde o erro |
| FDD-ERRO-08 | `WEBHOOK_DELIVERY_TIMEOUT` | não se aplica | Sem resposta em 10 segundos | Falha da tentativa, com retentativa |
| FDD-ERRO-09 | `WEBHOOK_DELIVERY_FAILED` | não se aplica | Resposta fora de 2xx, erro de rede ou de TLS | Falha da tentativa, com retentativa |
| FDD-ERRO-10 | `WEBHOOK_URL_NOT_ALLOWED` | não se aplica | O endereço do webhook aponta para a rede interna | Não conecta. Falha da tentativa, com retentativa |
| FDD-ERRO-11 | `VALIDATION_ERROR` | 400 | Corpo, parâmetro ou lista de status fora do formato | Comportamento atual do middleware |
| FDD-ERRO-12 | `UNAUTHORIZED` | 401 | Token ausente, inválido ou vencido | Comportamento atual |
| FDD-ERRO-13 | `FORBIDDEN` | 403 | Usuário sem o papel `ADMIN` nas rotas de administração | Comportamento atual do `requireRole` |
| FDD-ERRO-14 | `NOT_FOUND` | 404 | O cliente informado no cadastro não existe | Mesmo erro usado na criação de pedidos |
| FDD-ERRO-15 | `INVALID_STATUS_TRANSITION` | 409 | O pedido mudou de status enquanto a requisição era tratada | Desfaz a transação, sem evento (FDD-DEP-05) |
| FDD-ERRO-16 | `INTERNAL_SERVER_ERROR` | 500 | Falha ao gravar na outbox | Desfaz a mudança de status |
| FDD-ERRO-17 | `WEBHOOK_ROTATION_IN_PROGRESS` | 409 | Rotação pedida enquanto a secret anterior ainda vale | Responde o erro, sem gerar secret |

### Estratégias de resiliência

- **FDD-RES-01 (timeout):** 10 segundos por tentativa, contando a resolução do endereço e a conexão. O worker lê o status e até 1 KB do corpo, e então encerra a conexão. Se o status não chega a tempo, a tentativa falha. Se chega e só o corpo demora, vale o status (proposta, exceto o tempo).
- **FDD-RES-02 (retry e backoff):** até 5 retentativas, com esperas de 1 minuto, 5 minutos, 30 minutos, 2 horas e 12 horas (FDD-FLUXO-03).
- **FDD-RES-03 (fallback):** esgotadas as tentativas, a entrega vai para a DLQ e só sai por reprocessamento manual.
- **FDD-RES-04 (isolamento):** algumas entregas em paralelo no mesmo worker, com limite total e por webhook, e nunca duas do mesmo pedido para o mesmo webhook (proposta).
- **FDD-RES-05 (recuperação):** reserva com prazo de 30 segundos, maior que o timeout, para recuperar entregas de um worker que caiu (proposta).

### Invariantes

- **FDD-RES-06:** nenhum status muda sem o evento que um webhook ativo pediu, e nenhum evento existe para uma mudança desfeita.
- **FDD-RES-07:** nenhuma transação de banco fica aberta durante uma chamada ao cliente. A transação do Prisma expira em 5 segundos, e a chamada pode levar 10 (proposta).
- **FDD-RES-08:** a secret nunca aparece em log, em listagem nem em mensagem de erro (proposta).

---

## 7. Observabilidade

O projeto só tem logs, com Pino, e nenhuma ferramenta de métricas ou tracing. A reunião decidiu reaproveitar o Pino e não tratou de métricas nem de tracing. Por isso, as métricas saem dos logs, e o rastreamento usa identificadores (proposta). Nomes, níveis e limites abaixo também são (proposta).

**Métricas**
- **FDD-OBS-01:** `webhook_first_attempt_delay_ms` (distribuição): tempo entre o evento e a primeira tentativa. Mostra se cumprimos os 10 segundos.
- **FDD-OBS-02:** `webhook_attempts_total` (contador, por webhook e resultado): mostra quem está falhando e por quê.
- **FDD-OBS-03:** `webhook_attempt_duration_ms` (distribuição, por webhook): mostra clientes lentos.
- **FDD-OBS-04:** `webhook_outbox_pending` e `webhook_outbox_oldest_due_ms` (valores do momento): quantas entregas já podiam ter saído e há quanto tempo a mais antiga espera.
- **FDD-OBS-05:** `webhook_dead_letter_open` (valor do momento): itens da DLQ ainda não reprocessados.

**Logs**
- **FDD-OBS-06:** `webhook_event_published`, nível `info`, campos `eventId`, `orderId`, `fromStatus`, `toStatus` e quantidade de entregas. É escrito dentro da transação, então não prova que ela foi confirmada.
- **FDD-OBS-07:** `webhook_attempt_finished`, nível `info` no sucesso e `warn` na falha, campos `eventId`, `deliveryId`, `webhookId`, `orderId`, `cycle`, `attempt`, `durationMs`, `responseStatus`, `errorCode` e, na primeira tentativa do ciclo 1, o atraso desde o evento.
- **FDD-OBS-08:** `webhook_moved_to_dead_letter`, nível `error`, campos `deadLetterId`, `eventId`, `webhookId` e `reason`.
- **FDD-OBS-09:** `webhook_replay_requested`, nível `info`, campos `deadLetterId`, `eventId` e `userId`. É o registro para auditoria de quem reprocessou.
- **FDD-OBS-10:** `webhook_worker_snapshot`, nível `info`, uma vez por minuto, com os valores do FDD-OBS-04 e do FDD-OBS-05. Serve também de sinal de vida do worker.
- Nunca registrar: a secret, o valor de `X-Signature`, o corpo da resposta do cliente e a chave de cifra.

**Tracing**
- **FDD-OBS-11:** o `eventId` liga a gravação, todas as tentativas, a DLQ e o reprocessamento. O `orderId` liga esses registros ao log `http_request` da mudança de status, que traz o `requestId` e o caminho com o pedido. Cada tentativa equivale a um span: `startedAt` é o início, e `durationMs` é a duração.

**Alertas**
- **FDD-OBS-12:** entrega que já podia ter saído e espera há mais de 10 segundos.
- **FDD-OBS-13:** item novo na DLQ, ou `WEBHOOK_SECRET_REQUIRED` em qualquer tentativa.
- **FDD-OBS-14:** três minutos sem `webhook_worker_snapshot`, sinal de worker parado.

---

## 8. Dependências e compatibilidade

| ID | Componente | Versão | Observação |
| --- | --- | --- | --- |
| FDD-DEP-01 | Node.js | 20 ou superior | Já existe. As chamadas usam os módulos `https`, `crypto` e `dns` do próprio Node, sem biblioteca nova (proposta) |
| FDD-DEP-02 | MySQL | 8.0 | Já existe. Guarda a outbox, o histórico e a DLQ |
| FDD-DEP-03 | Prisma | 5.22.0 | Já existe. Precisa de uma migração com as quatro tabelas. O worker cria a própria instância |
| FDD-DEP-04 | Express, Zod, jsonwebtoken e Pino | 4.21.1, 3.23.8, 9.0.2 e 9.5.0 | Já existem, sem mudança de versão |

**Correções no código atual das quais a feature depende**

Não são requisitos da feature, mas sem elas uma garantia deste documento deixa de valer.

- **FDD-DEP-05:** `changeStatus` precisa atualizar o pedido só se o status ainda for o que foi lido, e responder 409 caso contrário. Hoje, mudanças simultâneas são todas aceitas, e cada uma geraria um evento diferente.
- **FDD-DEP-06:** o logger precisa esconder `secret` e `X-Signature`. Hoje os dois sairiam em claro.
- **FDD-DEP-07:** o cadastro público de usuário (`POST /api/v1/auth/register`) precisa deixar de aceitar o papel `ADMIN`. Hoje qualquer pessoa consegue o acesso que protege o reprocessamento. O pedido com `role: "ADMIN"` passa a responder 400, e novos administradores são criados direto no banco, como `prisma/seed.ts` já faz (proposta).

**Compatibilidade**
- **FDD-DEP-08:** nenhuma rota existente muda de formato. Mudam as respostas de duas: `PATCH /orders/:id/status` passa a responder 409 em disputas que hoje são aceitas, e 500 se a outbox falhar. `POST /auth/register` passa a recusar `ADMIN` (FDD-DEP-07).
- **FDD-DEP-09:** apagar um cliente que tem webhook, mesmo removido, responde 500, como já acontece hoje com cliente que tem pedido (inferido).
- **FDD-DEP-10:** a ordem de implantação é migração, API e worker. A chave do FDD-CFG-03 precisa existir antes, ou os dois processos não iniciam. Enquanto o worker não sobe, os eventos só se acumulam na outbox. Ao atualizar o worker, o antigo encerra antes de o novo subir, porque a ordem depende de haver só um (proposta).

**Configuração**

Nomes e valores que não vieram da reunião são (proposta). Os limites de paralelismo são um ponto de partida, porque o volume não é conhecido.

| ID | Parâmetro | Valor padrão | Uso |
| --- | --- | --- | --- |
| FDD-CFG-01 | `WEBHOOK_POLL_INTERVAL_MS` | 2000 | Intervalo do polling, definido na reunião |
| FDD-CFG-02 | `WEBHOOK_HTTP_TIMEOUT_MS` | 10000 | Tempo máximo de cada tentativa, definido na reunião |
| FDD-CFG-03 | `WEBHOOK_SECRET_ENCRYPTION_KEY` | sem padrão, obrigatória | Chave de 32 bytes em base64 para cifrar as secrets com AES-256-GCM. API e worker usam a mesma |
| FDD-CFG-04 | `WEBHOOK_BATCH_SIZE` | 20 | Entregas buscadas por vez |
| FDD-CFG-05 | `WEBHOOK_MAX_CONCURRENCY` | 10 | Entregas simultâneas no worker |
| FDD-CFG-06 | `WEBHOOK_MAX_CONCURRENCY_PER_WEBHOOK` | 2 | Entregas simultâneas para o mesmo webhook |

Os intervalos das retentativas, o limite de 64 KB e a reserva de 30 segundos ficam como constantes no código.

---

## 9. Critérios de aceite técnicos

Os testes precisam de um servidor local como cliente e de esperas de horas. Por isso, o worker recebe por parâmetro o relógio, a conferência de endereço e o certificado aceito, e os testes passam versões próprias. Nenhuma variável de ambiente afrouxa essas regras (proposta).

- [ ] **FDD-ACEITE-01:** mudar o status de um pedido cujo cliente tem um webhook ativo para o novo status grava uma linha `PENDING` com o payload do FDD-CONTRATO-09 (cobre FDD-FLUXO-01).
- [ ] **FDD-ACEITE-02:** se nenhum webhook do cliente pediu o status, nenhuma linha é gravada (cobre FDD-FLUXO-01).
- [ ] **FDD-ACEITE-03:** se a gravação na outbox falha, o pedido continua no status anterior, sem histórico novo nem mudança de estoque (cobre FDD-RES-06).
- [ ] **FDD-ACEITE-04:** três mudanças iguais e simultâneas do mesmo pedido resultam em um 200, dois 409 e um só `event_id` (cobre FDD-DEP-05).
- [ ] **FDD-ACEITE-05:** com o worker em dia, a primeira tentativa sai em menos de 10 segundos, mesmo com quatro outros webhooks que nunca respondem, cada um com mais pendências que o tamanho do lote (cobre FDD-OBJ-01 e FDD-RES-04).
- [ ] **FDD-ACEITE-06:** reiniciar a API durante uma entrega não a interrompe (cobre FDD-OBJ-05).
- [ ] **FDD-ACEITE-07:** um cliente que sempre responde 500 recebe 6 tentativas, com as esperas de 1 minuto, 5 minutos, 30 minutos, 2 horas e 12 horas, e depois a entrega está na DLQ (cobre FDD-FLUXO-03 e FDD-FLUXO-04).
- [ ] **FDD-ACEITE-08:** um cliente que não responde em 10 segundos gera uma tentativa com `WEBHOOK_DELIVERY_TIMEOUT` (cobre FDD-RES-01).
- [ ] **FDD-ACEITE-09:** encerrar o worker à força durante uma chamada faz a entrega ser tentada de novo depois de 30 segundos, com o mesmo `X-Event-Id` (cobre FDD-RES-05).
- [ ] **FDD-ACEITE-10:** a assinatura recebida é igual ao HMAC-SHA256 dos bytes do corpo com a secret do cadastro (cobre FDD-OBJ-04).
- [ ] **FDD-ACEITE-11:** depois da rotação, a entrega é validada com a secret nova e com a antiga. Passadas 24 horas, só com a nova (cobre FDD-FLUXO-05).
- [ ] **FDD-ACEITE-12:** cadastrar uma URL `http` responde 400 com `WEBHOOK_INVALID_URL` (cobre FDD-CONTRATO-01).
- [ ] **FDD-ACEITE-13:** um usuário `OPERATOR` recebe 403 ao listar a DLQ e ao reprocessar (cobre FDD-CONTRATO-07 e FDD-CONTRATO-08).
- [ ] **FDD-ACEITE-14:** o reprocessamento devolve a entrega à outbox com o mesmo `event_id` e registra o usuário que pediu. O segundo pedido para o mesmo item recebe 409 (cobre FDD-CONTRATO-08).
- [ ] **FDD-ACEITE-15:** a secret aparece só nas respostas de cadastro e de rotação, e em nenhuma linha de log dos testes (cobre FDD-RES-08).
- [ ] **FDD-ACEITE-16:** um cliente com dois webhooks para o mesmo status recebe duas entregas com o mesmo `X-Event-Id` e `X-Webhook-Id` diferentes. A falha de uma não repete a outra (cobre FDD-DADO-02).
- [ ] **FDD-ACEITE-17:** um webhook cujo nome resolve para um IP interno, ou cuja URL traz esse IP, não recebe conexão, e a tentativa falha com `WEBHOOK_URL_NOT_ALLOWED` (cobre FDD-ERRO-10).
- [ ] **FDD-ACEITE-18:** o histórico devolve no máximo 100 entregas, com payload, resultado, resposta e tempo de cada tentativa (cobre FDD-CONTRATO-06).
- [ ] **FDD-ACEITE-19:** um payload acima de 64 KB não impede a mudança de status, não gera chamada e aparece na DLQ com `WEBHOOK_PAYLOAD_TOO_LARGE` (cobre FDD-FLUXO-01).
- [ ] **FDD-ACEITE-20:** desativar ou remover um webhook passa as entregas `PENDING` dele para `CANCELLED`, e o histórico continua disponível (cobre FDD-FLUXO-05).
- [ ] **FDD-ACEITE-21:** um pedido que muda para `PAID`, `PROCESSING` e `SHIPPED` em sequência, com o cliente respondendo 200, gera três chamadas nessa ordem, e cada uma só começa depois que a anterior termina (cobre FDD-FLUXO-02).
- [ ] **FDD-ACEITE-22:** cadastrar um usuário com `role: "ADMIN"` em `POST /api/v1/auth/register` responde 400 (cobre FDD-DEP-07).
- [ ] **FDD-ACEITE-23:** dois pedidos de rotação simultâneos resultam em um 200 e um 409, e a secret que estava em uso continua valendo por 24 horas (cobre FDD-CONTRATO-05).

---

## 10. Riscos e mitigação

Probabilidade e impacto são (inferido) em todos os itens, porque a reunião não os estimou.

### FDD-RISCO-01: Um usuário cadastra webhook para o cliente errado e recebe pedidos de outra empresa
- **Probabilidade:** alta, porque o código não liga usuário a cliente
- **Impacto:** alto, por vazar dados comerciais
- **Mitigação:** resolver o FDD-ABERTO-01 antes de abrir o cadastro aos clientes
- **Plano de contingência:** desativar o webhook, rotacionar a secret e usar o histórico para saber o que foi enviado (proposta)

### FDD-RISCO-02: Mudanças simultâneas do mesmo pedido geram eventos duplicados
- **Probabilidade:** média. O defeito se repetiu em todas as rodadas do [teste](./research/estado-atual-do-codigo/deep-research.md), mas depende de requisições ao mesmo tempo
- **Impacto:** alto, porque os identificadores são diferentes e o cliente não consegue descartar
- **Mitigação:** entregar o FDD-DEP-05 antes da feature
- **Plano de contingência:** orientar o cliente a comparar pedido e status (proposta)

### FDD-RISCO-03: A secret aparece no log
- **Probabilidade:** alta sem o FDD-DEP-06, porque o logger atual não esconde o campo
- **Impacto:** alto, porque permite forjar entregas
- **Mitigação:** entregar o FDD-DEP-06 antes da feature e testar o FDD-ACEITE-15
- **Plano de contingência:** rotacionar as secrets expostas. A exposta ainda vale por 24 horas (FDD-ABERTO-02). Se isso não for aceitável, desativar o webhook

### FDD-RISCO-04: Alguém se cadastra como `ADMIN` e reprocessa entregas
- **Probabilidade:** alta sem o FDD-DEP-07, porque o cadastro de usuário é público
- **Impacto:** alto, porque permite repetir entregas aos clientes e ver quais falharam
- **Mitigação:** entregar o FDD-DEP-07 antes da feature
- **Plano de contingência:** bloquear as rotas de administração na borda da rede (proposta)

### FDD-RISCO-05: Um webhook aponta para a rede interna
- **Probabilidade:** média, porque a única exigência é https
- **Impacto:** alto, porque o histórico mostra parte da resposta
- **Mitigação:** conferir o IP em toda conexão, como descreve o FDD-FLUXO-02, e não seguir redirecionamentos (proposta)
- **Plano de contingência:** desativar o webhook e restringir a saída de rede do worker (proposta)

### FDD-RISCO-06: Clientes lentos ou parados atrasam entregas
- **Probabilidade:** alta, como no RFC-RISCO-01
- **Impacto:** alto. Cinco webhooks parados, com o limite de 2 cada, ocupam as 10 vagas. E um cliente com 50 mudanças em um minuto só fica em dia se responder em até 2,4 segundos
- **Mitigação:** FDD-RES-04, com acompanhamento pelo FDD-OBS-04
- **Plano de contingência:** aumentar os limites ou desativar o webhook parado (proposta)

### FDD-RISCO-07: O worker para e ninguém percebe
- **Probabilidade:** média, porque é um processo único
- **Impacto:** alto. Nenhuma entrega sai, embora nada se perca
- **Mitigação:** alerta do FDD-OBS-14 e reinício automático pelo ambiente (proposta)
- **Plano de contingência:** subir o worker de novo. As pendências saem em ordem de criação

### FDD-RISCO-08: A transação de `changeStatus` fica mais longa
- **Probabilidade:** média, porque ela ganha uma consulta e uma gravação
- **Impacto:** médio. Pedidos grandes já fazem dezenas de comandos, e o limite do Prisma é de 5 segundos
- **Mitigação:** consultar os webhooks por índice e gravar todas as linhas de uma vez (proposta)
- **Plano de contingência:** aumentar o tempo limite dessa transação (proposta)

### FDD-RISCO-09: Um valor duplicado quebra o middleware de erro
- **Probabilidade:** baixa, porque as tabelas novas só têm a chave primária como valor único
- **Impacto:** médio, com resposta 500 em HTML
- **Mitigação:** não criar outras restrições únicas nas tabelas novas (proposta)
- **Plano de contingência:** corrigir a leitura de `err.meta.target` em `src/middlewares/error.middleware.ts`

### FDD-RISCO-10: A outbox e o histórico crescem sem parar
- **Probabilidade:** alta com o tempo, porque o arquivamento ficou fora
- **Impacto:** médio, com consultas mais lentas
- **Mitigação:** índices do FDD-DADO-02 e leitura em lotes pequenos
- **Plano de contingência:** antecipar o arquivamento das linhas entregues há mais de 30 dias, ideia citada na reunião

### FDD-RISCO-11: As três sprints não bastam para o prazo da Atlas
- **Probabilidade:** média. As dependências e propostas deste documento não estavam na estimativa
- **Impacto:** alto, porque a Atlas falou em migrar para um concorrente
- **Mitigação:** refazer a estimativa com este documento e reservar pelo menos dois dias úteis para a revisão da Sofia
- **Plano de contingência:** entregar primeiro cadastro, outbox, worker e assinatura, e deixar o histórico para depois (proposta)

---

## 11. Integração com o sistema existente

### FDD-INT-01: `src/modules/orders/order.service.ts`
- **Hoje:** `changeStatus` abre uma transação, lê o pedido sem trava, valida, ajusta o estoque, atualiza pelo `id` e grava o histórico. As funções internas, como `debitStock`, já recebem a transação.
- **Mudança:** trocar a atualização do pedido por `updateMany`, filtrando por `id` e pelo status lido, e lançar `ConflictError` com o código `INVALID_STATUS_TRANSITION` se nenhuma linha mudar (FDD-DEP-05). Chamar a função do FDD-CONTRATO-10 depois de gravar o histórico e antes de reler o pedido. O objeto `order` já lido tem `id`, `orderNumber`, `customerId` e `totalCents`.
- **Cuidado:** a atualização condicional deve vir antes do ajuste de estoque. Assim, quem perde a disputa não mexe no estoque.

### FDD-INT-02: `src/modules/orders/order.status.ts`
- **Hoje:** define as transições permitidas.
- **Mudança:** nenhuma. A validação de `statuses` usa o mesmo enum `OrderStatus`, sem `PENDING`, que não é destino de nenhuma transição.

### FDD-INT-03: `src/shared/errors/http-errors.ts`
- **Hoje:** `NotFoundError` só recebe o nome do recurso e sempre usa `NOT_FOUND`. `BadRequestError` e `ConflictError` aceitam um código próprio.
- **Mudança:** nenhuma no arquivo. O módulo cria seus erros 404 a partir de `AppError` e usa as outras duas classes com códigos `WEBHOOK_`.

### FDD-INT-04: `src/middlewares/error.middleware.ts`
- **Hoje:** transforma `AppError` no formato `{ "error": { "code", "message", "details" } }`.
- **Mudança:** nenhuma. Os erros do módulo saem por ele.
- **Cuidado:** ele só atende a API. O worker precisa tratar e registrar os próprios erros. Veja também o FDD-RISCO-09.

### FDD-INT-05: `src/middlewares/validate.middleware.ts`
- **Hoje:** valida com Zod e devolve sempre `VALIDATION_ERROR`.
- **Mudança:** nenhuma. O schema da rota confere que `url` é um texto de até 2048 caracteres. O service aplica outro schema Zod, que exige https, e lança `WEBHOOK_INVALID_URL`.

### FDD-INT-06: `src/middlewares/auth.middleware.ts`
- **Hoje:** `authenticate` lê o JWT, e `requireRole` restringe por papel. `src/modules/users/user.routes.ts` mostra os dois juntos.
- **Mudança:** nenhuma. As rotas de webhook usam `authenticate`, e as de administração somam `requireRole('ADMIN')`.
- **Cuidado:** o token não diz a qual cliente o usuário pertence.

### FDD-INT-07: `src/modules/auth/auth.schemas.ts`
- **Hoje:** o cadastro público de usuário aceita `role: "ADMIN"`.
- **Mudança:** a correção do FDD-DEP-07.

### FDD-INT-08: `src/shared/logger/index.ts`
- **Hoje:** o Pino esconde `password`, `token` e parecidos, em um só nível de profundidade, e identifica tudo como `order-management-api`.
- **Mudança:** incluir `secret`, `*.secret` e o header `X-Signature` na lista do `redact` (FDD-DEP-06). O worker usa um logger filho com `component: "webhook-worker"` (proposta).

### FDD-INT-09: `src/config/env.ts`
- **Hoje:** valida as variáveis ao iniciar e encerra o processo se faltar alguma.
- **Mudança:** incluir as variáveis da seção 8 e atualizar o `.env.example`.
- **Cuidado:** o worker importa o mesmo arquivo, então também precisa de `JWT_SECRET`, mesmo sem usar.

### FDD-INT-10: `src/server.ts`
- **Hoje:** é o único ponto de entrada. No encerramento, desconecta o banco sem esperar o que está em andamento.
- **Mudança:** nenhuma. Serve de modelo para o ponto de entrada do worker, que ganha o script `worker` em `package.json`.
- **Cuidado:** não copiar o encerramento. O worker espera as chamadas em andamento (FDD-FLUXO-02).

### FDD-INT-11: `src/config/database.ts`
- **Hoje:** exporta `createPrismaClient` e uma instância pronta.
- **Mudança:** nenhuma. Por ser outro processo, o worker tem a própria instância ao importar o arquivo.

### FDD-INT-12: `src/app.ts` e `src/routes/index.ts`
- **Hoje:** `buildControllers` monta repository, service e controller de cada módulo, e `buildApiRouter` liga cada um ao seu caminho.
- **Mudança:** montar o módulo de webhooks do mesmo jeito e registrar os caminhos `/webhooks` e `/admin/webhooks`.

### FDD-INT-13: `prisma/schema.prisma`
- **Hoje:** tem as tabelas de usuários, clientes, produtos e pedidos. Itens e histórico são apagados junto com o pedido.
- **Mudança:** as quatro tabelas da seção 4 e uma migração nova.

### FDD-INT-14: `tests/setup.ts`
- **Hoje:** limpa as tabelas antes de cada teste, em ordem de dependência.
- **Mudança:** limpar as tabelas de webhook antes de `customers`. `tests/helpers/factories.ts` ganha uma função para criar webhooks (proposta).

---

## 12. Pontos em aberto

### Questões que podem mudar o desenho

As cinco primeiras estão no [RFC](./RFC.md), com a recomendação completa e quem responde.

- **FDD-ABERTO-01:** quem pode cadastrar webhook para qual cliente (RFC-QA-01)? O token não diz a qual cliente o usuário pertence. **Até a resposta:** qualquer usuário autenticado, como decidido na reunião. **Recomendação:** ligar usuário a cliente antes de abrir o cadastro aos clientes.
- **FDD-ABERTO-02:** o que a assinatura cobre, e como encerrar na hora uma secret vazada (RFC-QA-02)? Mudar depois quebra quem já integrou. **Até a resposta:** só o corpo é assinado, e a secret antiga vale 24 horas, como decidido. **Recomendação:** assinar também os headers de horário e de identificador do evento, e permitir encerrar a secret antiga na hora. Pelo desenho atual, só desativar o webhook interrompe o uso dela.
- **FDD-ABERTO-03:** quem corrige as mudanças simultâneas, e quando (RFC-QA-03)? **Até a resposta:** este documento conta com a correção do FDD-DEP-05.
- **FDD-ABERTO-04:** os eventos seguintes de um pedido esperam um anterior em retentativa (RFC-QA-04)? **Até a resposta:** não esperam (proposta).
- **FDD-ABERTO-05:** vamos limitar as chamadas por minuto (RFC-QA-05)? **Até a resposta:** sem limite por minuto. O FDD-CFG-06 limita só as simultâneas.
- **FDD-ABERTO-06:** são 5 ou 6 tentativas ao todo? A equipe disse "total 5 tentativas", mas os cinco intervalos e as quase 15 horas só cabem em 6. **Até a resposta:** 1 tentativa e até 5 retentativas (proposta). Com 5 ao todo, basta mudar o limite, e a janela cai para 2 h 36 min.

### Premissas a confirmar

A reunião não tratou destes pontos. A exceção é a FDD-PREM-19, que se afasta do que foi dito. O documento segue a premissa até alguém responder.

| ID | Premissa (proposta) | Onde entra | Quem confirma |
| --- | --- | --- | --- |
| FDD-PREM-01 | Uma entrega por webhook, com o mesmo identificador de evento. O cliente descarta repetições por webhook | FDD-FLUXO-01 | Diego |
| FDD-PREM-02 | O cadastro recusa `PENDING` na lista de status | FDD-CONTRATO-01 | Marcos |
| FDD-PREM-03 | Desativar ou remover cancela as entregas pendentes e mantém o histórico | FDD-FLUXO-05 | Marcos |
| FDD-PREM-04 | A entrega continua mesmo se o pedido for apagado | FDD-DADO-02 | Bruno |
| FDD-PREM-05 | Só 2xx é sucesso. Redirecionamento é falha | FDD-FLUXO-03 | Diego |
| FDD-PREM-06 | A reserva de uma entrega vence em 30 segundos | FDD-RES-05 | Diego |
| FDD-PREM-07 | Entregas em paralelo no worker único: 10 no total e 2 por webhook | FDD-RES-04 | Diego |
| FDD-PREM-08 | Payload acima de 64 KB vai para a DLQ sem impedir a mudança de status | FDD-FLUXO-01 | Larissa e Sofia |
| FDD-PREM-09 | Existe um endpoint para listar a DLQ | FDD-CONTRATO-07 | Larissa |
| FDD-PREM-10 | O reprocessamento abre um ciclo novo, com o mesmo identificador, e o item fica na DLQ | FDD-FLUXO-04 | Diego |
| FDD-PREM-11 | O histórico conta entregas, não tentativas, e corta a resposta em 1 KB | FDD-CONTRATO-06 | Marcos |
| FDD-PREM-12 | Métricas saem dos logs, sem ferramenta nova | Seção 7 | Larissa |
| FDD-PREM-13 | A secret é cifrada com chave própria e só aparece no cadastro e na rotação | FDD-CFG-03 | Sofia |
| FDD-PREM-14 | O `X-Signature` tem o formato `sha256=...` e leva as duas assinaturas durante a rotação | FDD-CONTRATO-09 | Sofia |
| FDD-PREM-15 | O worker recusa endereços da rede interna | FDD-ERRO-10 | Sofia |
| FDD-PREM-16 | `WEBHOOK_SECRET_REQUIRED` é erro interno do worker, porque o cliente nunca envia a secret | FDD-ERRO-03 | Bruno |
| FDD-PREM-17 | O cliente vai no corpo do cadastro e na query da listagem | FDD-CONTRATO-01 e FDD-CONTRATO-02 | Larissa |
| FDD-PREM-18 | Uma nova rotação é recusada enquanto a secret anterior ainda vale | FDD-FLUXO-05 | Sofia |
| FDD-PREM-19 | Os erros genéricos que já existem ficam sem o prefixo `WEBHOOK_`, apesar da regra "pra tudo do módulo" | FDD-ERRO-11 a FDD-ERRO-14 | Larissa |
| FDD-PREM-20 | A rota de rotação se chama `rotate-secret` | FDD-CONTRATO-05 | Sofia |

Também não se sabe por quanto tempo guardar o histórico e a DLQ, nem o que fazer com um webhook que nunca responde. Nada disso impede a construção.
