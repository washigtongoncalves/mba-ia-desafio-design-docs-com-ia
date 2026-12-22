# ADR-006: Reuso dos padrões existentes do projeto

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Bruno propôs, Larissa fechou. A função usada no service de pedidos foi acertada entre Bruno e Diego
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (por que o evento é gravado na transação do pedido), [ADR-005](./ADR-005-hmac-sha256-com-secret-por-endpoint.md) (a secret que o logger precisa esconder)

## Status

Aceito

## Contexto

O código tem um padrão claro. Cada domínio é um módulo em `src/modules`, com controller, service, repository, routes e schemas. `src/modules/customers` é um bom exemplo. A exceção é `src/modules/auth`, que usa o repository de usuários.

Erros de negócio herdam de `AppError` e têm códigos como `INSUFFICIENT_STOCK`. Um middleware central os transforma em resposta, o log usa Pino em todo o projeto, a entrada é validada com Zod, e `requireRole` restringe rotas por papel.

A questão era se webhooks seguiriam esse caminho ou trariam estrutura própria.

## Decisão

Webhooks são um módulo como os outros. Reaproveitamos ao máximo o que existe: a estrutura de módulos, `AppError`, o middleware de erro, o Pino, os schemas Zod, o padrão de códigos de erro e o `requireRole`. Todo código de erro do módulo começa com `WEBHOOK_`, e os identificadores são UUID, como no resto do projeto.

Há uma exceção. Para gravar o evento, o service de pedidos chama uma função que recebe a transação em andamento, em vez de receber o repository de webhooks pelo construtor, como seria o padrão.

Nenhuma biblioteca nova de log ou de tratamento de erro entra por causa desta feature.

## Alternativas Consideradas

### ADR-006-ALT-01: Estrutura e bibliotecas próprias para webhooks (inferido)
A reunião não discutiu esta opção.
- **Prós:** liberdade para escolher ferramentas feitas para entrega de webhooks
- **Contras:** dois jeitos de fazer a mesma coisa no projeto, com mais dependências para um time pequeno
- **Por que não:** o padrão atual já cobre o que o módulo precisa

### ADR-006-ALT-02: Passar o repository de webhooks para o service de pedidos
- **Prós:** é como os services recebem seus repositories hoje, pelo construtor (`src/modules/orders/order.service.ts`)
- **Contras:** o service de pedidos passaria a depender de um repository inteiro só para gravar um evento. Além disso, os repositories atuais usam a conexão recebida no construtor (`src/modules/orders/order.repository.ts`). Um feito nesse molde gravaria fora da transação
- **Por que não:** a função que recebe a transação basta. Bruno a propôs, e Diego concordou: "Não precisa injetar repository inteiro"

## Consequências

### Positivas
- **ADR-006-CONS-01:** Quem conhece um módulo entende o de webhooks.
- **ADR-006-CONS-02:** Autenticação, validação e formato de erro ficam iguais aos do resto da API.
- **ADR-006-CONS-03:** Nenhuma dependência nova para log, validação ou tratamento de erro.

### Negativas
- **ADR-006-CONS-04:** O módulo herda também os limites do que reaproveita. Bruno esperava que o middleware de erro servisse "sem precisar mudar nada". Isso vale para os erros que herdam de `AppError`, mas o código mostra outros limites:

| O que existe | Limite para webhooks | Onde se resolve |
| --- | --- | --- |
| Logger | Não esconde `secret` (`src/shared/logger/index.ts`) | Código compartilhado |
| `requireRole` | Funciona, mas o cadastro público aceita o papel `ADMIN` (`src/modules/auth/auth.schemas.ts`) | Código compartilhado |
| Middleware de erro | Quebra quando o MySQL acusa valor duplicado, e responde 500 em vez de 409 (`src/middlewares/error.middleware.ts`). Só importa se as tabelas de webhook tiverem valor único | Código compartilhado |
| `NotFoundError` | Só responde `NOT_FOUND`, sem o prefixo `WEBHOOK_` (`src/shared/errors/http-errors.ts`) | No módulo, com um erro próprio a partir de `AppError` |
| Validação Zod | Todo erro sai como `VALIDATION_ERROR` (`src/middlewares/validate.middleware.ts`) | No módulo, só para a URL. Os demais erros de formato seguem sem o prefixo |

- **ADR-006-CONS-05:** Corrigir os três primeiros itens da tabela afeta os outros módulos (inferido).
- **ADR-006-CONS-06:** O service de pedidos passa a chamar uma função de webhooks que não chega pelo construtor. É um segundo jeito de ligar módulos no projeto (inferido).

**Trade-off:** (ADR-006-TRADE-01) aceitamos os limites e os ajustes do código compartilhado, em troca de consistência e de não manter um segundo conjunto de padrões.

## Pontos em aberto

- **ADR-006-ABERTO-01: Quem faz os ajustes.** Falta decidir se as três correções no código compartilhado entram na feature ou são tratadas antes, à parte.
- **ADR-006-ABERTO-02: Código para URL sem https.** Sofia pediu a validação no schema Zod, e Bruno citou `WEBHOOK_INVALID_URL`. Hoje um erro de schema não sai com esse código. Proposta a confirmar: o próprio módulo recusar a URL, com o código citado por Bruno.
- **ADR-006-ABERTO-03: Exceção ao prefixo.** Pela regra de Larissa, todo código do módulo começa com `WEBHOOK_`, mas os erros de formato saem como `VALIDATION_ERROR`, igual ao resto da API. Falta confirmar essa exceção.
- **ADR-006-ABERTO-04: Acesso por cliente.** Qualquer usuário autenticado pode gerenciar webhooks "por enquanto". Marcos disse que há usuários que representam o cliente, mas o modelo de dados não faz essa ligação (`prisma/schema.prisma`). Nada impede cadastrar um webhook para outra empresa, e o cadastro público deixa qualquer pessoa criar um usuário (`src/modules/auth/auth.routes.ts`).

## Referências

- [09:23] Sofia: https validado no schema Zod
- [09:27] Bruno: estrutura de módulos
- [09:28] Bruno: `AppError` e códigos de erro
- [09:29] Larissa: prefixo `WEBHOOK_`
- [09:29] Bruno: Pino e middleware de erro, "não vamos botar nada novo"
- [09:30] Larissa: decisão fechada
- [09:32] Marcos: usuários que representam o cliente
- [09:36] Larissa: reaproveitar o `requireRole`
- [09:37] Sofia: qualquer papel autenticado, por enquanto
- [09:41] Bruno: repository ou função, e a proposta da função
- [09:41] Diego: não é preciso injetar o repository inteiro
- [09:51] Larissa: UUID, como no resto do projeto
- `src/shared/errors/http-errors.ts`: classes de erro e seus códigos
- `src/middlewares/error.middleware.ts`: tratamento central de erros
- `src/modules/orders/order.repository.ts`: repository com a conexão recebida no construtor
- `src/shared/logger/index.ts`: configuração do Pino
- `src/modules/auth/auth.schemas.ts`: papel aceito no cadastro
- `src/modules/auth/auth.routes.ts`: cadastro de usuário sem login
