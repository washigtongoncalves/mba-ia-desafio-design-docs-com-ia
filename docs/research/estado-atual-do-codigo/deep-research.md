# Deep Research: estado atual do código

**Título:** Estado atual do código da API de gestão de pedidos (OMS)
**Versão:** 1.0
**Data:** 22/12/2026
**Responsável:** Claude (IA), a pedido do autor do repositório

## 1. Contexto e Motivação

A empresa vai criar um sistema de webhooks que avisa os clientes B2B quando o status de um pedido muda. Três clientes pediram isso, e hoje eles consultam a lista de pedidos de tempos em tempos para descobrir mudanças ([09:00] Marcos). A reunião decidiu a arquitetura da feature contando com partes do código que já existem: a transação de mudança de status, as classes de erro, o logger, a autenticação e a estrutura de módulos.

Este documento descreve o que o código faz hoje e compara isso com o que a reunião supôs. Ele serve de base para a entrevista de ambiguidades, para os ADRs e para a seção "Integração com o sistema existente" do FDD.

**Resumo do que mais importa para a feature:**

1. A estrutura favorece a feature. Os módulos seguem o mesmo padrão, e a mudança de status acontece em um único método, dentro de uma transação.
2. Esse método aceita mudanças simultâneas do mesmo pedido. No teste, três requisições ao mesmo tempo geraram três registros da mesma mudança. Com a outbox, seriam três eventos para um fato só.
3. O middleware de erro quebra quando o banco acusa valor duplicado. A reunião contava com ele "sem precisar mudar nada" ([09:29] Bruno).
4. Nada no código liga um usuário a um cliente. Qualquer usuário autenticado enxerga e altera os dados de todos.
5. Não há nenhum código de webhook, outbox ou worker. Tudo isso será novo.

### Como o levantamento foi feito

O código foi lido por inteiro no commit `f180b46`. Depois, uma cópia temporária do projeto rodou com MySQL 8.0.32 em contêiner descartável e Node.js 24.15.0, para observar comportamentos que os testes não cobrem. O repositório não foi alterado. Os experimentos aparecem como E1 a E15, descritos em `docs/research/estado-atual-do-codigo/notas.md`.

| Marca | Significado |
| --- | --- |
| Caminho de arquivo | Está escrito no código |
| (E1), (E2)... | Foi observado ao rodar a cópia |
| `[R1]`, `[R2]`... | Vem de documentação externa, listada na seção 16 |
| (análise) | Dedução deste levantamento, não é decisão da equipe |

## 2. Fundamentos e Conceitos-Chave

### Entidades

Todas estão em `prisma/schema.prisma`.

| Entidade | O que é | Detalhe que importa |
| --- | --- | --- |
| `User` | Quem opera o sistema | Papel `ADMIN` ou `OPERATOR`. Sem ligação com `Customer` |
| `Customer` | Cliente que faz pedidos | Tem `document`, `phone` e `address`. E-mail único |
| `Product` | Item vendido | Preço em centavos, estoque em inteiro que aceita negativo |
| `Order` | Pedido | Número `ORD-000001`, status, valores em centavos, `customerId`, `createdById` |
| `OrderItem` | Item do pedido | Guarda o preço unitário do momento da compra |
| `OrderStatusHistory` | Registro de cada mudança | De qual status, para qual, quando, quem e motivo |
| `OrderNumberSequence` | Contador do número do pedido | Uma única linha, com `id` 1 |

Todas usam UUID em `Char(36)` como chave, menos `OrderNumberSequence`, que usa inteiro. A frase "Tudo é uuid" ([09:51] Larissa) vale para as entidades de negócio.

Há dois sentidos de "cliente" no projeto: o `Customer` da tabela e o usuário que acessa a API. A reunião menciona "usuários que representam o cliente" ([09:32] Marcos), mas o código não tem esse conceito (análise).

### Status do pedido

As mudanças permitidas ficam em `src/modules/orders/order.status.ts:3`.

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> PAID: baixa o estoque
    PENDING --> CANCELLED
    PAID --> PROCESSING
    PAID --> CANCELLED: devolve o estoque
    PROCESSING --> SHIPPED
    PROCESSING --> CANCELLED: devolve o estoque
    SHIPPED --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

São 7 mudanças possíveis. `DELIVERED` e `CANCELLED` são finais. O estoque só se mexe em três delas, embora a reunião descreva a baixa de estoque como parte de toda mudança ([09:04] Bruno).

## 3. Panorama e Abordagens Existentes

### Organização

