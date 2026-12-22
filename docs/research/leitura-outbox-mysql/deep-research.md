# Deep Research: leitura da outbox no MySQL pelo worker de webhooks

**Título:** Como o worker deve ler a outbox no MySQL sem processar o mesmo evento duas vezes nem travar os pedidos
**Versão:** 1.0
**Data:** 22/12/2026
**Responsável:** Claude (IA), a pedido do time

**Como ler:** `[R1]` indica fonte externa, listada na seção 16. `[09:13] Larissa` indica fala da reunião. "(análise)" indica dedução ou recomendação desta pesquisa, que ninguém do time aprovou ainda.

## 1. Contexto e Motivação

Os clientes B2B serão avisados quando o status de um pedido mudar. O time decidiu gravar o evento numa outbox no MySQL ([09:08] Larissa), dentro da mesma transação que muda o status ([09:40] Bruno), e ter um worker em processo separado ([09:11] Diego) que consulta a tabela a cada 2 segundos ([09:10] Larissa).

A reunião definiu a leitura em uma frase: buscar os pendentes mais antigos, processar e marcar ([09:09] Diego). Faltou dizer como o worker reserva um evento. Dois erros opostos cabem aí:

- **Reservar de menos:** dois processos leem a mesma linha e enviam o mesmo evento.
- **Travar demais:** a trava do worker faz a inserção na outbox esperar. Como a inserção está dentro da transação do pedido, a mudança de status espera junto.

O segundo erro já ocorreu em produção em outra empresa, com um desenho quase igual ao nosso (seção 9).

A pesquisa respondeu quatro perguntas: como reservar um lote, onde fica a chamada HTTP e como recuperar uma queda, o que o Prisma 5.22 permite e o que costuma quebrar na prática. O volume de eventos, a hospedagem do MySQL e a forma de implantar o worker não são conhecidos, por isso o texto diz o que muda em cada cenário.

**Resposta curta (análise):** com o worker único já decidido, ler os pendentes com um `SELECT` comum e reservar cada evento com um `UPDATE` condicional pelo id, fora de qualquer transação longa. Fazer a chamada HTTP só depois da reserva, com prazo para a reserva vencer. Se um dia houver vários workers, trocar a reserva por `FOR UPDATE SKIP LOCKED` em `READ COMMITTED`. Nenhum desses desenhos elimina a repetição no cliente: se o worker cair entre o envio e a gravação do resultado, o evento sai de novo.

## 2. Fundamentos e Conceitos-Chave

- **Outbox:** no padrão outbox, o processo que publica pode publicar a mesma mensagem mais de uma vez, por exemplo se cair depois de publicar e antes de registrar que publicou. Por isso o consumidor precisa ser idempotente, por exemplo guardando os ids já processados. [R13]
- **Leitura consistente:** uma leitura comum (sem `FOR UPDATE`) em `READ COMMITTED` ou `REPEATABLE READ` não põe trava nas tabelas, e outras sessões podem modificá-las ao mesmo tempo. [R32]
- **Foto e escrita:** a foto usada por um `SELECT` comum não vale para os comandos de escrita. Um `UPDATE` pode afetar linhas confirmadas por outra transação depois da foto, que o `SELECT` da mesma transação não enxergava. [R32]
- **Leitura com trava:** as travas de `FOR UPDATE` são soltas no commit ou no rollback, e a leitura com trava só funciona com autocommit desligado, ou seja, dentro de uma transação explícita. [R1]
- **Trava next-key:** combina a trava do registro com a do intervalo antes dele. O nível padrão do InnoDB é `REPEATABLE READ`, que usa travas next-key em buscas e varreduras. No fim do índice, a trava cobre o intervalo depois do maior valor (o pseudo-registro supremum). [R4]
- **Intenção de inserção:** o `INSERT` pede antes uma trava de intenção de inserção no intervalo. Duas inserções em posições diferentes do mesmo intervalo não esperam uma pela outra. [R2]
- **Quando a inserção espera:** no exemplo do manual, uma sessão faz `SELECT * FROM child WHERE id > 100 FOR UPDATE` e a inserção do id 101 por outra sessão fica esperando. [R4]
- **Reserva com prazo:** marca o evento como "em uso" até um horário. Se o dono não terminar, outro pode assumir. O Amazon SQS faz isso com o prazo de invisibilidade (seção 5).

## 3. Panorama e Abordagens Existentes

Comparação das formas de reservar um evento. As avaliações são desta pesquisa (análise), apoiadas nas fontes das seções 2, 5 e 9.

