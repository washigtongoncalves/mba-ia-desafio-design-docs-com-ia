Resumo Preparatório para Deep Research

Tema técnico: leitura da tabela de outbox no MySQL pelo worker de webhooks (reserva de eventos, travas e recuperação de falhas).
Motivação / Problema a resolver: o worker vai buscar eventos pendentes a cada 2 segundos na mesma base em que os pedidos mudam de status. Ele não pode processar o mesmo evento duas vezes por falha de coordenação nem segurar travas que façam a mudança de status esperar.
Foco principal: confiabilidade e concorrência; desempenho em segundo lugar.
Contexto de aplicação: worker em processo Node separado, com PrismaClient próprio, no mesmo banco da API ([09:11] Diego, [09:30] Bruno). A inserção na outbox acontece dentro da transação de `changeStatus`, em `src/modules/orders/order.service.ts` ([09:40] Bruno).
Nível de profundidade desejado: prática e enxuta (pedido do usuário).
Tecnologias ou stacks relevantes: MySQL 8.0 (imagem `mysql:8.0` em `docker-compose.yml`), Prisma e @prisma/client 5.22.0, Node 20 ou superior, TypeScript 5.6.3.
Desejo de incluir casos reais ou exemplos: sim (suposição).
Resultado esperado: diretrizes de arquitetura e decisões candidatas, para alimentar os ADRs (suposição).
O que já está decidido: outbox no MySQL ([09:08] Larissa); polling de 2 segundos ([09:10] Larissa); worker em processo separado ([09:11] Diego); um único worker, com ordem só por order_id ([09:13] Larissa); 5 tentativas com backoff 1m/5m/30m/2h/12h ([09:17] Larissa); entrega at-least-once com X-Event-Id ([09:26] Larissa); timeout HTTP de 10 segundos ([09:42] Diego); id UUID ([09:51] Larissa); payload gravado na inserção ([09:52] Larissa).
O que ainda não se sabe: volume de eventos, hospedagem e configuração do MySQL em produção, e como o worker será implantado (uma réplica fixa ou deploy com sobreposição). A resposta deve servir com volume baixo ou alto, e dizer o que muda se dois workers rodarem ao mesmo tempo.
Perguntas que a pesquisa precisa responder:
1. Como reservar um lote de eventos no MySQL 8.0 sem que dois processos peguem a mesma linha e sem fazer a inserção da transação do pedido esperar?
2. Onde a chamada HTTP fica em relação à transação, e como recuperar um evento quando o worker morre no meio, sem prometer mais do que at-least-once?
3. O que o Prisma 5.22 permite e limita para fazer essa reserva?
4. O que costuma quebrar na prática em filas dentro do MySQL (índice, ordem, crescimento da tabela), e quando esse desenho deixa de servir?
