Resumo Preparatório para Deep Research

**Tema técnico:** entrega confiável de webhooks de saída (outbound), da gravação do evento até a confirmação do cliente.

**Motivação / Problema a resolver:** clientes B2B consultam `GET /orders` repetidamente para descobrir mudanças de status, e isso deixa a integração lenta e cara ([09:00] Marcos). O time já definiu a abordagem em reunião e precisa de base para escrever os ADRs com alternativas e consequências reais.

**Foco principal:** confiabilidade da entrega (não perder evento, retry, duplicação, ordem). Segurança do envio como segundo foco. (suposição)

**Contexto de aplicação:** módulo novo em um OMS em produção, monolito Node.js com MySQL. O evento nasce no método `changeStatus` de `src/modules/orders/order.service.ts` e é enviado por um worker em processo separado. O time é pequeno e não quer infraestrutura nova ([09:07] Diego).

**Nível de profundidade desejado:** equilibrada, com peso maior no que muda uma decisão. (suposição)

**Tecnologias ou stacks relevantes:** Node.js >= 20, TypeScript 5.6.3, Express 4.21.1, Prisma 5.22.0, MySQL 8.0, Zod 3.23.8, Pino 9.5.0, uuid 11.0.3 (conferido em `package.json`, `package-lock.json` e `docker-compose.yml`).

**Desejo de incluir casos reais ou exemplos:** sim. (suposição)

**Resultado esperado:** comparativo técnico e decisões candidatas a ADR, separando o que o time já decidiu, o que deixou em aberto e o que não chegou a discutir.

**O que já está decidido** (a pesquisa confronta com evidências, mas não reabre):

- Outbox em MySQL, na mesma transação da mudança de status ([09:08] Larissa, [09:40] Bruno).
- Worker em processo separado, com polling de 2 segundos ([09:10] Larissa, [09:11] Diego).
- Ordem só por pedido e enquanto houver um único worker ([09:13] Larissa).
- 5 tentativas com backoff de 1m, 5m, 30m, 2h e 12h, e depois DLQ em tabela separada ([09:17] Larissa, [09:18] Diego).
- HMAC-SHA256 sobre o corpo, secret por endpoint, rotação com 24h de convivência ([09:22] Sofia).
- Entrega at-least-once com `X-Event-Id` ([09:26] Larissa).
- Payload em snapshot, gravado na inserção ([09:52] Bruno).
- Timeout de 10 segundos ([09:42] Diego) e limite de 64KB ([09:24] Larissa).
- Reaproveitamento dos padrões do projeto ([09:30] Larissa).
- Fora desta fase: email ([09:37] Larissa) e dashboard ([09:40] Larissa).

**O que ficou em aberto:** rate limiting de saída ([09:39] Diego).

**O que ainda não se sabe:**

- Volume de mudanças de status por minuto e quantidade de endpoints por cliente. A pesquisa trata volume baixo e volume alto em separado.
- Onde o sistema fica hospedado e se há controle da rede de saída. As defesas contra SSRF consideram os casos com e sem proxy.
- Regras de retenção e de proteção de dados que valem para o histórico de entregas.
- Se a produção usa as mesmas versões do `docker-compose.yml` e do `package.json`.

**Perguntas que a pesquisa precisa responder:**

1. Quando uma outbox lida por polling em banco relacional funciona bem, e o que faz times abandonarem essa escolha?
2. Que cuidados o MySQL 8.0 e o Prisma 5 exigem para usar uma tabela como fila sem atrapalhar a transação de pedidos?
3. O que os grandes provedores garantem sobre duplicação e ordem, e o que acontece com a ordem quando há retry?
4. A política de 5 tentativas em cerca de 15 horas é curta, longa ou comum? O que falta nela?
5. O que os provedores assinam além do corpo, e por quê? Como funciona a rotação de secret, inclusive depois de um vazamento?
6. Que riscos existem em chamar uma URL escolhida pelo cliente, e quais defesas são recomendadas?
7. Como evitar que um cliente lento ou fora do ar atrase os outros?
8. Quando vale usar uma solução pronta em vez de construir?
9. O que medir para saber que a entrega está saudável?

**Observação:** a entrevista foi dispensada. A reunião e o código responderam o que mudaria a direção da pesquisa, e os campos marcados com "(suposição)" foram escolhas minhas.