| Abordagem | Evita que dois processos peguem o mesmo evento? | Pode segurar a inserção do pedido? | Quando serve |
| --- | --- | --- | --- |
| A. `SELECT` comum e `UPDATE` condicional por id | Sim, só um `UPDATE` encontra a linha ainda pendente | Não pela leitura, que não trava; a escrita trava uma linha pelo id | Um worker, ou poucos |
| B. `SELECT ... FOR UPDATE SKIP LOCKED` em transação curta, com `READ COMMITTED` | Sim, e sem que os workers disputem a mesma linha | Não por trava de intervalo nas buscas | Vários workers em paralelo |
| C. A mesma consulta de B, no `REPEATABLE READ` padrão | Sim | Sim, pelo intervalo onde caem as linhas novas | Evitar |
| D. Transação aberta durante a chamada HTTP | Sim, enquanto a transação durar | Sim, e por mais tempo | Evitar |
| E. `UPDATE` em lote com um código de reserva, seguido de `SELECT` por esse código | Sim | Sim em `REPEATABLE READ`; não pula linhas travadas | Só se não der para usar B |
| F. CDC com Debezium | A leitura deixa de ser uma consulta à tabela | Não há consulta de polling | Volume alto e Kafka disponível |

- **`NOWAIT`:** a alternativa a `SKIP LOCKED` também não espera, mas falha com erro quando a linha está travada. `NOWAIT` e `SKIP LOCKED` só valem para travas de linha. [R1]
- **Sobre E:** a sintaxe do `UPDATE` no MySQL 8.0 aceita `ORDER BY` e `LIMIT`, mas não traz `RETURNING` nem `SKIP LOCKED`. Um `UPDATE` sozinho diz quantas linhas mudou, não quais. [R26]
- **Sobre F:** a alternativa ao polling é a captura de mudanças (CDC). O Outbox Event Router do Debezium lê a tabela de outbox por um conector e encaminha os eventos para tópicos Kafka, com o id do evento num cabeçalho que serve para remover duplicatas. [R35] O time rejeitou subir Redis por ser infraestrutura demais para um time pequeno ([09:07] Diego), e o mesmo argumento vale para Kafka (análise).

## 4. Arquiteturas e Modelos de Aplicação

Fluxo proposto para um evento (análise):

```mermaid
sequenceDiagram
    participant API as API (changeStatus)
    participant DB as MySQL (webhook_outbox)
    participant W as Worker
    participant C as Cliente
    API->>DB: transação: muda status, grava histórico e insere evento
    loop até 2 s depois de terminar o ciclo anterior
        W->>DB: SELECT comum dos pendentes vencidos (sem trava)
        W->>DB: UPDATE condicional por id (reserva com prazo)
        Note over W,DB: a reserva já está confirmada, sem transação aberta
        W->>C: POST com X-Event-Id (timeout de 10 s)
        W->>DB: UPDATE do resultado, só se o código da reserva ainda for o meu
    end
```

Pontos do desenho (análise):

- **Três passos separados:** reservar, enviar e gravar o resultado. Os dois acessos ao banco são curtos e o envio não segura trava nem conexão.
- **Um ciclo começa depois do anterior.** Um `setInterval` de 2 segundos dispararia um novo ciclo com o anterior ainda rodando, e o próprio processo disputaria eventos consigo mesmo.
- **Colunas de apoio na outbox:** `nextAttemptAt` (quando pode ser tentado, necessário para o backoff), `attempts`, `lockedUntil` (prazo da reserva) e `lockToken` (código único da reserva). Os status são os que a reunião citou: pendente, processando, falhou e entregue ([09:08] Diego).

## 5. Estratégias, Algoritmos e Mecanismos

### O que o MySQL trava

- Uma leitura com trava, um `UPDATE` ou um `DELETE` travam todo registro de índice percorrido, mesmo os que o `WHERE` descartaria. O InnoDB só sabe quais faixas do índice percorreu. Normalmente são travas next-key, que também bloqueiam inserções no intervalo imediatamente anterior ao registro. [R2]
- Sem índice adequado, o MySQL percorre a tabela inteira, todas as linhas ficam travadas e todas as inserções de outros usuários na tabela ficam bloqueadas. [R2]
- Quando a busca usa um índice secundário com trava exclusiva, o InnoDB também trava os registros correspondentes do índice primário. [R2]
- Em `READ COMMITTED`, leituras com trava, `UPDATE` e `DELETE` travam só os registros de índice, não os intervalos, e permitem inserir livremente ao lado deles. As travas de intervalo continuam apenas na checagem de chave estrangeira e de chave duplicada. [R3]
- `SKIP LOCKED` faz a leitura com trava nunca esperar por trava de linha: as linhas travadas por outra sessão são retiradas do resultado. O manual desaconselha o uso em trabalho transacional geral, porque a visão dos dados fica inconsistente, mas cita como uso adequado várias sessões acessando a mesma tabela no estilo fila. [R1]
- O artigo da equipe do MySQL que apresentou o recurso (versão 8.0.1, abril de 2017) descreve `SKIP LOCKED` como útil para vários workers que procuram as próximas N linhas a processar. [R5]

Consequência para nós (análise): `SKIP LOCKED` protege um worker do outro. Ele não protege a inserção do pedido, porque a inserção espera por um intervalo, e não por uma linha.