| Pasta | Responsabilidade |
| --- | --- |
| `src/modules` | Um módulo por domínio: `auth`, `users`, `customers`, `products`, `orders` |
| `src/middlewares` | Autenticação, validação, log de requisição e tratamento de erro |
| `src/shared` | Classes de erro, paginação e logger |
| `src/config` | Variáveis de ambiente e cliente do Prisma |
| `src/routes` | Junta as rotas dos módulos |
| `prisma` | Schema, uma migration inicial e seed |
| `tests` | Testes de integração, fábricas de dados e limpeza do banco |

### Camadas de um módulo

| Arquivo | Faz | Não faz |
| --- | --- | --- |
| `routes` | Liga URL, autenticação, validação e controller | Regra de negócio |
| `schemas` | Define a entrada com Zod e exporta os tipos | |
| `controller` | Lê a requisição, chama o service, devolve o status HTTP | Acessar o banco |
| `service` | Regras e erros de negócio | Conhecer `req` e `res` |
| `repository` | Consultas do Prisma | Lançar erro de negócio |

O padrão que a reunião descreve ([09:27] Bruno) confere, com duas exceções:

- `auth` não tem repository e usa o de `users`.
- `OrderService` recebe o repository e também o `PrismaClient` (`src/modules/orders/order.service.ts:27`). Dentro das transações ele consulta o banco direto, sem passar pelo repository. O módulo de webhooks vai se ligar justamente a essa exceção.

O módulo mais simples para usar de modelo no CRUD de webhooks é `customers` (`src/modules/customers/customer.service.ts`). O modelo para transação é `orders` (análise).

## 4. Arquiteturas e Modelos de Aplicação

A aplicação é um único processo Node.js com Express, falando com um único banco MySQL. Não há fila, cache, tarefa agendada nem processo em segundo plano.

```mermaid
flowchart LR
    C[Quem chama a API] --> E[Express: JSON até 1 MB]
    E --> L[Log da requisição]
    L --> A[Autenticação JWT]
    A --> V[Validação Zod]
    V --> K[Controller]
    K --> S[Service]
    S --> R[Repository]
    R --> P[Prisma]
    S -. transações de orders .-> P
    P --> M[(MySQL 8.0)]
    A & V & K -. erro .-> X[Middleware de erro]
```

**Montagem.** `buildControllers` cria repositories, services e controllers à mão, sem biblioteca de injeção de dependência (`src/app.ts:26`). Um módulo novo entra em dois lugares: nessa função e em `buildApiRouter` (`src/routes/index.ts:21`), que também tem o tipo `Controllers`.

**Partida e parada.** `src/server.ts` sobe o servidor e trata `SIGINT` e `SIGTERM`. Na parada, ele chama `server.close`, mas não espera as requisições em andamento terminarem: desconecta o Prisma e encerra o processo (`src/server.ts:13`). Copiar esse trecho para o worker interromperia envios no meio (análise).

**Banco.** `src/config/database.ts` cria um `PrismaClient` por processo e o exporta pronto. Um segundo processo que importe esse arquivo ganha sua própria instância, como a reunião definiu ([09:30] Bruno).

**Ambiente.** O `docker-compose.yml` sobe só o MySQL. Não há Dockerfile, integração contínua nem configuração de deploy no repositório. Como a API roda em produção, e quantas instâncias existem, não dá para saber pelo código.

## 5. Estratégias, Algoritmos e Mecanismos

### Mudança de status

É o ponto de integração da feature: `changeStatus`, em `src/modules/orders/order.service.ts:126`. Tudo acontece em uma transação.

1. Lê o pedido com os itens. Se não existe, responde 404.
2. Recusa com 409 se o status já é o pedido ou se a mudança não é permitida.
3. De `PENDING` para `PAID`, confere e baixa o estoque. Se faltar, responde 422 e nada é gravado.
4. De `PAID` ou `PROCESSING` para `CANCELLED`, devolve o estoque.
5. Atualiza o status do pedido.
6. Grava a linha de histórico, com quem mudou e o motivo.
7. Lê o pedido de novo, com itens, histórico e cliente, e devolve.

A gravação na outbox cabe entre os passos 6 e 7, com o mesmo `tx` (análise). Nesse ponto já existem todos os campos que o payload pede ([09:43] Diego): identificador, número, status anterior e novo, cliente e total. O horário é a exceção: `changedAt` é preenchido ao gravar o histórico, e o código descarta o registro devolvido nesse passo. Ele só reaparece no pedido relido no passo 7.

**Custo da transação** (E14), contando `BEGIN` e `COMMIT`:

