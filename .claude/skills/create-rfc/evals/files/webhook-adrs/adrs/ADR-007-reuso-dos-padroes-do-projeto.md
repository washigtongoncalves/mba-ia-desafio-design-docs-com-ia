# ADR-007: Webhooks como módulo comum, com reuso dos padrões do projeto

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Bruno (propôs), Larissa (fechou), Diego, Sofia
- **ADRs relacionados:** [ADR-004](./ADR-004-retry-com-backoff-e-dlq.md) (replay depende do papel `ADMIN`), [ADR-006](./ADR-006-hmac-sha256-com-secret-por-endpoint.md) (secret no logger e cadastro de webhooks)

## Contexto

Os domínios da aplicação seguem um padrão visível em `src/modules/orders`: controller, service, repository, routes e schemas Zod. Os erros herdam de `AppError`, têm códigos como `INSUFFICIENT_STOCK` e são respondidos por um middleware central. O log usa Pino, e o controle de acesso usa `authenticate` e `requireRole`.

A feature traz elementos novos, como worker, outbox e assinatura. Era preciso decidir se ela seguiria a mesma estrutura ou teria uma própria.

## Decisão

Webhooks são mais um módulo em `src/modules`, com a mesma divisão dos outros. Reutilizamos `AppError`, o middleware de erros, o Pino, a validação com Zod e o formato dos códigos de erro, com o prefixo `WEBHOOK_`. Os identificadores são UUID, como nas demais entidades. Não entra biblioteca nova de log.

O controle de acesso também é o existente. A configuração de webhooks aceita qualquer usuário autenticado, por enquanto. O replay da DLQ exige `requireRole('ADMIN')`.

O motivo principal é não criar um segundo jeito de fazer o que o projeto já resolve.

## Alternativas Consideradas

### ADR-007-ALT-01: Serviço separado, com estrutura própria (inferido, não discutida na reunião)
- **Prós:** implantação e evolução independentes da API de pedidos.
- **Contras:** duplicaria autenticação, tratamento de erros e log, e exigiria outro projeto para um time pequeno.
- **Por que não:** o time partiu do reuso máximo do que já existe. Além disso, a gravação do evento precisa ocorrer na transação do pedido.

## Consequências

### Positivas
- Quem conhece um módulo entende o de webhooks.
- As respostas de erro da API mantêm o mesmo formato.
- Revisão e testes seguem o que o time já faz (inferido).

### Negativas
- O módulo herda também as limitações do controle de acesso atual, descritas abaixo.
- O middleware de erros só atende requisições HTTP. O worker precisa tratar e registrar as próprias falhas (inferido).
- O reuso dos erros não é completo. `NotFoundError` e `ValidationError` têm código fixo em `src/shared/errors/http-errors.ts`, então `WEBHOOK_NOT_FOUND` exige uma classe nova.
- Uma URL recusada pelo schema Zod sai como `VALIDATION_ERROR`, em `src/middlewares/validate.middleware.ts`, e não como o `WEBHOOK_INVALID_URL` citado na reunião.

**Trade-off:** Aceitamos as limitações dos padrões atuais em troca de um módulo que o time já sabe ler e manter.

## Pontos em aberto

- **Qualquer pessoa pode virar `ADMIN`.** O cadastro em `/auth/register` é público e aceita o papel no corpo da requisição (`src/modules/auth/auth.schemas.ts`). Enquanto for assim, a restrição do replay não protege nada. Falta decidir se isso é corrigido antes da feature.
- **O sistema não sabe qual usuário representa qual cliente.** Marcos disse que há usuários que representam clientes, mas `User` não tem ligação com `Customer` em `prisma/schema.prisma`. Como o cliente é informado na requisição e qualquer autenticado pode cadastrar, um usuário pode apontar o webhook de outro cliente para a própria URL e receber os pedidos dele. Falta decidir como limitar isso.

## Referências

- [09:27] Bruno: webhook segue a estrutura dos módulos.
- [09:28] Bruno: padrão de erros e códigos.
- [09:29] Bruno: Pino e middleware de erros sem mudanças.
- [09:30] Larissa: "Decisão: reuso máximo do que já existe."
- [09:32] Marcos: usuários que representam o cliente.
- [09:32] Larissa: cliente informado na requisição, não no JWT.
- [09:36] Larissa: `ADMIN` obrigatório no replay, com `requireRole`.
- [09:37] Sofia: demais operações abertas a qualquer autenticado, por enquanto.
- [09:51] Larissa: UUID, como no resto do projeto.
- `src/middlewares/auth.middleware.ts`: `authenticate` e `requireRole`.
- `src/modules/auth/auth.schemas.ts`: cadastro aceita o papel informado por quem se cadastra.
- `prisma/schema.prisma`: `User` sem ligação com `Customer`.
- `src/shared/errors/http-errors.ts`: classes de erro e códigos fixos.
- `src/middlewares/validate.middleware.ts`: erro de validação com código genérico.