### Opção A: reserva com UPDATE condicional

Esboço para o worker único, sem SQL direto (análise, não executado). `enviar`, `calcularBackoff` e os nomes do modelo são ilustrativos:

```ts
const now = new Date();
const candidatos = await prisma.webhookOutbox.findMany({
  where: { status: 'PENDING', nextAttemptAt: { lte: now } },
  orderBy: { nextAttemptAt: 'asc' },
  take: 20,
});

for (const evento of candidatos) {
  const lockToken = randomUUID();
  const reservadoEm = new Date();
  const reserva = await prisma.webhookOutbox.updateMany({
    where: { id: evento.id, status: 'PENDING', nextAttemptAt: { lte: reservadoEm } },
    data: {
      status: 'PROCESSING',
      lockToken,
      lockedUntil: new Date(reservadoEm.getTime() + 60_000),
      attempts: { increment: 1 },
    },
  });
  if (reserva.count !== 1) continue; // outro processo reservou antes

  const ok = await enviar(evento); // timeout de 10 s, fora de transação

  const gravado = await prisma.webhookOutbox.updateMany({
    where: { id: evento.id, lockToken },
    data: ok
      ? { status: 'DELIVERED', lockToken: null, lockedUntil: null }
      : { status: 'PENDING', nextAttemptAt: calcularBackoff(evento.attempts + 1), lockToken: null, lockedUntil: null },
  });
  if (gravado.count !== 1) logger.warn({ id: evento.id }, 'webhook_reserva_perdida');
}
```

Por que funciona: a leitura não trava [R32], e um `UPDATE` que localiza a linha por índice único trava só o registro, sem o intervalo [R2]. Se dois processos leram a mesma linha, o segundo `UPDATE` já não a encontra como pendente e recebe contagem zero (análise). O esboço omite a ida para a DLQ depois da quinta tentativa, que precisa gravar as duas tabelas numa transação curta.

### Opção B: reserva em lote com SKIP LOCKED

Esboço para vários workers (análise, não executado). `Prisma.TransactionIsolationLevel.ReadCommitted` é o ponto que não pode faltar:

```ts
const ids = await prisma.$transaction(
  async (tx) => {
    const linhas = await tx.$queryRaw<{ id: string }[]>`
      SELECT id FROM webhook_outbox
      WHERE status = 'PENDING' AND nextAttemptAt <= ${now}
      ORDER BY nextAttemptAt
      LIMIT 20
      FOR UPDATE SKIP LOCKED`;
    const reservados = linhas.map((l) => l.id);
    if (reservados.length > 0) {
      await tx.webhookOutbox.updateMany({
        where: { id: { in: reservados } },
        data: { status: 'PROCESSING', lockToken, lockedUntil, attempts: { increment: 1 } },
      });
    }
    return reservados;
  },
  { isolationLevel: Prisma.TransactionIsolationLevel.ReadCommitted },
);
// a chamada HTTP só começa aqui, com a transação já confirmada
```

### Recuperar o evento quando o worker morre

- O Amazon SQS resolve a queda do consumidor com prazo de invisibilidade: a mensagem entregue fica escondida dos outros consumidores e volta a aparecer se não for apagada antes do prazo. O padrão é 30 segundos. [R14]
- A AWS recomenda um prazo igual ao tempo máximo normal de processamento, com renovação periódica (heartbeat) quando o tempo varia. Prazo longo demais atrasa a nova tentativa. [R14]
- Mesmo com o prazo de invisibilidade, a fila padrão do SQS não garante entrega única, por seguir o modelo at-least-once. [R14]
- Martin Kleppmann mostra o limite de qualquer reserva com prazo: um processo pode ficar pausado (coleta de lixo, disputa de CPU), perder o prazo sem perceber e agir depois que outro já assumiu. A saída é o fencing token, um número que cresce a cada reserva e que permite ao armazenamento recusar a escrita atrasada. [R15]
- O Solid Queue usa heartbeat por processo (padrão de 60 segundos) e considera morto quem fica 5 minutos sem sinal. Trabalhos de processo morto são marcados como falhos, não devolvidos à fila, e um trabalho preso continua reservado enquanto o processo estiver vivo. [R6]

Aplicação ao projeto (análise):

- **Prazo da reserva:** precisa ser maior que o timeout de 10 segundos ([09:42] Diego) mais a gravação do resultado. 60 segundos é um ponto de partida folgado, não um valor medido.
- **Reservar um evento por vez, logo antes de enviar.** Se o worker reservar 20 de uma vez e enviar em sequência, no pior caso o último começa depois de 190 segundos, com a reserva já vencida.
- **`lockToken` na gravação:** o worker atrasado não sobrescreve o resultado de quem assumiu. Isso protege o banco, mas não desfaz o POST que já saiu.
- **Contar a tentativa na reserva, não na falha.** Senão um evento que derruba o worker volta para sempre e nunca chega à DLQ.
- **Devolver reservas vencidas:** ler com `SELECT` comum os eventos em processamento com `lockedUntil` no passado e devolver cada um por id, repetindo a condição no `UPDATE`. Um `UPDATE` por faixa em `REPEATABLE READ` seria arriscado: num índice que começa por status, o intervalo antes do primeiro registro "processando" pode ser o mesmo onde entram os novos pendentes.

