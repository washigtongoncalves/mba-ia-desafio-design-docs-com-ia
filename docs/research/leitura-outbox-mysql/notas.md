# Notas: leitura da outbox no MySQL

## P1. Como reservar um lote sem duplicar nem fazer a inserção do pedido esperar?

- `SKIP LOCKED` faz a leitura com trava nunca esperar por trava de linha: as linhas travadas por outra sessão são retiradas do resultado. O manual desaconselha o uso em trabalho transacional geral, porque a visão dos dados fica inconsistente, mas cita como uso adequado várias sessões acessando a mesma tabela no estilo fila. [R1]
- `NOWAIT`, a alternativa, também não espera, mas falha com erro quando a linha está travada. `NOWAIT` e `SKIP LOCKED` só valem para travas de linha. [R1]
- As travas de `FOR UPDATE` são soltas no commit ou no rollback, e a leitura com trava só funciona com autocommit desligado, ou seja, dentro de uma transação explícita. [R1]
- Comandos com `NOWAIT` ou `SKIP LOCKED` não são seguros para replicação baseada em comandos (statement-based). [R1]
- Uma leitura com trava, um `UPDATE` ou um `DELETE` travam todo registro de índice percorrido, mesmo os que o `WHERE` descartaria. O InnoDB só sabe quais faixas do índice percorreu. Normalmente são travas next-key, que também bloqueiam inserções no intervalo imediatamente anterior ao registro. [R2]
- Sem índice adequado, o MySQL percorre a tabela inteira, todas as linhas ficam travadas e todas as inserções de outros usuários na tabela ficam bloqueadas. [R2]
- Quando a busca usa um índice secundário com trava exclusiva, o InnoDB também trava os registros correspondentes do índice primário. [R2]
- O `INSERT` pede antes uma trava de intenção de inserção no intervalo. Duas inserções em posições diferentes do mesmo intervalo não esperam uma pela outra. [R2]
- No exemplo do manual, uma sessão faz `SELECT * FROM child WHERE id > 100 FOR UPDATE` e a inserção do id 101 por outra sessão fica esperando. [R4]
- O nível padrão do InnoDB é `REPEATABLE READ`, que usa travas next-key em buscas e varreduras. No fim do índice, a trava cobre o intervalo depois do maior valor (o pseudo-registro supremum). [R4]
- Em `READ COMMITTED`, leituras com trava, `UPDATE` e `DELETE` travam só os registros de índice, não os intervalos, e permitem inserir livremente ao lado deles. As travas de intervalo continuam apenas na checagem de chave estrangeira e de chave duplicada. [R3]
- `READ COMMITTED` só aceita binlog baseado em linhas. Com `binlog_format=MIXED`, o servidor passa sozinho para o formato de linhas. [R3]
- Em `REPEATABLE READ`, o manual não recomenda misturar na mesma transação comandos com trava e `SELECT` sem trava, porque cada tipo enxerga um estado diferente do banco. [R3]
- O manual, na página sobre deadlocks, recomenda para quem usa leituras com trava: tentar um nível mais baixo, como `READ COMMITTED`; manter transações curtas; ter índices bem escolhidos, conferidos com `EXPLAIN SELECT`; e estar sempre pronto para repetir a transação que falhar por deadlock. [R7]
- O artigo da equipe do MySQL que apresentou o recurso (versão 8.0.1, abril de 2017) descreve `SKIP LOCKED` como útil para vários workers que procuram as próximas N linhas a processar. [R5]
- O Solid Queue, fila em banco do ecossistema Rails, usa `FOR UPDATE SKIP LOCKED` e recomenda `READ COMMITTED` no MySQL: em `REPEATABLE READ`, as travas de intervalo nos índices consultados podem, sob carga alta, causar deadlock entre quem insere e quem reserva trabalhos. [R6]
- Visão contrária: um usuário abriu em junho de 2023 o relato 111637, dizendo que filas no MySQL 8.0 com `SKIP LOCKED` ainda sofriam deadlocks frequentes, por causa da ordem das travas entre índice secundário e índice primário. A equipe do MySQL não reproduziu o caso, e o relato está como "Can't repeat". Serve de alerta, não de prova. [R8]
- Medição da Percona (Marco Tusa, agosto de 2020, no notebook do autor): com fila parada de 15.000 itens e 5 consumidores, processar em blocos e usar `SKIP LOCKED` levaram o mesmo tempo total (4.311 ms). Com 5 escritores e 5 consumidores por 20 segundos, `SKIP LOCKED` foi a única abordagem que esvaziou a fila; sobraram 53 linhas com blocos e 143.863 no processamento de uma em uma. Os números não representam um servidor de produção. [R9]