| Mudança | 1 item | 3 itens | 10 itens |
| --- | --- | --- | --- |
| Para `PAID` | 18 comandos | 24 | 45 |
| Para `PROCESSING`, `SHIPPED` ou `DELIVERED` | 14 | 14 | 14 |

A reunião chamou essa transação de "pesada" ([09:04] Bruno). Ela cresce com a quantidade de itens apenas quando mexe no estoque. O código não define prazo para a transação, então valem os padrões do Prisma 5.22.0: até 2000 ms de espera (`maxWait`) para começar e 5000 ms (`timeout`) para terminar [R1]. A inserção na outbox entra nessa conta.

### Mudanças simultâneas do mesmo pedido

O passo 1 é uma leitura comum. No isolamento padrão do InnoDB, `REPEATABLE READ` [R2], ela não trava as linhas lidas [R3]. Duas transações podem ler `PENDING`, e as duas passam pela conferência do passo 2.

| Experimento | Rodadas | Resultado em todas elas |
| --- | --- | --- |
| E1: três pedidos de `PAID` ao mesmo tempo, para o mesmo pedido, com estoque 10 e quantidade 1 | 20 | Três respostas 200, 3 linhas `PAID` no histórico e estoque 7, em vez de 9 |
| E2: `PROCESSING` e `CANCELLED` ao mesmo tempo, para um pedido `PAID` | 10 | Duas respostas 200, as duas mudanças no histórico e pedido `CANCELLED` |
| E3: dois pedidos disputando a última unidade | 20 | Os dois viram `PAID` e o estoque termina em -1 |

Para a feature, E1 significa três eventos com `X-Event-Id` diferentes para um único fato. A deduplicação combinada na reunião ([09:25] Diego) não pega esse caso, porque ela só reconhece o mesmo evento repetido. E2 significa avisar o cliente de duas mudanças que não poderiam acontecer juntas (análise).

Em outra cópia, o `UPDATE` do passo 5 passou a exigir o status lido no passo 1. Com isso, nas 20 rodadas de E1 só uma mudança passou, as outras duas responderam 409 e o estoque ficou em 9. Nas 10 rodadas de E2, só uma das duas passou (E15).

### Criação de pedido

`create` (`src/modules/orders/order.service.ts:50`) também roda em transação. Ela confere cliente e produtos, soma itens repetidos, calcula os valores no servidor, reserva o número e grava o pedido com a primeira linha de histórico, de nulo para `PENDING`. Dois pontos:

- A criação não passa por `changeStatus`. Se o evento for publicado só lá, um pedido novo não gera notificação. A reunião não falou desse caso (análise).
- O estoque não é conferido nem reservado na criação. Isso só ocorre no pagamento.

O número vem de um contador incrementado dentro da transação. Com a tabela `order_number_sequence` vazia, seis criações simultâneas deram um 201 e cinco 500 (E4). Só acontece no primeiro pedido de um banco novo.

### Exclusão de pedido

Só vale para `PENDING` e `CANCELLED` (`src/modules/orders/order.service.ts:181`). Itens e histórico somem junto, por exclusão em cascata: após o 204, não restou histórico (E11). Se a outbox tiver chave estrangeira para o pedido, essa exclusão passa a afetar os eventos ou a ser bloqueada por eles (análise).

### Autenticação

O login confere a senha com bcrypt e devolve um JWT com identificador, e-mail e papel, válido por 8 horas por padrão (`src/modules/auth/auth.service.ts:47`, `src/config/env.ts:9`). O middleware confia no papel que está no token e não consulta o banco (`src/middlewares/auth.middleware.ts:41`). Se um usuário perder o papel `ADMIN`, o token antigo continua valendo como `ADMIN` até expirar.

### Validação

`validate` aplica schemas Zod ao corpo, à query e aos parâmetros, e troca o valor original pelo valor já convertido (`src/middlewares/validate.middleware.ts:11`). Os schemas não são estritos, então um campo desconhecido é descartado sem aviso (E10). Quem errar o nome de um campo no cadastro de webhook não saberá.

### Erros

Todo erro de negócio herda de `AppError`, com status HTTP e código (`src/shared/errors/app-error.ts`). A resposta tem sempre o mesmo formato:

```json
{ "error": { "code": "INSUFFICIENT_STOCK", "message": "...", "details": {} } }
```