## 6. Tecnologias, Frameworks e Ferramentas

### MySQL 8.0 (`docker-compose.yml`)

- `SKIP LOCKED` existe desde a 8.0.1 [R5], então a imagem `mysql:8.0` do projeto atende.
- Comandos com `NOWAIT` ou `SKIP LOCKED` não são seguros para replicação baseada em comandos (statement-based). [R1]
- `READ COMMITTED` só aceita binlog baseado em linhas. Com `binlog_format=MIXED`, o servidor passa sozinho para o formato de linhas. [R3]

### Prisma 5.22.0 (`package.json`)

- O Prisma não tem opção nativa para `SELECT ... FOR UPDATE`. O pedido 17136, aberto em janeiro de 2023, segue aberto, sem prazo dado pela equipe. O contorno usado pela comunidade é `$queryRaw` com `FOR UPDATE`. [R19]
- `$queryRaw` devolve registros e `$executeRaw` devolve o número de linhas afetadas. Os dois podem ser usados dentro de transações, e `Prisma.join` monta a lista de um `IN`. [R20]
- No código do Prisma Client 5.22.0, a transação interativa tem por padrão `maxWait` de 2.000 ms e `timeout` de 5.000 ms. `isolationLevel` pode ser definido no cliente ou em cada transação. [R21]
- Quando o `timeout` da transação interativa vence, o motor do Prisma 5.22 desfaz a transação. [R22]
- A documentação do Prisma v6 lista para MySQL os níveis ReadUncommitted, ReadCommitted, RepeatableRead e Serializable, com RepeatableRead como padrão. Também pede para evitar chamadas de rede dentro da transação e para repetir a transação em caso de erro P2034. [R23]
- No motor do Prisma 5.22, o nível de isolamento no MySQL é definido com `SET TRANSACTION ISOLATION LEVEL`, antes do início da transação. [R24]
- No motor do Prisma 5.22, a atualização em massa que usa só um filtro vira um único `UPDATE ... WHERE` e devolve a contagem. Quando a operação chega com ids já selecionados (`has_selectors`), o motor passa por um caminho diferente. [R25, R38] Vale conferir no log de consultas qual dos dois o `updateMany` da reserva usa.
- O pool do Prisma v6 tem por padrão `num_physical_cpus * 2 + 1` conexões, com espera máxima de 10 segundos por uma conexão livre. A página consultada não cobre a v5. [R27]

O timeout HTTP de 10 segundos é maior que o limite padrão de 5 segundos da transação do Prisma. Com a chamada HTTP dentro da transação, um cliente que demorasse mais de 5 segundos já faria a transação ser desfeita, além de segurar travas (análise).

### Fila pronta de referência

O Solid Queue, fila em banco do ecossistema Rails, usa `FOR UPDATE SKIP LOCKED` e recomenda `READ COMMITTED` no MySQL: em `REPEATABLE READ`, as travas de intervalo nos índices consultados podem, sob carga alta, causar deadlock entre quem insere e quem reserva trabalhos. [R6]

## 7. Boas Práticas e Diretrizes Técnicas

O que as fontes recomendam:

- O manual, na página sobre deadlocks, recomenda para quem usa leituras com trava: tentar um nível mais baixo, como `READ COMMITTED`; manter transações curtas; ter índices bem escolhidos, conferidos com `EXPLAIN SELECT`; e estar sempre pronto para repetir a transação que falhar por deadlock. [R7]
- Em `REPEATABLE READ`, o manual não recomenda misturar na mesma transação comandos com trava e `SELECT` sem trava, porque cada tipo enxerga um estado diferente do banco. [R3]
- Um índice em `(key_part1, key_part2)` evita a ordenação quando a consulta fixa a primeira coluna numa constante e ordena pela segunda. Se o `EXPLAIN` mostra `Using filesort`, a ordenação não usou o índice. [R31]
- Cada registro de índice secundário no InnoDB carrega a chave primária, então chave primária longa ocupa mais espaço em todos os índices secundários. [R34]

Aplicação ao projeto (análise):