## P2. Onde fica a chamada HTTP e como recuperar o evento se o worker morrer?

- Uma transação que espera por uma linha travada espera até `innodb_lock_wait_timeout`, cujo padrão é 50 segundos, e então recebe o erro 1205. [R10]
- No estouro dessa espera, o InnoDB desfaz só o comando que esperava, a menos que `innodb_rollback_on_timeout` esteja ligado. No deadlock, desfaz a transação inteira, e o manual manda repeti-la inteira. [R11]
- Transação longa, mesmo só de leitura, faz crescer a `History list length`: em `REPEATABLE READ`, o InnoDB guarda versões antigas no undo log até que as transações que dependem delas terminem. O valor costuma ficar abaixo de alguns milhares. [R12]
- No padrão outbox, o processo que publica pode publicar a mesma mensagem mais de uma vez, por exemplo se cair depois de publicar e antes de registrar que publicou. Por isso o consumidor precisa ser idempotente, por exemplo guardando os ids já processados. [R13]
- O Amazon SQS resolve a queda do consumidor com prazo de invisibilidade: a mensagem entregue fica escondida dos outros consumidores e volta a aparecer se não for apagada antes do prazo. O padrão é 30 segundos. [R14]
- A AWS recomenda um prazo igual ao tempo máximo normal de processamento, com renovação periódica (heartbeat) quando o tempo varia. Prazo longo demais atrasa a nova tentativa. [R14]
- Mesmo com o prazo de invisibilidade, a fila padrão do SQS não garante entrega única, por seguir o modelo at-least-once. [R14]
- Martin Kleppmann mostra o limite de qualquer reserva com prazo: um processo pode ficar pausado (coleta de lixo, disputa de CPU), perder o prazo sem perceber e agir depois que outro já assumiu. A saída é o fencing token, um número que cresce a cada reserva e que permite ao armazenamento recusar a escrita atrasada. [R15]
- O Solid Queue usa heartbeat por processo (padrão de 60 segundos) e considera morto quem fica 5 minutos sem sinal. Trabalhos de processo morto são marcados como falhos, não devolvidos à fila, e um trabalho preso continua reservado enquanto o processo estiver vivo. [R6]
- A Stripe avisa que o mesmo evento pode chegar mais de uma vez e manda registrar os ids já processados. Também não garante a ordem de entrega e pede para não usar a data de criação (`created`, em segundos) para ordenar nem deduplicar. Ela repete entregas por até três dias, com atraso exponencial. [R16]
- O GitHub mantém o mesmo `X-GitHub-Delivery` quando uma entrega é reenviada a pedido, e espera resposta 2XX em até 10 segundos. [R17]
- O GitHub não reenvia sozinho as entregas que falharam. [R18]

## P3. O que o Prisma 5.22 permite e limita?

- O Prisma não tem opção nativa para `SELECT ... FOR UPDATE`. O pedido 17136, aberto em janeiro de 2023, segue aberto, sem prazo dado pela equipe. O contorno usado pela comunidade é `$queryRaw` com `FOR UPDATE`. [R19]
- `$queryRaw` devolve registros e `$executeRaw` devolve o número de linhas afetadas. Os dois podem ser usados dentro de transações, e `Prisma.join` monta a lista de um `IN`. [R20]
- No código do Prisma Client 5.22.0, a transação interativa tem por padrão `maxWait` de 2.000 ms e `timeout` de 5.000 ms. `isolationLevel` pode ser definido no cliente ou em cada transação. [R21]
- Quando o `timeout` da transação interativa vence, o motor do Prisma 5.22 desfaz a transação. [R22]
- A documentação do Prisma v6 lista para MySQL os níveis ReadUncommitted, ReadCommitted, RepeatableRead e Serializable, com RepeatableRead como padrão. Também pede para evitar chamadas de rede dentro da transação e para repetir a transação em caso de erro P2034. [R23]
- No motor do Prisma 5.22, o nível de isolamento no MySQL é definido com `SET TRANSACTION ISOLATION LEVEL`, antes do início da transação. [R24]
- No motor do Prisma 5.22, a atualização em massa que usa só um filtro vira um único `UPDATE ... WHERE` e devolve a contagem. Quando a operação chega com ids já selecionados (`has_selectors`), o motor passa por um caminho diferente. [R25, R38] Vale conferir no log de consultas qual dos dois o `updateMany` da reserva usa.
- A sintaxe do `UPDATE` no MySQL 8.0 aceita `ORDER BY` e `LIMIT`, mas não traz `RETURNING` nem `SKIP LOCKED`. Um `UPDATE` sozinho diz quantas linhas mudou, não quais. [R26]
- O pool do Prisma v6 tem por padrão `num_physical_cpus * 2 + 1` conexões, com espera máxima de 10 segundos por uma conexão livre. A página consultada não cobre a v5. [R27]