| Situação | Status | Código |
| --- | --- | --- |
| Entrada inválida | 400 | `VALIDATION_ERROR`, sempre |
| Sem token ou token inválido | 401 | `UNAUTHORIZED` |
| Papel insuficiente | 403 | `FORBIDDEN` |
| Não encontrado | 404 | `NOT_FOUND`, sempre. A classe não aceita outro código |
| Conflito | 409 | `EMAIL_ALREADY_USED`, `SKU_ALREADY_USED`, `INVALID_STATUS_TRANSITION`, `INVALID_ORDER_STATE_FOR_DELETE` |
| Regra de negócio | 422 | `INSUFFICIENT_STOCK`, `INACTIVE_PRODUCT` |
| Qualquer outro | 500 | `INTERNAL_SERVER_ERROR` |

O middleware (`src/middlewares/error.middleware.ts:14`) trata `AppError`, `ZodError` e dois erros do Prisma: `P2002`, de valor duplicado, e `P2025`, de registro inexistente. O tratamento de `P2002` tem um defeito, descrito na seção 10.

### Paginação

As listas usam `page` e `pageSize`, com padrão 20 e máximo 100, e devolvem `data` e `pagination` (`src/shared/http/response.ts`). Acima disso, 400: `pageSize=101` falha (E10). O histórico dos "últimos 100 webhooks" ([09:34] Marcos) cabe em uma página.

## 6. Tecnologias, Frameworks e Ferramentas

| Peça | Versão | Uso |
| --- | --- | --- |
| Node.js | 20 ou superior | Execução, com módulos ES |
| TypeScript | 5.6.3 | Modo estrito, com checagem de índice |
| Express | 4.21.1 | HTTP |
| Prisma | 5.22.0 | Acesso ao banco e migrations |
| MySQL | 8.0 | Banco único |
| Zod | 3.23.8 | Validação de entrada e de variáveis de ambiente |
| jsonwebtoken / bcrypt | 9.0.2 / 5.1.1 | Token e senha |
| Pino | 9.5.0 | Log em JSON |
| uuid | 11.0.3 | Identificador da requisição |
| Vitest / supertest | 2.1.4 / 7.0.0 | Testes |

- **Cliente HTTP:** o projeto não tem dependência para fazer chamadas de saída. O `fetch` do próprio Node.js atende, sem instalar nada (análise).
- **Criptografia:** o módulo `crypto` do Node.js faz HMAC-SHA256 (análise).
- **Fim de suporte:** o MySQL 8.0 está em Sustaining Support desde 21/04/2026 [R6], e o Node.js 20 aparece como EOL [R7]. A reunião não tratou disso.
- **Sem uso:** a dependência `pino-http` e o atalho de importação `@/*` não aparecem no código. Também não são usados `allowedTransitions`, `isTerminal`, `findManyByIds`, `BadRequestError` e `userIdParamSchema`.

## 7. Boas Práticas e Diretrizes Técnicas

Convenções que o código segue e que a feature deve manter:

- **Nomes de arquivo:** singular, com o papel no nome, como `customer.service.ts`. Pasta no plural.
- **Importações:** relativas e com extensão `.js`, por causa dos módulos ES.
- **Classes:** service, repository e controller são classes que recebem dependências no construtor.
- **Rotas:** função `buildXRouter(controller)`, com `router.use(authenticate)` no início quando o módulo inteiro exige login.
- **Papel:** `requireRole('ADMIN')` por rota. Hoje só `GET /users/:id` usa (`src/modules/users/user.routes.ts:15`). A reunião decidiu reaproveitar no replay ([09:36] Larissa).
- **Atualização parcial:** `PATCH` com o schema de criação em `.partial()`.
- **Dinheiro:** inteiro em centavos, com sufixo `Cents`.
- **Banco:** tabelas em `snake_case` por `@@map` e colunas em `camelCase`, sem mapeamento. A coluna se chama `customerId`, não `customer_id`.
- **API:** JSON em `camelCase`. O payload de webhook descrito na reunião usa `snake_case` ([09:43] Diego), diferente do resto da API.
- **Código de erro:** maiúsculas com sublinhado. O prefixo por módulo, `WEBHOOK_` ([09:29] Larissa), será novidade: nenhum código atual leva o nome do módulo como prefixo padronizado.
- **Log:** objeto com dados e nome do evento em `snake_case`, como `server_started` e `http_request`.

## 8. Métricas e Critérios de Avaliação

### Tamanho

| Pasta | Linhas de TypeScript |
| --- | --- |
| `src` | 1699, sendo 1189 em `src/modules` |
| `tests` | 406 |
| `prisma` | 335 |

### Verificações do próprio projeto