- **Um índice composto, não dois separados.** A reunião citou índice em status e em `created_at` ([09:08] Diego), sem dizer se seriam um ou dois. Como o backoff exige `nextAttemptAt`, o índice que atende à consulta é `(status, nextAttemptAt)`, com a ordenação pela segunda coluna. Na primeira tentativa, `nextAttemptAt` recebe o horário de criação, e a ordem dos eventos novos continua sendo a de chegada.
- **Buscar por status, nunca por "última posição lida".** Assim um evento confirmado com atraso ainda aparece no ciclo seguinte (seção 10).
- **O UUID decidido como id ([09:51] Larissa) continua adequado.** O custo é índice maior, sem efeito sobre a reserva.
- **Uma fonte de horário só.** Comparar datas gravadas pelo Prisma com `NOW()` do MySQL pode dar errado se o fuso da sessão for outro. Passar o horário como parâmetro evita isso.
- **Encerramento limpo:** ao receber SIGTERM, parar de reservar, esperar os envios em andamento (até 10 segundos) e gravar o resultado. O `src/server.ts` já trata os sinais, mas o encerramento dele não espera trabalho em andamento desse tipo.

## 8. Métricas e Critérios de Avaliação

Indicadores sugeridos (análise):

| O que medir | Como | Bom resultado |
| --- | --- | --- |
| Atraso do evento pendente mais antigo | horário atual menos o menor `nextAttemptAt` vencido | abaixo dos 10 segundos pedidos pelos clientes ([09:02] Marcos) |
| Reservas perdidas | gravações de resultado com contagem zero | zero em operação normal |
| Reservas vencidas devolvidas | contador da recuperação | só depois de queda ou deploy |
| Erro 1205 e deadlock em `changeStatus` | log da API | zero causado pela outbox |
| Linhas pendentes, em processamento e entregues | contagem por status | pendentes voltam perto de zero |

Referências externas para calibrar:

- Uma transação que espera por uma linha travada espera até `innodb_lock_wait_timeout`, cujo padrão é 50 segundos, e então recebe o erro 1205. [R10]
- Transação longa, mesmo só de leitura, faz crescer a `History list length`: em `REPEATABLE READ`, o InnoDB guarda versões antigas no undo log até que as transações que dependem delas terminem. O valor costuma ficar abaixo de alguns milhares. [R12]

**Teste que decide (análise):** com a transação de reserva aberta de propósito numa sessão, inserir um evento por outra. Em `REPEATABLE READ` com `FOR UPDATE`, a inserção deve esperar; na opção A e em `READ COMMITTED`, deve passar na hora. Esta pesquisa não executou o teste.

## 9. Casos de Uso e Aplicações Reais

### madewithlove: a outbox que derrubou as operações dos usuários

- Caso quase igual ao nosso (madewithlove, 15/07/2026): um worker de outbox lia `WHERE published_at IS NULL ORDER BY created_at LIMIT 100 FOR UPDATE SKIP LOCKED`, com índice em `(published_at, created_at)`, e publicava dentro da mesma transação. Resultado: 17 erros de espera por trava em menos de duas horas em produção, em operações de usuários que só inseriam na outbox. [R28]
- A causa no caso da madewithlove foi a trava de intervalo do `REPEATABLE READ` logo depois do último registro não publicado do índice, justamente onde cai toda linha nova. `SKIP LOCKED` não evita isso, porque só pula linhas travadas. [R28]
- A correção da madewithlove foi rodar a transação do worker em `READ COMMITTED` e baixar o lote de 100 para 20. O artigo não traz medições depois da correção. O problema não aparecia no `EXPLAIN`, só em `SHOW ENGINE INNODB STATUS` no momento certo. [R28]

### Shopify: reservas de estoque

- A Shopify (12/05/2026) relata o mesmo efeito em reservas de estoque no MySQL: `SELECT ... FOR UPDATE SKIP LOCKED` numa tabela vazia criou trava de intervalo, inclusive no registro supremum, bloqueou a transação que repunha linhas e podia causar deadlock. O time adotou `READ COMMITTED` nessas transações. [R29]
- Ainda na Shopify: houve deadlock quando duas operações tocavam duas tabelas em ordens diferentes, resolvido com uma ordem única de travas. Trocar a chave auto-incremento por uma chave primária composta com as colunas do filtro reduziu de duas para uma as travas por linha. [R29]

### 37signals: fila no MySQL em volume alto

O Solid Queue na 37signals (18/12/2023) executava cerca de 5,6 milhões de trabalhos por dia, com 1.300 consultas de polling por segundo, média de 110 µs por consulta e 0,02 linha examinada por consulta. O desenho mantém a tabela consultada o menor possível, com trabalhos futuros, em andamento e falhos separados dos prontos, e usa um índice de cobertura que também serve para ordenar. [R30]

### Percona: medição de três formas de consumir a fila

Medição da Percona (Marco Tusa, agosto de 2020, no notebook do autor): com fila parada de 15.000 itens e 5 consumidores, processar em blocos e usar `SKIP LOCKED` levaram o mesmo tempo total (4.311 ms). Com 5 escritores e 5 consumidores por 20 segundos, `SKIP LOCKED` foi a única abordagem que esvaziou a fila; sobraram 53 linhas com blocos e 143.863 no processamento de uma em uma. Os números não representam um servidor de produção. [R9]

