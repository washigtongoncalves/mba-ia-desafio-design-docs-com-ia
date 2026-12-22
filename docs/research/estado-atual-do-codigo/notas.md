# Notas: estado atual do código

Código lido no commit `f180b46`, em 22/12/2026. Os testes rodaram em uma cópia temporária do projeto, com MySQL 8.0.32 em um contêiner descartável e Node.js 24.15.0. O repositório não foi alterado.

## Verificações do próprio projeto

- `vitest run`: 15 testes passam, sendo 8 em `tests/orders.test.ts` e 7 em `tests/auth.test.ts`.
- `tsc --noEmit`, `eslint` e `npm run build`: sem erros. O servidor compilado sobe e responde 200 em `/health`.
- `prettier --check` em `src`, `tests` e `prisma`: 10 arquivos fora do formato.
- O seed roda e cria 2 usuários, 10 clientes, 20 produtos e 26 pedidos.

## Experimentos

- E1. Três requisições simultâneas mudando o mesmo pedido de `PENDING` para `PAID`, 20 rodadas, estoque inicial 10 e quantidade 1. Nas 20 rodadas as três responderam 200, o histórico ficou com 3 linhas `PAID` e o estoque foi para 7, quando o certo seria 9.
- E2. `PROCESSING` e `CANCELLED` pedidos ao mesmo tempo para um pedido `PAID`, 10 rodadas. Nas 10 as duas responderam 200, o histórico registrou `PAID` para `PROCESSING` e `PAID` para `CANCELLED`, e o pedido terminou `CANCELLED`.
- E3. Dois pedidos disputando a última unidade de um produto, 20 rodadas. Nas 20 os dois viraram `PAID` e o estoque terminou em -1.
- E4. Seis criações de pedido simultâneas com `order_number_sequence` vazia: uma respondeu 201 e cinco responderam 500.
- E5. Três cadastros simultâneos com o mesmo e-mail, 3 rodadas: em cada uma, um foi criado e dois responderam 500 em HTML, com `TypeError: err.meta?.target?.join is not a function`. No MySQL, `err.meta.target` veio como texto (`customers_email_key`, em um teste direto), não como lista.
- E6. `POST /api/v1/auth/register` sem autenticação e com `role: "ADMIN"`: 201. O token desse usuário acessa `GET /api/v1/users/:id`, que exige `ADMIN`.
- E7. Um `OPERATOR` lista pedidos e clientes de todos, com `document`, `phone` e `address`, e altera preço de produto (200).
- E8. JSON malformado e corpo acima de 1 MB: 500 `INTERNAL_SERVER_ERROR`.
- E9. `DELETE` de cliente ou de produto com pedido: 500 `INTERNAL_SERVER_ERROR`.
- E10. Campo desconhecido no corpo é ignorado, sem erro. `pageSize=101` responde 400 `VALIDATION_ERROR`.
- E11. `DELETE` de pedido `PENDING`: 204, e as linhas de histórico somem junto.
- E12. Log com `password`, `secret` e `X-Signature` na raiz ou em `headers`, e `webhook.secret`: tudo aparece em claro. Só `webhook.password` e `webhook.token` saíram como `[REDACTED]`. `a.b.password` também aparece em claro.
- E13. Sem `JWT_SECRET`, qualquer processo que importe o logger encerra com código 1.
- E14. Comandos SQL em uma chamada de `changeStatus`, contando `BEGIN` e `COMMIT`: 18 com 1 item, 24 com 3 itens e 45 com 10 itens, na mudança para `PAID`. Nas mudanças para `PROCESSING`, `SHIPPED` e `DELIVERED` são 14, com qualquer quantidade de itens.
- E15. Em outra cópia, `changeStatus` passou a atualizar o pedido só se o status ainda fosse o lido no início, respondendo 409 quando não fosse. Repetindo E1, nas 20 rodadas houve um 200 e dois 409, 1 linha `PAID` e estoque 9. Repetindo E2, nas 10 rodadas houve um 200 e um 409.

## Fontes externas

- Transações interativas do Prisma 5.22.0: `maxWait` de 2000 ms e `timeout` de 5000 ms por padrão [R1].
- O isolamento padrão do InnoDB é `REPEATABLE READ` [R2]. Uma leitura comum não trava as linhas lidas [R3].
- O tratador de erros padrão do Express responde com a pilha de chamadas, exceto em produção [R4].
- No `redact` do Pino, o asterisco é curinga e os caminhos diferenciam maiúsculas de minúsculas [R5]. A documentação não diz quantos níveis ele cobre; no experimento E12, cobriu um.
- MySQL 8.0 está em Sustaining Support desde 21/04/2026 [R6]. Node.js 20 aparece como EOL [R7].

## Referências

- **R1:** https://raw.githubusercontent.com/prisma/prisma/5.22.0/packages/client/src/runtime/getPrismaClient.ts
- **R2:** https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html
- **R3:** https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html
- **R4:** https://expressjs.com/en/guide/error-handling.html
- **R5:** https://raw.githubusercontent.com/pinojs/pino/v9.5.0/docs/redaction.md
- **R6:** https://www.mysql.com/support/eol-notice.html
- **R7:** https://nodejs.org/en/about/previous-releases