| Verificação | Resultado |
| --- | --- |
| Testes (`vitest run`) | 15 passam: 8 em `tests/orders.test.ts` e 7 em `tests/auth.test.ts` |
| Tipos (`tsc --noEmit`) e regras (`eslint`) | Sem erros |
| Build (`npm run build`) | Sem erros. O servidor compilado sobe e responde 200 em `/health` |
| Formato (`prettier --check` em `src`, `tests` e `prisma`) | 10 arquivos fora do formato |
| Seed | Cria 2 usuários, 10 clientes, 20 produtos e 26 pedidos |

O seed grava o status dos pedidos direto no banco, sem `changeStatus` (`prisma/seed.ts`). Pedidos do seed não vão gerar eventos de webhook (análise).

### O que os testes cobrem

São testes de integração: chamam a API e usam um MySQL real. Rodam em sequência, e o banco é limpo antes de cada um (`tests/setup.ts`).

| Coberto | Sem teste |
| --- | --- |
| Cadastro, login e `/auth/me` | Rotas de clientes, produtos e usuários |
| Criação de pedido e cálculo do total | `requireRole` e papel `ADMIN` |
| `PENDING` para `PAID`, com e sem estoque | `PROCESSING`, `SHIPPED` e `DELIVERED` |
| `PAID` para `CANCELLED`, com devolução | Mudanças simultâneas |
| Mudança proibida e exclusão proibida | Exclusão permitida e erros do Prisma |
| Filtro de pedidos por status | Filtros por cliente e por período, e navegação entre páginas |

`tests/setup.ts` apaga tabela por tabela. Cada tabela nova precisa entrar nessa lista, antes das tabelas de que depende. `bootstrapAuthenticatedUser('ADMIN')` já existe em `tests/helpers/factories.ts` e serve para testar o replay.

### Observabilidade

Há um log por requisição, com identificador, método, caminho, status, duração e usuário (`src/middlewares/request-logger.middleware.ts`). Não há métricas, rastreamento nem alertas. `/health` responde `ok` sem consultar o banco. `changeStatus` não registra nada próprio.

## 9. Casos de Uso e Aplicações Reais

A API tem 19 rotas de negócio em `/api/v1`, além de `/health`.

| Rotas | Quem pode |
| --- | --- |
| `POST /auth/register` e `POST /auth/login` | Qualquer pessoa, sem login |
| `GET /auth/me` | Usuário autenticado |
| `GET /users/:id` | `ADMIN` |
| `GET`, `POST`, `PATCH` e `DELETE` em `/customers` | Qualquer usuário autenticado |
| `GET`, `POST`, `PATCH` e `DELETE` em `/products` | Qualquer usuário autenticado |
| `GET`, `POST` e `DELETE` em `/orders`, e `PATCH /orders/:id/status` | Qualquer usuário autenticado |

### Como os clientes descobrem mudanças hoje

Eles consultam `GET /orders` repetidamente ([09:00] Marcos). A lista filtra por status, cliente e data de criação, e ordena pela criação (`src/modules/orders/order.repository.ts:21`). Não há filtro nem ordenação por `updatedAt`. Para achar um pedido antigo que mudou, o cliente precisa percorrer as páginas ou acompanhar cada pedido. Isso explica por que a integração ficou "lenta e cara" (análise).

O detalhe (`GET /orders/:id`) traz itens, histórico completo e dados básicos do cliente. É para lá que o cliente vai quando quiser os itens que o payload não leva ([09:43] Diego).

## 10. Riscos, Desafios e Limitações

| # | Situação | Evidência | Efeito na feature (análise) |
| --- | --- | --- | --- |
| 1 | Mudanças simultâneas do mesmo pedido são todas aceitas | E1, E2 | Eventos repetidos ou contraditórios, com identificadores diferentes |
| 2 | O estoque pode ficar negativo ou baixar mais de uma vez | E1, E3 | Defeito anterior à feature, na mesma transação |
| 3 | Valor duplicado (`P2002`) quebra o middleware de erro | E5 | Restrição única nas tabelas novas responderia 500 em vez de 409 |
| 4 | JSON malformado e corpo acima de 1 MB respondem 500 | E8 | Vale também para o cadastro de webhook |
| 5 | Excluir cliente ou produto com pedido responde 500 | E9 | O mesmo ocorreria com um cliente que tenha webhooks, se houver chave estrangeira |
| 6 | O log não esconde `secret` | E12 | O secret do webhook pode ir para o log |
| 7 | O encerramento não espera o que está em andamento | `src/server.ts:13` | O worker precisa de um encerramento próprio |
| 8 | Sem `JWT_SECRET`, qualquer processo que importe o logger ou a configuração encerra com código 1 | E13 | O worker não sobe sem ela, mesmo sem usar |