### Stripe e GitHub: o que o cliente recebe

- A Stripe avisa que o mesmo evento pode chegar mais de uma vez e manda registrar os ids já processados. Também não garante a ordem de entrega e pede para não usar a data de criação (`created`, em segundos) para ordenar nem deduplicar. Ela repete entregas por até três dias, com atraso exponencial. [R16]
- O GitHub mantém o mesmo `X-GitHub-Delivery` quando uma entrega é reenviada a pedido, e espera resposta 2XX em até 10 segundos. [R17]
- O GitHub não reenvia sozinho as entregas que falharam. [R18]

A decisão de at-least-once com `X-Event-Id` ([09:26] Larissa) tem apoio nas duas. A comparação feita na reunião ([09:25] Diego) vale por inteiro para a Stripe. Para o GitHub, vale o identificador estável, mas não a repetição automática (análise).

## 10. Riscos, Desafios e Limitações

| Risco | Efeito | Como reduzir |
| --- | --- | --- |
| Trava de intervalo sobre os pendentes | `changeStatus` espera ou falha | Opção A, ou `READ COMMITTED` na opção B (análise) |
| Queda entre o POST e a gravação | Cliente recebe de novo | Sem solução do nosso lado; `X-Event-Id` igual em toda repetição (análise) |
| Dois workers por engano, em deploy ou escala | Disputa por eventos e perda de ordem | Reserva condicional desde o início; parar o antigo antes de subir o novo (análise) |
| Evento em retry ultrapassado por outro do mesmo pedido | Cliente recebe fora de ordem mesmo com um worker | Ver DR-DEC-03 |
| Cliente lento | Fila inteira atrasa | Ver DR-DEC-05 |
| Mudança de status concorrente | Dois eventos diferentes para a mesma transição | Ver DR-DEC-06 |

Detalhes que sustentam a tabela:

- **O que sobra depois do erro:** no estouro da espera por trava, o InnoDB desfaz só o comando que esperava, a menos que `innodb_rollback_on_timeout` esteja ligado. No deadlock, desfaz a transação inteira, e o manual manda repeti-la inteira. [R11]
- **Efeito em cadeia nos pedidos (análise):** a inserção do evento vem depois das atualizações de estoque e do pedido em `src/modules/orders/order.service.ts`. Se ela esperar, a transação segura essas linhas e atrasa outros pedidos com os mesmos produtos.
- **Ordem de commit:** Oskar Dudycz, sobre outbox em Postgres: o número de sequência é dado antes do commit, então uma linha com número menor pode ficar visível depois de outra com número maior. Um leitor que guarda "a última posição lida" pode pular essa linha e perder a mensagem. [R33] O valor de `AUTO_INCREMENT` é dado quando a linha é inserida, cresce sempre entre inserções concorrentes e não volta atrás em caso de rollback, então a sequência pode ter buracos. [R37] O mesmo cuidado vale, portanto, no MySQL (análise).
- **Visão contrária sobre `SKIP LOCKED`:** um usuário abriu em junho de 2023 o relato 111637, dizendo que filas no MySQL 8.0 com `SKIP LOCKED` ainda sofriam deadlocks frequentes, por causa da ordem das travas entre índice secundário e índice primário. A equipe do MySQL não reproduziu o caso, e o relato está como "Can't repeat". Serve de alerta, não de prova. [R8]

**Limites desta pesquisa:** não encontrei fonte confiável com medição do limite de vazão de uma outbox no MySQL com um único worker e chamadas HTTP. Um artigo antigo muito citado, contrário a usar MySQL como fila ("5 subtle ways you're using MySQL as a queue"), não pôde ser aberto, então nada aqui se apoia nele. Os esboços de código não foram executados.

## 11. Considerações de Segurança, Confiabilidade e Governança

- **Mesmo id em toda repetição (análise):** o `X-Event-Id` precisa ser gravado na inserção e reutilizado no retry, na recuperação de reserva vencida e no replay da DLQ. Um id novo no replay anula a deduplicação do cliente. A reunião decidiu que o replay recoloca o evento na outbox como pendente ([09:18] Diego), sem falar do id.
- **Promessa ao cliente (análise):** a documentação do portal ([09:26] Marcos) deve dizer que há repetição e que a ordem pode mudar em caso de falha, se DR-DEC-03 ficar assim.
- **Isolamento só no worker (análise):** se a opção B for adotada, `READ COMMITTED` deve valer apenas na transação de reserva. A API continua no nível atual.
- **Versão do banco:** ver o fim de vida do MySQL 8.0 na seção 12.

## 12. Tendências e Evolução Futura