## P4. O que costuma quebrar em filas dentro do MySQL, e quando o desenho deixa de servir?

- Caso quase igual ao nosso (madewithlove, 15/07/2026): um worker de outbox lia `WHERE published_at IS NULL ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED`, com índice em `(published_at, created_at)`, e publicava dentro da mesma transação. Resultado: 17 erros de espera por trava em menos de duas horas em produção, em operações de usuários que só inseriam na outbox. [R28]
- A causa no caso da madewithlove foi a trava de intervalo do `REPEATABLE READ` logo depois do último registro não publicado do índice, justamente onde cai toda linha nova. `SKIP LOCKED` não evita isso, porque só pula linhas travadas. [R28]
- A correção da madewithlove foi rodar a transação do worker em `READ COMMITTED` e baixar o lote de 100 para 20. O artigo não traz medições depois da correção. O problema não aparecia no `EXPLAIN`, só em `SHOW ENGINE INNODB STATUS` no momento certo. [R28]
- A Shopify (12/05/2026) relata o mesmo efeito em reservas de estoque no MySQL: `SELECT ... FOR UPDATE SKIP LOCKED` numa tabela vazia criou trava de intervalo, inclusive no registro supremum, bloqueou a transação que repunha linhas e podia causar deadlock. O time adotou `READ COMMITTED` nessas transações. [R29]
- Ainda na Shopify: houve deadlock quando duas operações tocavam duas tabelas em ordens diferentes, resolvido com uma ordem única de travas. Trocar a chave auto-incremento por uma chave primária composta com as colunas do filtro reduziu de duas para uma as travas por linha. [R29]
- O Solid Queue na 37signals (18/12/2023) executava cerca de 5,6 milhões de trabalhos por dia, com 1.300 consultas de polling por segundo, média de 110 µs por consulta e 0,02 linha examinada por consulta. O desenho mantém a tabela consultada o menor possível, com trabalhos futuros, em andamento e falhos separados dos prontos, e usa um índice de cobertura que também serve para ordenar. [R30]
- Um índice em `(key_part1, key_part2)` evita a ordenação quando a consulta fixa a primeira coluna numa constante e ordena pela segunda. Se o `EXPLAIN` mostra `Using filesort`, a ordenação não usou o índice. [R31]
- Uma leitura comum (sem `FOR UPDATE`) em `READ COMMITTED` ou `REPEATABLE READ` é uma leitura consistente: não põe trava nas tabelas, e outras sessões podem modificá-las ao mesmo tempo. [R32]
- A foto usada por um `SELECT` comum não vale para os comandos de escrita: um `UPDATE` pode afetar linhas confirmadas por outra transação depois da foto, que o `SELECT` da mesma transação não enxergava. [R32]
- Oskar Dudycz, sobre outbox em Postgres: o número de sequência é dado antes do commit, então uma linha com número menor pode ficar visível depois de outra com número maior. Um leitor que guarda "a última posição lida" pode pular essa linha e perder a mensagem. [R33]
- Cada registro de índice secundário no InnoDB carrega a chave primária, então chave primária longa ocupa mais espaço em todos os índices secundários. [R34]
- A alternativa ao polling é a captura de mudanças (CDC). O Outbox Event Router do Debezium lê a tabela de outbox por um conector e encaminha os eventos para tópicos Kafka, com o id do evento num cabeçalho que serve para remover duplicatas. [R35]
- O MySQL 8.0 chegou ao fim de vida em abril de 2026 e, desde 21/04/2026, está em Sustaining Support da Oracle. [R36]
- Não encontrei fonte confiável com medição do limite de vazão de uma outbox no MySQL com um único worker e chamadas HTTP. Um artigo antigo muito citado, contrário a usar MySQL como fila ("5 subtle ways you're using MySQL as a queue"), não pôde ser aberto, então nada aqui se apoia nele.
- O valor de `AUTO_INCREMENT` é dado quando a linha é inserida, cresce sempre entre inserções concorrentes e não volta atrás em caso de rollback, então a sequência pode ter buracos. [R37]