**Detalhe do item 3.** O middleware supõe que `err.meta.target` é uma lista e chama `.join` (`src/middlewares/error.middleware.ts:39`). No MySQL ele chega como texto, por exemplo `customers_email_key`. A chamada falha dentro do próprio middleware, com `TypeError: err.meta?.target?.join is not a function`, e quem responde é o tratador padrão do Express, em HTML. Fora de produção essa página inclui a pilha de chamadas [R4]. Em três rodadas de três cadastros simultâneos com o mesmo e-mail, um foi criado e dois responderam 500 em cada uma (E5). No uso comum o defeito não aparece, porque os services conferem a duplicidade antes de gravar.

**Outros erros do Prisma.** Chave estrangeira violada, transação que passa do prazo e deadlock não têm tratamento próprio e viram 500.

## 11. Considerações de Segurança, Confiabilidade e Governança

- **Cadastro público de administrador.** `POST /api/v1/auth/register` aceita `role: "ADMIN"` sem login (`src/modules/auth/auth.schemas.ts:7`). O usuário criado acessou `GET /api/v1/users/:id`, que exige `ADMIN` (E6). Exigir `ADMIN` no replay ([09:36] Sofia) não protege nada enquanto isso existir (análise).
- **Sem separação por cliente.** Um `OPERATOR` lista pedidos e clientes de todos, incluindo `document`, `phone` e `address`, e altera preço de produto (E7). A reunião aceitou qualquer usuário autenticado no cadastro de webhooks "por enquanto" ([09:37] Sofia). Com o código atual, isso permite cadastrar um endereço próprio para receber os eventos de outro cliente (análise).
- **Segredos no log.** A lista de campos escondidos (`src/shared/logger/index.ts:4`) cobre senha e token. Os caminhos do `redact` diferenciam maiúsculas e aceitam `*` como curinga [R5]. No teste, `*.password` cobriu um só nível: `webhook.password` e `webhook.token` saíram como `[REDACTED]`, mas `password` na raiz, `a.b.password`, `secret`, `webhook.secret` e `headers` com `X-Signature` apareceram em claro (E12). A equipe já viu um cliente vazar secret em log ([09:22] Diego).
- **Identificador de requisição.** O `X-Request-Id` enviado por quem chama é aceito como veio, sem limite nem conferência (`src/middlewares/request-logger.middleware.ts:6`).
- **Auditoria.** O histórico de status guarda quem mudou. Fora isso, só o log de requisição identifica o usuário. O registro de quem fez o replay ([09:36] Sofia) não tem modelo pronto no código.
- **Proteções ausentes.** Não há limite de requisições, configuração de CORS nem cabeçalhos de segurança.

## 12. Tendências e Evolução Futura

O repositório não tem plano de evolução nem histórico de versões da aplicação: existe uma única migration, a inicial. Pela reunião, o que vem depois da primeira fase é aviso por e-mail ([09:37] Larissa), painel visual ([09:40] Larissa), limite de envio por cliente ([09:39] Larissa) e mais de um worker ([09:13] Diego). Nada no código atual prepara ou impede esses itens (análise).

## 13. Impactos e Relações com o Ecossistema

### O que a feature precisa tocar

| Arquivo | Mudança prevista |
| --- | --- |
| `prisma/schema.prisma` | Tabelas de configuração, outbox, DLQ e histórico de entregas, com migration |
| `src/modules/orders/order.service.ts` | Publicar o evento dentro da transação de `changeStatus` ([09:40] Bruno) |
| `src/app.ts` e `src/routes/index.ts` | Registrar o módulo e a rota de administração |
| `src/config/env.ts` | Variáveis do worker, se houver |
| `src/shared/logger/index.ts` | Esconder o secret. Nome do serviço, hoje fixo em `order-management-api` |
| `src/shared/errors/http-errors.ts` | Erros com código `WEBHOOK_` |
| `src/middlewares/error.middleware.ts` | Corrigir o `P2002`, se a equipe aceitar |
| `package.json` | Script do worker ([09:11] Larissa) |
| `tests/setup.ts` e `tests/helpers/factories.ts` | Limpeza e fábricas das tabelas novas |

São novos: o módulo `webhooks` dentro de `src/modules` e o ponto de entrada do worker em `src`. Nenhum dos dois existe hoje. O script `start` roda o código compilado de `dist`, e o worker precisa de um equivalente. O `tsconfig.build.json` compila tudo em `src`, então não precisa mudar (análise).

### O que a reunião supôs e o que o código mostra