- O MySQL 8.0 chegou ao fim de vida em abril de 2026 e, desde 21/04/2026, está em Sustaining Support da Oracle. [R36] O projeto usa `mysql:8.0` em `docker-compose.yml`. Isso não muda a escolha da reserva, mas pede um plano de atualização separado (análise).
- Se o volume crescer, a ordem natural de evolução é (análise): envios paralelos limitados no mesmo processo, depois vários workers com a opção B e partição por pedido, e só então CDC. A reunião já deixou a partição por `order_id` ou o lock pessimista para o futuro ([09:13] Diego).

## 13. Impactos e Relações com o Ecossistema

(análise, a partir da leitura do código)

- **`src/modules/orders/order.service.ts`:** `changeStatus` recebe a inserção do evento. Ela deve vir depois do `tx.order.update`, para que a trava da linha do pedido ponha em fila os eventos de um mesmo pedido.
- **`prisma/schema.prisma`:** nova tabela com o índice `(status, nextAttemptAt)`. As datas do projeto são `DATETIME(3)`, com precisão de milissegundos, então dois eventos podem ter o mesmo horário.
- **`src/config/database.ts`:** `createPrismaClient` já permite criar a instância separada do worker ([09:30] Bruno). Mais um processo significa mais um pool de conexões no mesmo banco.
- **`src/shared/logger/index.ts`:** o logger grava `service: 'order-management-api'` fixo. O worker precisa de outro nome para os logs não se misturarem.
- **`tests/orders.test.ts`:** lugar natural para o teste de inserção durante a reserva e para o de duas mudanças de status simultâneas.
- **Operação:** o deploy precisa garantir um worker só, ou aceitar um curto período com dois.

## 14. Decisões e Oportunidades Técnicas (ADRs Candidatos)

Não são candidatas, porque o time já decidiu e a pesquisa não encontrou motivo para rever: outbox no MySQL, polling de 2 segundos, worker em processo separado e entrega at-least-once com `X-Event-Id`.

### DR-DEC-01: Como o worker reserva um evento antes de enviar?
- **Situação:** em aberto na reunião ([09:13] Diego), que deixou lock pessimista e vários workers para o futuro, sem definir a reserva
- **Alternativas:** (análise) (1) `SELECT` comum e `UPDATE` condicional por id: simples, sem SQL direto, não trava a leitura, mas faz uma escrita por evento e desperdiça tentativas com muitos workers. (2) `FOR UPDATE SKIP LOCKED` em `READ COMMITTED`: reserva em lote e escala melhor, mas exige `$queryRaw` e cuidado com o isolamento. (3) `SKIP LOCKED` no isolamento padrão: rejeitar, porque pode travar a inserção do pedido. (4) Transação aberta durante o HTTP: rejeitar, pelo mesmo motivo e pelo limite de 5 segundos do Prisma.
- **Critérios de escolha:** quantos workers vão rodar, risco para `changeStatus`, simplicidade no Prisma 5.22
- **O que a pesquisa indica:** leitura comum não trava [R32]. `SKIP LOCKED` no isolamento padrão causou incidente ou bloqueio em dois casos reais [R28, R29], e o Solid Queue recomenda `READ COMMITTED` [R6]. Recomendação (análise): opção 1 enquanto houver um worker, opção 2 quando houver vários.

### DR-DEC-02: O que acontece com um evento reservado quando o worker morre?
- **Situação:** só da pesquisa
- **Alternativas:** (1) reserva com prazo e código próprio: recupera sozinha, mas pode repetir um envio que só estava lento. (2) Heartbeat por processo: detecta a queda sem prender o prazo ao tempo de envio, com mais código e uma tabela a mais. (3) Ao iniciar, devolver tudo que está em processamento: simples, mas incorreto se houver dois workers. (4) Recuperação manual: evita a repetição automática, mas deixa evento parado.
- **Critérios de escolha:** duração previsível do envio, tempo aceitável de recuperação, chance de haver dois processos
- **O que a pesquisa indica:** o SQS usa prazo com nova entrega [R14], e o Solid Queue usa heartbeat e marca como falho [R6]. Nenhum prazo elimina a execução dupla, daí o código que barra a escrita atrasada [R15]. Recomendação (análise): opção 1, com prazo maior que os 10 segundos do HTTP. A reunião citou o status "processando" ([09:08] Diego), mas não disse como se sai dele.

### DR-DEC-03: O que fazer com os próximos eventos de um pedido quando um deles está em retry?
- **Situação:** decidido na reunião ([09:13] Larissa): ordem garantida só por order_id, enquanto houver um único worker
- **Alternativas:** (1) Segurar os eventos seguintes do mesmo pedido, por webhook: mantém a ordem, mas um evento com falha segura os outros por quase 15 horas. (2) Enviar mesmo assim: entrega rápida, sem garantia de ordem; o cliente se orienta por `timestamp`, `from_status` e `to_status`.
- **Critérios de escolha:** o que é pior para o cliente, receber tarde ou receber fora de ordem
- **O que a pesquisa indica:** contraria a premissa da reunião. Com backoff de 1 minuto, o evento PAID que falhou fica para depois, e o PROCESSING do mesmo pedido sai antes, mesmo com um só worker (análise). A Stripe não garante ordem e avisa o cliente [R16]. Recomendação (análise): opção 2, corrigindo a promessa. Se o time preferir a opção 1, convém uma coluna `AUTO_INCREMENT` de sequência ao lado do UUID, porque `createdAt` em milissegundos pode empatar.