## Referências

- **R1:** [MySQL 8.0 Reference Manual: Locking Reads](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html). Oracle, MySQL 8.0, sem data. Comportamento de `FOR UPDATE`, `NOWAIT` e `SKIP LOCKED`.
- **R2:** [MySQL 8.0 Reference Manual: Locks Set by Different SQL Statements in InnoDB](https://dev.mysql.com/doc/refman/8.0/en/innodb-locks-set.html). Oracle, MySQL 8.0, sem data. O que cada comando trava, efeito do índice e da falta dele.
- **R3:** [MySQL 8.0 Reference Manual: Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html). Oracle, MySQL 8.0, sem data. Diferença de travas entre `REPEATABLE READ` e `READ COMMITTED`.
- **R4:** [MySQL 8.0 Reference Manual: InnoDB Locking](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking.html). Oracle, MySQL 8.0, sem data. Travas de intervalo, next-key e de intenção de inserção.
- **R5:** [MySQL 8.0.1: Using SKIP LOCKED and NOWAIT to handle hot rows](https://dev.mysql.com/blog-archive/mysql-8-0-1-using-skip-locked-and-nowait-to-handle-hot-rows/). Martin Hansson, equipe do MySQL, 12/04/2017. Origem e finalidade do recurso.
- **R6:** [Solid Queue: README](https://raw.githubusercontent.com/rails/solid_queue/main/README.md). Projeto Rails, ramo main, sem data. Fila real em banco relacional: consulta, isolamento e recuperação de processos mortos.
- **R7:** [MySQL 8.0 Reference Manual: How to Minimize and Handle Deadlocks](https://dev.mysql.com/doc/refman/8.0/en/innodb-deadlocks-handling.html). Oracle, MySQL 8.0, sem data. Recomendações para reduzir e tratar deadlocks.
- **R8:** [MySQL Bug 111637](https://bugs.mysql.com/bug.php?id=111637). Relato de usuário, junho de 2023, situação "Can't repeat". Deadlocks em fila com `SKIP LOCKED` e índice secundário.
- **R9:** [Using SKIP LOCK for Queue Processing in MySQL](https://www.percona.com/blog/using-skip-lock-for-queue-processing-in-mysql/). Marco Tusa, Percona, 03/08/2020. Medição comparando três formas de consumir a fila.
- **R10:** [MySQL 8.0 Reference Manual: InnoDB Startup Options and System Variables](https://dev.mysql.com/doc/refman/8.0/en/innodb-parameters.html). Oracle, MySQL 8.0, sem data. Valor padrão e efeito de `innodb_lock_wait_timeout`.
- **R11:** [MySQL 8.0 Reference Manual: InnoDB Error Handling](https://dev.mysql.com/doc/refman/8.0/en/innodb-error-handling.html). Oracle, MySQL 8.0, sem data. O que é desfeito em deadlock e em espera estourada.
- **R12:** [MySQL 8.0 Reference Manual: Purge Configuration](https://dev.mysql.com/doc/refman/8.0/en/innodb-purge-configuration.html). Oracle, MySQL 8.0, sem data. Efeito de transações longas no undo log e no purge.
- **R13:** [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html). Chris Richardson, sem data. Definição do padrão e duplicação na publicação.
- **R14:** [Amazon SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html). AWS, sem data. Reserva com prazo em uma fila gerenciada.
- **R15:** [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html). Martin Kleppmann, 08/02/2016. Limites de reservas com prazo e fencing token.
- **R16:** [Receba eventos da Stripe no seu endpoint de webhook](https://docs.stripe.com/webhooks). Stripe, sem data. Duplicação, ordem e repetição de entregas.
- **R17:** [Best practices for using webhooks](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks). GitHub, sem data. Identificador de entrega e prazo de resposta.
- **R18:** [Handling failed webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries). GitHub, sem data. Ausência de reenvio automático.
- **R19:** [Prisma no GitHub, issue 17136](https://github.com/prisma/prisma/issues/17136). Pedido de `SELECT ... FOR UPDATE`, aberto em 04/01/2023. Falta de suporte nativo e contorno com SQL direto.
- **R20:** [Prisma Docs: Raw queries](https://www.prisma.io/docs/orm/prisma-client/using-raw-sql/raw-queries). Prisma, sem data, versão da página não informada. Retorno de `$queryRaw` e `$executeRaw`.
- **R21:** [Prisma Client 5.22.0: getPrismaClient.ts](https://raw.githubusercontent.com/prisma/prisma/5.22.0/packages/client/src/runtime/getPrismaClient.ts). Código-fonte, versão 5.22.0. Valores padrão das transações interativas.
- **R22:** [prisma-engines: interactive_transactions/actors.rs](https://raw.githubusercontent.com/prisma/prisma-engines/605197351a3c8bdd595af2d2a9bc3025bca48ea2/query-engine/core/src/interactive_transactions/actors.rs). Código-fonte do motor, commit 6051973. Rollback quando o tempo da transação vence.
- **R23:** [Prisma Docs v6: Transactions and batch queries](https://www.prisma.io/docs/orm/v6/prisma-client/queries/transactions). Prisma, documentação da v6, sem data. Isolamento no MySQL e cuidados com transações longas.
- **R24:** [prisma-engines: quaint, conector MySQL](https://raw.githubusercontent.com/prisma/prisma-engines/605197351a3c8bdd595af2d2a9bc3025bca48ea2/quaint/src/connector/mysql/native/mod.rs). Código-fonte do motor, commit 6051973. Como o isolamento é aplicado.
- **R25:** [prisma-engines: operations/update.rs](https://raw.githubusercontent.com/prisma/prisma-engines/605197351a3c8bdd595af2d2a9bc3025bca48ea2/query-engine/connectors/sql-query-connector/src/database/operations/update.rs). Código-fonte do motor, commit 6051973. SQL gerado em atualizações em massa.
- **R26:** [MySQL 8.0 Reference Manual: UPDATE Statement](https://dev.mysql.com/doc/refman/8.0/en/update.html). Oracle, MySQL 8.0, sem data. Sintaxe do `UPDATE`.
- **R27:** [Prisma Docs v6: Connection pool](https://www.prisma.io/docs/orm/v6/prisma-client/setup-and-configuration/databases-connections/connection-pool). Prisma, documentação da v6, sem data. Tamanho padrão do pool.
- **R28:** [The query that was correct but broke everything else](https://madewithlove.com/blog/the-query-that-was-correct-but-broke-everything-else/). Roduan Kareem Aldeen, madewithlove, 15/07/2026. Incidente real com outbox no MySQL e `SKIP LOCKED`.
- **R29:** [Scaling inventory reservations](https://shopify.engineering/scaling-inventory-reservations). Emilie Noel, Shopify Engineering, 12/05/2026. Travas de intervalo, deadlocks e `READ COMMITTED` em produção.
- **R30:** [Introducing Solid Queue](https://dev.37signals.com/introducing-solid-queue/). Rosa Gutiérrez, 37signals, 18/12/2023. Números e desenho de uma fila no MySQL 8 com `SKIP LOCKED`.
- **R31:** [MySQL 8.0 Reference Manual: ORDER BY Optimization](https://dev.mysql.com/doc/refman/8.0/en/order-by-optimization.html). Oracle, MySQL 8.0, sem data. Quando o índice resolve a ordenação.
- **R32:** [MySQL 8.0 Reference Manual: Consistent Nonlocking Reads](https://dev.mysql.com/doc/refman/8.0/en/innodb-consistent-read.html). Oracle, MySQL 8.0, sem data. Leitura comum não trava.
- **R33:** [How Postgres sequences issues can impact your messaging guarantees](https://event-driven.io/en/ordering_in_postgres_outbox/). Oskar Dudycz, 28/10/2022. Ordem de numeração contra ordem de commit (Postgres).
- **R34:** [MySQL 8.0 Reference Manual: Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html). Oracle, MySQL 8.0, sem data. Custo da chave primária longa.
- **R35:** [Debezium: Outbox Event Router](https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html). Projeto Debezium, versão estável atual, sem data. Alternativa por captura de mudanças.
- **R36:** [MySQL Product Support EOL Announcements](https://www.mysql.com/support/eol-notice.html). Oracle, aviso de 21/04/2026. Fim de vida do MySQL 8.0.
- **R37:** [MySQL 8.0 Reference Manual: AUTO_INCREMENT Handling in InnoDB](https://dev.mysql.com/doc/refman/8.0/en/innodb-auto-increment-handling.html). Oracle, MySQL 8.0, sem data. Quando o número é dado e por que há buracos.
- **R38:** [prisma-engines: operations/write.rs](https://raw.githubusercontent.com/prisma/prisma-engines/605197351a3c8bdd595af2d2a9bc3025bca48ea2/query-engine/connectors/sql-query-connector/src/database/operations/write.rs). Código-fonte do motor, commit 6051973. Condição que escolhe entre atualizar por filtro ou por ids.