| Suposição | O código |
| --- | --- |
| A transação atualiza pedido, histórico e estoque ([09:04] Bruno) | Confere. O estoque entra em 3 das 7 mudanças |
| Cada domínio tem controller, service, repository, routes e schemas ([09:27] Bruno) | Confere, menos `auth`, sem repository |
| O middleware de erro já trata `AppError`, Zod e Prisma, "sem precisar mudar nada" ([09:29] Bruno) | Em parte. `P2002` quebra no MySQL, e outros erros do Prisma viram 500 |
| Códigos como `WEBHOOK_NOT_FOUND` e `WEBHOOK_INVALID_URL` ([09:28] Bruno) | Não saem com as classes atuais. `NotFoundError` responde sempre `NOT_FOUND`, e erro de schema responde sempre `VALIDATION_ERROR` |
| URL sem https é "só uma validação no schema Zod" ([09:23] Sofia) | Funciona, mas com o código `VALIDATION_ERROR` |
| `requireRole` já existe ([09:36] Larissa) | Confere. Falta impedir o cadastro público de `ADMIN` |
| Há usuários que representam o cliente ([09:32] Marcos) | Não há ligação entre `User` e `Customer` |
| O worker usa instância própria do Prisma ([09:30] Bruno) | Funciona sem mudança |
| Se a transação confirma, o evento existe ([09:06] Diego) | Possível, porque há um único método de mudança de status. A criação do pedido fica de fora |

## 14. Decisões e Oportunidades Técnicas (ADRs Candidatos)

As decisões da reunião já têm análise em `docs/research/entrega-confiavel-de-webhooks/deep-research.md` e `docs/research/leitura-outbox-mysql/deep-research.md`. Aqui estão só as que o código afeta.

### DR-DEC-01: Quanto do projeto atual a feature reaproveita?
- **Situação:** decidido na reunião ([09:30] Larissa)
- **Alternativas:** reaproveitar tudo sem mexer, que é mais rápido e herda os defeitos das seções 10 e 11. Reaproveitar com ajustes no erro e no log, que custa mudanças pequenas em arquivos compartilhados. Criar estrutura própria, que foge do padrão e foi o oposto do decidido.
- **Critérios de escolha:** consistência com os outros módulos, risco de vazar o secret e tamanho da mudança em código compartilhado.
- **O que a pesquisa indica:** o reaproveitamento se sustenta para módulos, `AppError`, Zod, Pino e `requireRole`. Ele não sai de graça em três pontos: `P2002` no middleware, `secret` no log e os códigos `WEBHOOK_`. Registrar esses ajustes junto da decisão (análise).

### DR-DEC-02: Como o módulo de pedidos publica o evento?
- **Situação:** decidido na reunião ([09:41] Bruno), com uma função que recebe o `tx`
- **Alternativas:** função `publishWebhookEvent(tx, order, fromStatus, toStatus)`, que muda pouco o `OrderService`. Injetar o repository de webhooks, rejeitada por ser mais do que o necessário ([09:41] Diego). Publicar fora da transação, rejeitada por perder a garantia.
- **Critérios de escolha:** garantia de atomicidade e acoplamento entre os módulos.
- **O que a pesquisa indica:** o código já passa o `tx` para funções internas, como `debitStock`, então a proposta combina com ele. Falta definir de onde vem o horário do evento, já que `changedAt` só fica disponível quando o pedido é relido (análise).

### DR-DEC-03: Como impedir que mudanças simultâneas gerem eventos repetidos?
- **Situação:** só da pesquisa
- **Alternativas:** condicionar o `UPDATE` ao status lido, que é uma mudança pequena e devolve conflito a quem perder. Travar o pedido na leitura com `FOR UPDATE`, que exige SQL direto no Prisma, como mostra `docs/research/leitura-outbox-mysql/deep-research.md`. Não mexer e documentar a limitação, que mantém também o defeito do estoque.
- **Critérios de escolha:** frequência real de mudanças simultâneas, disposição de alterar o módulo de pedidos e efeito para o cliente.
- **O que a pesquisa indica:** o problema se repetiu em todas as rodadas de E1 e E2. O `UPDATE` condicionado eliminou os dois em uma cópia de teste (E15). Ele não resolve E3, que precisa de condição também no estoque (análise).