### DR-DEC-04: A outbox guarda uma linha por evento ou uma por evento e webhook?
- **Situação:** só da pesquisa
- **Alternativas:** (1) Uma linha por evento: menos linhas, mas se um cliente tem dois webhooks e só um falha, o retry reenvia para os dois. (2) Uma linha por evento e webhook: cada destino tem tentativas, prazo e DLQ próprios, com mais linhas e uma consulta aos webhooks dentro da transação do pedido. (3) Evento numa tabela e entregas em outra: separa bem os papéis, com mais uma tabela.
- **Critérios de escolha:** quantos webhooks um cliente terá, necessidade de histórico por entrega
- **O que a pesquisa indica:** não há fonte externa específica; é uma dedução do desenho (análise). A reunião permitiu vários webhooks por cliente ([09:44] Sofia) e filtra na inserção ([09:34] Bruno), mas não tratou do estado por destino. Recomendação (análise): opção 2, com `X-Event-Id` igual nas linhas do mesmo evento e `X-Webhook-Id` diferente. É a causa de repetição mais fácil de evitar agora e mais cara de corrigir depois.

### DR-DEC-05: O worker único envia em sequência ou com paralelismo limitado?
- **Situação:** só da pesquisa
- **Alternativas:** (1) Em sequência: simples e mais fácil de ordenar, mas cada cliente lento segura todos por até 10 segundos. (2) Paralelismo limitado no mesmo processo, sem enviar ao mesmo tempo dois eventos do mesmo pedido: mantém um só worker e isola a lentidão, com um pouco mais de código. (3) Vários workers: exige a opção 2 de DR-DEC-01 e perde a ordem.
- **Critérios de escolha:** volume no pico, que ainda não se sabe, e quantos clientes lentos existem
- **O que a pesquisa indica:** dois eventos que esgotem o timeout de 10 segundos ([09:42] Diego) somam 20 segundos, acima do limite de 10 segundos que os clientes chamam de tempo real ([09:02] Marcos). Não encontrei medição externa para esse cenário. Recomendação (análise): opção 2, com limite pequeno e também por cliente.

### DR-DEC-06: Como impedir que a mesma transição gere dois eventos?
- **Situação:** só da pesquisa
- **Alternativas:** (1) Atualizar o pedido só se o status ainda for o lido, e responder conflito se não for: pouca mudança, sem trava extra. (2) Ler o pedido com `FOR UPDATE` no início: põe as mudanças em fila, com SQL direto. (3) Não tratar: o cliente recebe dois eventos com ids diferentes, que ele não consegue deduplicar.
- **Critérios de escolha:** menor mudança no código existente, resposta clara para quem perde a disputa
- **O que a pesquisa indica:** `changeStatus` lê o pedido com uma leitura comum e depois atualiza só pelo id, em `src/modules/orders/order.service.ts`. Leitura comum não trava, e a escrita enxerga linhas confirmadas depois da foto [R32]. Logo, duas requisições simultâneas podem passar na validação e gravar a mesma transição duas vezes (análise, por leitura do código, sem reproduzir). O estoque também poderia ser debitado duas vezes. Recomendação (análise): opção 1, feita antes do débito de estoque.

## 15. Próximos Passos e Aplicação Prática

(análise)

1. Decidir DR-DEC-04 e DR-DEC-01 antes de modelar a tabela, porque definem as colunas e o índice.
2. Levar DR-DEC-03 à próxima conversa do time, já que muda uma garantia anunciada.
3. Descobrir o volume no pico, onde o MySQL de produção roda, o formato do binlog e como o worker será implantado.
4. Testar num MySQL 8.0 local: inserção durante a reserva (seção 8); dois workers ao mesmo tempo; queda do worker logo depois do POST; duas mudanças de status simultâneas no mesmo pedido.
5. Conferir no log de consultas do Prisma 5.22 que o `updateMany` da reserva vira um único `UPDATE`.
6. Registrar as decisões aprovadas em `docs/adrs/` e detalhar o fluxo em `docs/FDD.md`.

## 16. Referências e Leituras Recomendadas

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

### Fontes do projeto

- `TRANSCRICAO.md`
- `docker-compose.yml`, `package.json`, `package-lock.json`
- `prisma/schema.prisma`
- `src/modules/orders/order.service.ts`, `src/modules/orders/order.status.ts`
- `src/config/database.ts`, `src/server.ts`, `src/shared/logger/index.ts`
- `tests/orders.test.ts`