### DR-DEC-04: Quem pode administrar os webhooks de qual cliente?
- **Situação:** decidido na reunião ([09:37] Sofia): qualquer usuário autenticado, por enquanto, com o cliente informado no corpo ou no caminho ([09:32] Larissa)
- **Alternativas:** manter o decidido, que é simples e deixa qualquer usuário cadastrar webhook para qualquer cliente. Restringir a `ADMIN`, que não muda o modelo e contraria o uso direto pelo cliente. Ligar `User` a `Customer`, que resolve e exige mudar o modelo e o token.
- **Critérios de escolha:** quem de fato terá acesso à API e sensibilidade dos dados do pedido.
- **O que a pesquisa indica:** a decisão partiu de que há usuários que representam o cliente, e o código não registra isso. Vale confirmar com a equipe se o risco foi entendido, junto com o cadastro público de `ADMIN` (análise).

### DR-DEC-05: A criação do pedido gera evento?
- **Situação:** só da pesquisa
- **Alternativas:** não gerar, que segue a reunião ao pé da letra, já que ela só trata de `changeStatus`. Gerar com status anterior nulo, que avisa o cliente e exige publicar também em `create`.
- **Critérios de escolha:** se o cliente precisa saber do pedido novo e se `PENDING` aparece na lista de status que ele pode escolher.
- **O que a pesquisa indica:** `create` grava histórico com status anterior nulo, mas não passa por `changeStatus`. Se `PENDING` puder ser escolhido no filtro, o cliente vai esperar um evento que nunca chega (análise).

## 15. Próximos Passos e Aplicação Prática

### Perguntas para a entrevista

1. Os defeitos do código atual (concorrência, `P2002`, cadastro de `ADMIN`) entram nos documentos como risco, como dependência ou como trabalho da própria feature?
2. A criação do pedido gera evento? `PENDING` pode ser escolhido no filtro?
3. O que significa "usuário que representa o cliente", se o código não tem essa ligação?
4. URL inválida responde `WEBHOOK_INVALID_URL` ou `VALIDATION_ERROR`?
5. O payload fica em `snake_case`, diferente do resto da API?
6. O que acontece com eventos e webhooks quando um pedido ou um cliente é excluído?
7. O worker exige as mesmas variáveis de ambiente da API, incluindo `JWT_SECRET`?
8. O horário do evento é o da mudança de status ou o da gravação na outbox?

### Uso nos documentos do desafio

| Documento | O que tirar daqui |
| --- | --- |
| ADRs | Seções 13 e 14, com os caminhos reais |
| RFC | Riscos da seção 10 e perguntas em aberto acima |
| FDD | Seções 5, 7 e 13, para "Integração com o sistema existente" |
| PRD | Situação atual do cliente, na seção 9 |

O código da aplicação não muda neste desafio. As correções citadas são conteúdo para os documentos, não tarefas a executar.

### Limites deste levantamento

- As simulações usaram uma instância da API e um banco local. Elas mostram que o problema existe, não com que frequência ocorre em produção.
- A execução usou Node.js 24.15.0 e MySQL 8.0.32. O projeto declara Node.js 20 ou superior e a imagem `mysql:8.0`, sem fixar a versão exata.
- Volume de pedidos, ambiente de produção e forma de deploy não estão no repositório.

## 16. Referências e Leituras Recomendadas

- **R1:** [Prisma Client 5.22.0: getPrismaClient.ts](https://raw.githubusercontent.com/prisma/prisma/5.22.0/packages/client/src/runtime/getPrismaClient.ts). Prisma, versão 5.22.0. Prazos padrão das transações interativas.
- **R2:** [MySQL 8.0 Reference Manual: Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html). Oracle, MySQL 8.0, sem data. Isolamento padrão do InnoDB.
- **R3:** [MySQL 8.0 Reference Manual: Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html). Oracle, MySQL 8.0, sem data. Leitura comum não trava as linhas.
- **R4:** [Express: Error handling](https://expressjs.com/en/guide/error-handling.html). Express, sem data. Comportamento do tratador de erros padrão.
- **R5:** [Pino 9.5.0: Redaction](https://raw.githubusercontent.com/pinojs/pino/v9.5.0/docs/redaction.md). Pino, versão 9.5.0. Sintaxe dos caminhos escondidos no log.
- **R6:** [MySQL Product Support EOL Announcements](https://www.mysql.com/support/eol-notice.html). Oracle, aviso de 21/04/2026. Situação do suporte ao MySQL 8.0.
- **R7:** [Node.js releases](https://nodejs.org/en/about/previous-releases). Node.js, lido em 22/12/2026. Situação de cada versão.

### Fontes do projeto

- `TRANSCRICAO.md`
- `package.json`, `package-lock.json`, `docker-compose.yml`, `tsconfig.json`, `tsconfig.build.json`, `vitest.config.ts`
- `prisma/schema.prisma`, `prisma/seed.ts` e a migration inicial
- Todos os arquivos de `src` e `tests`
