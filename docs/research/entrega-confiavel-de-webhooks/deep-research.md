# Deep Research: Entrega confiável de webhooks

**Título:** Entrega confiável de webhooks de saída em Node.js com MySQL
**Versão:** 1.0
**Data:** 2026-12-22
**Responsável:** Claude (IA), para revisão do time técnico

**Como ler:** `[R1]` indica uma fonte externa, listada na seção 16. `[hh:mm] Nome` indica uma fala da reunião. "(análise)" indica dedução ou recomendação de quem escreveu esta pesquisa, que não é decisão do time.

## 1. Contexto e Motivação

Três clientes B2B pediram para ser avisados quando o status dos pedidos muda. Hoje eles consultam `GET /orders` de tempos em tempos, o que deixa a integração lenta e cara ([09:00] Marcos). Para eles, qualquer atraso abaixo de 10 segundos já serve ([09:02] Marcos). O fluxo é só de saída, da plataforma para o cliente ([09:02] Marcos).

O time já escolheu a abordagem: outbox no MySQL, worker separado com polling, retry com backoff, DLQ e assinatura HMAC ([09:48] Larissa). Esta pesquisa não reabre essas escolhas. Ela compara cada uma com a documentação de quem opera webhooks em escala e mostra o que falta decidir antes dos ADRs.

O que a comparação mostra, em resumo (análise):

1. O desenho geral está alinhado ao mercado. Outbox, entrega at-least-once, ID de evento, retry com backoff e DLQ aparecem nas fontes consultadas.
2. A promessa de ordem por pedido não se sustenta quando há retry, mesmo com um único worker (DR-DEC-05).
3. A assinatura só do corpo deixa `X-Timestamp` e `X-Event-Id` sem proteção (DR-DEC-06).
4. A convivência de 24 horas entre secrets mantém válido um secret vazado, que foi o caso citado para justificar a rotação (DR-DEC-07).
5. A reunião não tratou de SSRF, de autorização por cliente, nem de quantas entregas um evento gera quando há mais de um endpoint (DR-DEC-10, DR-DEC-11 e DR-DEC-12).

O volume de eventos, a hospedagem e as regras de retenção de dados não aparecem no material. Onde a resposta depende disso, o texto mostra os cenários em vez de supor um número (análise).

## 2. Fundamentos e Conceitos-Chave

### Outbox transacional

O outbox grava a mensagem no banco, na mesma transação que altera a entidade de negócio, e um processo separado envia a mensagem depois. A mensagem sai se, e somente se, a transação confirmar [R1].

Isso resolve o problema de escrever em dois lugares. Um job enfileirado no meio da transação, fora do banco, pode rodar antes do commit ou continuar na fila depois de um rollback. Se for enfileirado depois do commit, uma queda entre os dois passos perde o trabalho em silêncio [R4].

### Entrega at-least-once e idempotência

O processo que envia pode publicar a mesma mensagem mais de uma vez, por exemplo se cair depois de publicar e antes de registrar que publicou. Por isso o consumidor precisa ser idempotente [R1].

At-least-once significa que o evento chega uma ou mais vezes. A repetição não é defeito do retry: basta o cliente processar o evento e a resposta 2xx se perder no caminho (análise).

### Backoff, jitter e DLQ

- **Backoff exponencial:** o intervalo cresce a cada falha (análise).
- **Jitter:** variação aleatória no intervalo, para que tentativas de vários eventos não caiam no mesmo instante (análise).
- **DLQ (dead letter queue):** lugar para onde vai o evento que esgotou as tentativas, com o motivo da falha (análise). No projeto, será a tabela `webhook_dead_letter` ([09:18] Diego).

### HMAC, replay e tolerância

HMAC-SHA256 gera uma assinatura a partir de um secret que as duas partes conhecem. Um ataque de replay reenvia uma requisição legítima que foi capturada, e a assinatura continua conferindo. Por isso os esquemas mais completos incluem um horário no conteúdo assinado e o cliente rejeita o que for antigo demais (análise). A seção 5 mostra o que cada provedor assina.

### SSRF

SSRF acontece quando alguém faz o servidor acessar um endereço que ele não deveria, como um serviço interno (análise). A OWASP lista webhooks entre os recursos que abrem espaço para SSRF, porque o servidor acessa um endereço escolhido pelo usuário [R43]. A PlanetScale chama SSRF de a principal vulnerabilidade de qualquer serviço de webhooks [R54].

### Bloqueio de início de fila

Em uma fila única e sequencial, um item lento segura todos os que vêm depois. Em webhooks, o item lento é o endpoint de um cliente que demora ou não responde (análise).

## 3. Panorama e Abordagens Existentes

### Como o evento sai do sistema

| Abordagem | O que ganha | O que custa | Situação no projeto |
| --- | --- | --- | --- |
| Chamada HTTP dentro da transação | Simples, sem componente novo (análise) | Cliente lento trava a mudança de status. A documentação do Prisma também desaconselha rede dentro da transação [R18] | Descartada ([09:04] Bruno) |
| Outbox com polling | Funciona com qualquer banco SQL [R2] | Difícil publicar em ordem [R2] e carga a cada consulta [R3] | Escolhida ([09:08] Larissa) |
| Outbox com CDC (leitura do log) | Eventos na ordem de commit e sem consulta repetida [R3] | Mais um componente para operar (análise) | Não discutida |
| Outbox que repassa para fila dedicada | Escala melhor com vários workers [R4] | Exige a fila, como Redis, e a operação dela (análise) | Redis descartado por exigir infraestrutura ([09:07] Larissa) |
| Execução durável (Temporal e similares) | Cuida de retry e estado pelo time [R3] | Plataforma nova e outro modelo de programação (análise) | Não discutida |
| Servidor de webhooks pronto | Retry, assinatura e isolamento prontos (análise) | Banco e linguagem fora da stack [R58, R59] | Não discutida |

Detalhes que a tabela resume:

- A leitura por polling funciona com qualquer banco SQL, mas publicar em ordem é "tricky" (difícil de acertar) [R2].
- Gunnar Morling prefere a leitura do log sempre que possível, porque o polling pode criar picos de carga a cada consulta. Ele também diz que o custo extra de escrita da outbox costuma ser insignificante e mais teórico do que demonstrado [R3].
- Vários workers disputando locks de jobs no próprio banco não escalam bem sob carga alta, e transações longas aumentam o tempo para um worker achar um job livre. A saída proposta é um processo que lê a tabela em lote e repassa a uma fila dedicada, como o Redis [R4].
- Motores de execução durável, como Temporal, Restate e DBOS, podem dispensar o time de cuidar de outbox e retries. Confirmar em duas fases (2PC) reduz a disponibilidade, porque o serviço passa a depender do banco e do broker ao mesmo tempo [R3].

### Push, consulta ou os dois

O webhook empurra o evento. A alternativa, ou o complemento, é o cliente consultar uma lista de eventos.

- A Stripe permite listar eventos não entregues dos últimos 30 dias pela API, com o filtro `delivery_success`, para o cliente se recuperar de uma queda [R67].
- A Svix oferece um endpoint de consulta em que o cliente lê a lista de eventos no próprio ritmo e guarda a posição (`offset`) [R34].
- A Shopify não garante ordem dentro de um tópico nem entre tópicos do mesmo recurso. Sugere ordenar pelo header `X-Shopify-Triggered-At` ou pelo `updated_at` do payload, e recomenda uma rotina de reconciliação, porque a entrega não é garantida [R27].

Para este projeto, o `GET /orders` que já existe pode servir de reconciliação: o cliente usa o webhook para reagir rápido e uma consulta esparsa para conferir se perdeu algo (análise).

### Payload completo ou só identificadores

A Stripe recomenda eventos "thin", só com identificadores, para integrações novas, e o cliente busca o estado atual na API. Indica o formato snapshot quando é preciso ver o recurso em um ponto no tempo ou auditar os campos alterados. O snapshot pode chegar desatualizado e fica preso a uma versão da API [R21].

### Políticas de retry lado a lado

A tabela compara a política decidida com a de provedores conhecidos.

| Quem envia | Tentativas e janela | Timeout | Endpoint que falha sempre |
| --- | --- | --- | --- |
| Projeto | 5 tentativas, 1m/5m/30m/2h/12h ([09:17] Larissa) | 10 s ([09:42] Diego) | Não discutido |
| Stripe | Até três dias, atraso exponencial [R20] | Não informado na página lida | Interrompe as tentativas se o destino for desativado [R20] |
| Shopify | 8 vezes em 4 horas [R28] | 5 s [R28] | Remove a assinatura [R28] |
| Slack | Até 3 retries: imediato, 1 min, 5 min [R30] | 3 s [R30] | Suspende acima de 95% de falha em 60 min [R30] |
| Svix | 8 tentativas em cerca de 27,5 h [R31] | 30 s [R31] | Desativa após 5 dias [R31] |
| GitHub | Nenhum reenvio automático [R22] | 10 s [R23] | Reenvio manual [R22] |
| EventBridge | 24 h ou 185 tentativas [R57] | 5 s [R57] | DLQ ou descarte [R57] |
| Standard Webhooks | Vários dias, exemplo de 75,5 h [R38] | 15 a 30 s [R38] | Desativar e avisar [R38] |

A janela de quase 15 horas do projeto fica no meio do mercado: maior que a da Shopify, menor que a da Svix, a do EventBridge e a da Stripe (análise).

Os detalhes de cada política:

- A Stripe tenta por até três dias, com atraso exponencial, em modo de produção [R20].
- A Shopify tenta 8 vezes em 4 horas, considera falha se o cliente não responde em 5 segundos e remove a assinatura se as falhas continuam [R28].
- O Slack espera resposta em até 3 segundos e tenta de novo até três vezes: quase imediatamente, após 1 minuto e após 5 minutos. Com um recurso opcional, segue de hora em hora por 24 horas [R30].
- A Svix faz 8 tentativas no total: imediata, 5 segundos, 5 minutos, 30 minutos, 2 horas, 5 horas, 10 horas e mais 10 horas, cerca de 27,5 horas ao todo. A resposta tem de chegar em 30 segundos [R31].
- O Standard Webhooks recomenda uma agenda de vários dias com backoff exponencial e jitter. O exemplo da especificação soma 75,5 horas. O timeout sugerido fica entre 15 e 30 segundos [R38].
- O EventBridge, da AWS, usa timeout de 5 segundos e, por padrão, até 24 horas ou 185 tentativas nos event buses. Depois disso manda para a DLQ, se houver uma, ou descarta [R57].
- O GitHub espera uma resposta 2XX em até 10 segundos [R23].
- O GitHub não reenvia automaticamente entregas que falharam. O dono do webhook reenvia à mão ou com um script [R22].

## 4. Arquiteturas e Modelos de Aplicação

### Fluxo decidido, com os pontos que faltam (análise)

O diagrama junta o que a reunião definiu e marca com "?" o que ficou sem definição.

```mermaid
flowchart LR
  A[changeStatus] -->|mesma transação| B[(orders e order_status_history)]
  A -->|mesma transação| C[(webhook_outbox)]
  W[Worker separado] -->|polling 2s| C
  W -->|checagem de IP ?| E[Endpoint do cliente]
  E -->|2xx| D[entregue]
  E -->|falha| R{ainda há tentativa?}
  R -->|sim| C
  R -->|não| Q[(webhook_dead_letter)]
  Q -->|replay por ADMIN| C
  W -->|limite por endpoint ?| E
```

### Como a ordem se perde com um único worker (análise)

O worker único processa por ordem de criação ([09:12] Diego). O exemplo mostra o que acontece quando a primeira entrega falha.

```mermaid
sequenceDiagram
  participant W as Worker único
  participant C as Cliente
  W->>C: PAID (falha)
  Note over W: PAID agendado para daqui a 1 minuto
  W->>C: PROCESSING (2xx)
  W->>C: PAID, segunda tentativa (2xx)
  Note over C: PAID chegou depois de PROCESSING
```

Para manter a ordem, os eventos seguintes do mesmo pedido teriam de esperar o primeiro terminar ou ir para a DLQ. No pior caso, seriam quase 15 horas de espera por um evento (análise).

### Um evento, vários endpoints (análise)

A reunião previu clientes com mais de um webhook ([09:44] Sofia), mas não disse o que acontece na outbox nesse caso. Há dois modelos:

| Modelo | Vantagem | Custo |
| --- | --- | --- |
| Uma linha por evento, com a lista de destinos | Grava uma linha só na transação | Se um destino falha e outro não, a linha não tem um status único |
| Uma linha por evento e por endpoint | Cada destino tem status, tentativas e DLQ próprios | Mais linhas na transação do pedido, e o ID do evento não pode ser a chave da linha |

A Shopify usa dois identificadores: `X-Shopify-Webhook-Id` identifica a entrega e se repete nos retries, e `X-Shopify-Event-Id` é igual em todas as assinaturas que receberam o mesmo evento [R29].

### Estados de uma entrega (análise)

A reunião citou quatro estados: pendente, processando, falhou e entregue ([09:08] Diego). O estado "processando" precisa de um prazo. Se o worker cair no meio do envio, a linha fica presa nele e nunca mais é lida.

```mermaid
stateDiagram-v2
  [*] --> pendente
  pendente --> processando: worker reserva, com prazo
  processando --> entregue: 2xx
  processando --> pendente: falha, com nova data
  processando --> pendente: prazo venceu
  processando --> falhou: tentativas esgotadas
  falhou --> pendente: replay
```

A Atlassian usa a mesma ideia no controle de concorrência: cada reserva expira em pouco tempo, para uma queda não prender capacidade [R52].

### Colunas da outbox

O Debezium, ferramenta de CDC, espera por padrão uma tabela com as colunas `id`, `aggregatetype`, `aggregateid`, `type` e `payload`, e usa o `aggregateid` como chave para manter a ordem por agregado no Kafka [R5].

Usar colunas equivalentes desde o início deixaria aberta a troca de polling por CDC no futuro (análise).

## 5. Estratégias, Algoritmos e Mecanismos

### Ler a outbox sem atrapalhar os pedidos

`SKIP LOCKED` devolve só as linhas que não estão travadas, sem esperar. O manual avisa que o resultado é uma visão inconsistente dos dados, imprópria para uso geral, mas útil para tabelas parecidas com filas. Também avisa que esses comandos não são seguros para replicação baseada em statement [R7].

No nível padrão do InnoDB, REPEATABLE READ, uma leitura com lock por faixa usa gap locks ou next-key locks e bloqueia inserções de outras sessões naquele intervalo. Em READ COMMITTED o InnoDB trava só os registros de índice e permite inserir ao lado, com duas condições: podem aparecer linhas fantasma e o log binário precisa ser baseado em linha [R8].

Esse detalhe importa aqui porque quem insere na outbox é a transação do `changeStatus`. Se o worker ler com `FOR UPDATE` no nível padrão, pode bloquear a mudança de status de um pedido (análise). A Shopify trocou Redis por MySQL na reserva de estoque, com `SKIP LOCKED`. Encontrou gap locks em tabela vazia, inclusive no registro "supremum", que bloqueavam a transação de inserção e podiam gerar deadlock. Resolveu passando essas transações para READ COMMITTED [R9].

Há três formas de ler, em ordem de custo (análise):

1. **Um worker, `SELECT` simples sem lock.** Não há disputa e não há gap lock. Basta enquanto existir mesmo só um worker.
2. **Um worker garantido por lock nomeado.** Cobre o caso em que um deploy sobe o novo antes de o antigo terminar.
3. **Vários workers com `FOR UPDATE SKIP LOCKED` em READ COMMITTED.** Permite escalar, mas perde a ordem entre pedidos e exige cuidado com o mesmo pedido em dois workers.

`GET_LOCK()` cria um lock nomeado e exclusivo por sessão, no servidor inteiro. Ele só sai com `RELEASE_LOCK()` ou com o fim da sessão, e não é liberado em commit nem em rollback [R15]. Com o pool de conexões do Prisma, a sessão do lock precisa ser sempre a mesma, o que torna essa opção menos simples do que parece (análise).

O exemplo ilustra a reserva curta da opção 3, com nomes de coluna hipotéticos (análise). A chamada HTTP fica fora da transação.

```sql
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
START TRANSACTION;
SELECT id FROM webhook_outbox
 WHERE status = 'PENDING' AND next_attempt_at <= NOW(3)
 ORDER BY next_attempt_at, id
 LIMIT 20
 FOR UPDATE SKIP LOCKED;
UPDATE webhook_outbox
   SET status = 'PROCESSING', locked_until = NOW(3) + INTERVAL 60 SECOND
 WHERE id IN (/* ids lidos acima */);
COMMIT;
```

A cada ciclo, uma segunda consulta devolve para pendente as linhas com `locked_until` vencido (análise).

O índice comentado na reunião cobre status e `created_at` ([09:08] Diego). Com retry agendado, a consulta também precisa filtrar pela data da próxima tentativa. Sem isso, eventos que esperam 12 horas continuam no topo da lista dos "mais antigos" e ocupam o lote (análise).

O Prisma não tem `FOR UPDATE` nas consultas `find*()`. O pedido está aberto desde janeiro de 2023, e a saída relatada é SQL bruto com `$queryRaw` dentro da transação [R19].

O Prisma usa o nível de isolamento configurado no banco, que no MySQL é REPEATABLE READ, e aceita outro nível por transação. Conflito de escrita ou deadlock volta como erro `P2034`, e a recomendação é repetir a transação [R18].

### Ordem entre transações

Com transações paralelas, a ordem das linhas na outbox pode não ser a ordem dos commits, e campos de timestamp ou de sequência não resolvem isso. A leitura do log do banco (CDC) evita o problema porque os eventos saem na ordem de commit [R3]. Como o worker busca por status, e não por "maior que o último lido", essa inversão não causa perda de evento, só troca de ordem (análise).

### Ordem na entrega

- A Stripe não garante a ordem de entrega e pede que o cliente não use o campo `created` para ordenar nem para detectar duplicação, porque ele tem precisão de segundos [R20].
- A Wise avisa que notificações podem chegar fora de ordem e orienta comparar `data.occurred_at`. O campo `sent_at` indica o envio, não a ocorrência. Um dos eventos, `balances#update`, traz um número de sequência em que valor maior é sempre mais recente e buracos não indicam perda [R37].
- Para a Svix, ordem estrita custa caro: ou uma falha bloqueia todas as mensagens seguintes, ou a ordem se perde. Mesmo enviando em ordem, o cliente pode terminar o processamento fora dela. A empresa sugere enviar identificadores e deixar o cliente buscar o estado atual, e não recomenda números de sequência [R32].
- O modo FIFO da Svix entrega em ordem, mas cada chamada espera o sucesso da anterior, com vazão menor. O envio em lotes compensa parte da perda [R33].

A Wise oferece um número de sequência e a Svix desaconselha. As duas posições tratam de coisas diferentes: a Wise dá um dado para o cliente descartar o que é velho, e a Svix critica exigir que o cliente espere e reordene (análise).

O payload decidido já tem `from_status` e `to_status` ([09:43] Diego). Com a máquina de estados de `src/modules/orders/order.status.ts`, que só anda para frente, o cliente consegue perceber que um evento é antigo. A documentação para clientes precisa explicar isso (análise).

### Classificar a falha antes de repetir

- A Hookdeck trata 5xx e 429 como erros que valem retry, e os demais 4xx, inclusive o `410 Gone`, como permanentes, que vão direto para a DLQ. Recomenda full jitter, com `delay = random(0, exponential_delay)` [R48].
- O EventBridge repete apenas em `401`, `407`, `409`, `429` e `5xx`. Outros 4xx e os 3xx não são repetidos [R57].
- No Standard Webhooks, `410 Gone` significa que o cliente não quer mais receber e o envio deve parar. Em `429`, `502` e `504`, a recomendação é reduzir o ritmo [R38].
- O Slack deixa o cliente recusar o retry de um evento com o header `x-slack-no-retry: 1` [R30].
- `Retry-After` é o header padrão para o servidor dizer quanto tempo esperar antes da próxima requisição, em data ou em segundos [R45]. A Svix o respeita com teto de 7 dias [R31].
- Stripe e Standard Webhooks tratam redirecionamento 3xx como falha de entrega [R20, R38]. O Slack segue até dois redirecionamentos [R30].

As fontes discordam sobre 4xx. A Hookdeck só repete 429 e 5xx, e o EventBridge também repete 401, 407 e 409. A Stripe trata qualquer resposta fora de 2xx como falha a repetir [R20]. Um 401 ou 404 pode ser um erro de deploy do cliente que se resolve em uma hora, então repetir 4xx é mais seguro para não perder evento, e parar cedo é mais econômico (análise).

### Contar as tentativas (análise)

"5 tentativas" e cinco intervalos não fecham sem uma definição. Os dois jeitos de ler dão resultados bem diferentes:

| Leitura | Envios | Tempo entre a primeira falha e o último envio |
| --- | --- | --- |
| 1 envio inicial e 5 retries | 6 | 1 + 5 + 30 + 120 + 720 = 876 min, ou 14h36 |
| 5 envios no total, contando o primeiro | 5 | 1 + 5 + 30 + 120 = 156 min, ou 2h36 |

A fala "quase 15 horas entre primeira falha e última tentativa" ([09:17] Diego) aponta para a primeira leitura. Na segunda, uma manutenção de duas horas, como a que ele citou ([09:16] Diego), quase esgotaria as tentativas.

### Jitter e timeout

- A AWS recomenda jitter não só em retries, mas em todo timer e tarefa periódica, para espalhar os picos. Lembra que retry é "egoísta": gasta mais tempo do servidor para aumentar a própria chance de sucesso, e pode atrasar a recuperação de um sistema sobrecarregado [R46].
- A AWS sugere escolher o timeout pela latência medida do destino, por exemplo o p99,9, para uma taxa aceitável de 0,1% de timeouts falsos [R46].
- Retry em várias camadas multiplica a carga. No exemplo da AWS, 3 retries em cinco camadas chegam a 243 vezes a carga no banco. A orientação é repetir em um único ponto [R46].
- Para a AWS, circuit breaker cria um comportamento modal difícil de testar e pode atrasar a recuperação. A preferência relatada é limitar retries com token bucket [R46].

### Suspender ou desativar o endpoint que só falha

- A Svix desativa o endpoint quando todas as tentativas falham por 5 dias e avisa a empresa que envia por um evento próprio [R31].
- O GitLab suspende o webhook após quatro falhas seguidas, por 1 minuto no começo e até 24 horas depois. Após 40 falhas seguidas, desativa de vez, e só um teste com resposta 2xx reativa [R36].
- O Slack suspende a assinatura quando mais de 95% das tentativas falham em 60 minutos, mas só para apps com pelo menos 1.000 eventos por hora [R30].
- O Standard Webhooks recomenda desativar endpoints que falham por muito tempo e avisar o cliente por outro canal, como email [R38].

### Limitar o ritmo por endpoint

- A Svix limita mensagens por segundo por endpoint e segura o excesso em vez de descartar. Se o volume fica sempre acima do limite, o atraso cresce sem parar [R35].
- O Slack limita a 30.000 entregas por workspace e app a cada 60 minutos, e avisa com um evento próprio quando o limite é atingido [R30].

São dois controles diferentes. O limite por segundo protege o cliente de uma rajada. O limite de chamadas simultâneas protege o worker de um endpoint lento (análise).

### O que assinar

| Quem | Conteúdo assinado | Horário protegido? | ID protegido? |
| --- | --- | --- | --- |
| Projeto | Corpo ([09:22] Sofia) | Só o do evento, que está no corpo (análise) | Só o do corpo, não o header (análise) |
| GitHub, Shopify | Corpo [R24, R29] | Não | Não |
| Stripe | Timestamp e corpo [R20] | Sim | Dentro do corpo (análise) |
| Standard Webhooks | ID, timestamp e corpo [R38] | Sim | Sim |

- A OWASP recomenda que quem envia assine juntos o ID do evento, o timestamp da entrega e o corpo bruto, e gere timestamp e assinatura novos a cada retry. Quem recebe deve rejeitar timestamps fora de uma tolerância pequena [R40].
- A mesma página observa que a assinatura do GitHub cobre só o corpo e não autentica nem o horário nem o header `X-GitHub-Delivery` [R40].
- A Stripe assina timestamp e corpo com HMAC-SHA256. Como o timestamp faz parte do conteúdo assinado, um invasor não consegue trocá-lo sem invalidar a assinatura. As bibliotecas toleram 5 minutos por padrão, e cada retry recebe timestamp e assinatura novos [R20].
- O Standard Webhooks assina `msg_id.timestamp.payload` com HMAC-SHA256 e envia os headers `webhook-id`, `webhook-timestamp` e `webhook-signature`. O secret deve ter entre 24 e 64 bytes aleatórios, com prefixo `whsec_` [R38].
- GitHub e Shopify assinam só o corpo com HMAC-SHA256 [R24, R29].

No desenho atual, o cliente recebe o `X-Timestamp` para detectar replay ([09:44] Diego) e deduplica pelo `X-Event-Id` ([09:25] Diego). Quem capturar uma requisição pode trocar os dois headers e reenviar: a assinatura confere, o horário parece novo e o ID parece inédito (análise).

O exemplo mostra uma assinatura que cobre os três valores e aceita dois secrets durante a rotação (análise). Ele foi executado em Node: confere com os dois secrets e falha quando o timestamp muda.

```ts
import { createHmac } from 'node:crypto';

export function assinar(secrets: Buffer[], eventId: string, timestamp: number, body: string): string {
  return secrets
    .map((s) => 'v1,' + createHmac('sha256', s).update(`${eventId}.${timestamp}.${body}`).digest('base64'))
    .join(' ');
}
```

### Assinar os bytes certos

A assinatura precisa ser calculada sobre os bytes exatos do corpo. Frameworks que reordenam chaves, removem espaços ou reconvertem o JSON quebram a verificação [R67].

Uma coluna `JSON` do MySQL normaliza o documento: descarta chaves duplicadas, remove espaços extras e reordena as chaves. A ordem pode mudar entre versões do MySQL [R14].

Se o snapshot for guardado em uma coluna `JSON`, o texto lido pode ser diferente do texto gravado. Isso só dá problema se a assinatura for calculada antes de gravar, ou se o corpo for remontado depois de assinado. A regra segura é gerar o texto uma vez, assinar esse texto e enviar esse mesmo texto. Uma coluna de texto evita a dúvida (análise).

### Rotação de secret

- Na Stripe, o secret antigo pode expirar na hora ou conviver com o novo por até 7 dias. Durante a convivência, ela envia uma assinatura para cada secret ativo, e o cliente aceita se uma delas conferir [R20].
- No Standard Webhooks, o header de assinatura é uma lista separada por espaço, e durante a rotação quem envia assina com a chave atual e com a antiga. A especificação não fixa a duração [R38].
- A Shopify não envia duas assinaturas: o cliente testa o secret atual e depois o antigo, e a troca pode levar até uma hora para valer [R29].
- A OWASP separa os dois casos. Na rotação planejada, quem envia assina com os dois secrets durante a convivência. Na suspeita de vazamento, o secret antigo deve ser revogado imediatamente, porque aceitar um secret comprometido durante a convivência ainda permite entregas forjadas [R40].

### Chave primária da outbox

Cada índice secundário do InnoDB carrega as colunas da chave primária, então uma chave longa faz todos os índices ocuparem mais espaço [R13]. UUIDs sem ordem temporal, como o v4, têm baixa localidade em índices de banco. O UUIDv7 começa com um timestamp Unix de 48 bits em milissegundos e melhora essa localidade [R16]. O Prisma aceita `uuid(7)` no schema desde a versão 5.18.0, e o padrão continua sendo o v4 [R17].

A reunião definiu UUID, para seguir o padrão do projeto ([09:51] Larissa). O v7 respeita essa decisão e reduz o custo de índice em uma tabela com muita inserção. O `schema.prisma` atual usa `uuid()`, que gera v4, e a versão 5.22.0 do projeto já aceita `uuid(7)` (análise).

## 6. Tecnologias, Frameworks e Ferramentas

### Versões do projeto

| Componente | Versão no projeto | Situação |
| --- | --- | --- |
| Node.js | >= 20 (`package.json`) | v20 sem suporte desde 30/04/2026 [R63] |
| MySQL | 8.0 (`docker-compose.yml`) | Fim de vida em abril de 2026 [R65] |
| Prisma | 5.22.0 (`package-lock.json`) | Aceita `uuid(7)` [R17]. Não tem lock de linha na API [R19] |

- O Node.js 20 chegou ao fim do suporte em 30/04/2026. O 22 vai até 30/04/2027 e o 24 até 30/04/2028 [R63]. A página de versões recomenda só versões LTS em produção [R64].
- O MySQL 8.0 chegou ao fim de vida em abril de 2026, na versão 8.0.46, com recomendação de migrar para o 8.4 LTS [R65].
- No MySQL 8.4, o plugin `mysql_native_password` vem desativado e a variável `default_authentication_plugin` foi removida [R66].

O `docker-compose.yml` inicia o MySQL com `--default-authentication-plugin=mysql_native_password`. Trocar a imagem para 8.4 sem mexer nesse parâmetro tende a impedir o banco de subir (análise).

### Cliente HTTP

No undici, a biblioteca por trás do `fetch` do Node, os timeouts padrão são de 300 segundos para headers, 300 segundos para o corpo e 10 segundos para conectar. O limite de tamanho da resposta vem desligado [R61].

O `fetch` aceita `redirect` como `error`, `follow` ou `manual`. A documentação avisa que métodos como `text()` e `json()` colocam o corpo inteiro na memória e não devem ser usados com respostas não confiáveis [R62].

Para o worker, isso significa definir o limite de 10 segundos de forma explícita, usar `redirect: 'manual'` ou `'error'` e ler só um pedaço da resposta. O padrão da biblioteca deixaria um endpoint lento segurar o worker por minutos (análise). As páginas lidas são da versão mais nova do undici, e a versão embutida no Node pode ter diferenças.

### Biblioteca de assinatura

- O Standard Webhooks tem biblioteca para JavaScript e TypeScript, publicada no npm como `standardwebhooks`. O comitê técnico reúne pessoas de Zapier, Twilio, Kong, Supabase, Svix e outras, e a página cita OpenAI, Anthropic, Google Gemini e PagerDuty entre os adotantes [R39].
- A página descreve a especificação como rascunho mais recente e não informa versão estável [R39].

### Soluções prontas

- O servidor da Svix tem licença MIT, é escrito em Rust, exige PostgreSQL e usa Redis de forma opcional. Bloqueia envio para IPs internos por padrão [R58].
- O Outpost, da Hookdeck, tem licença Apache 2.0, é escrito em Go e depende de Redis, PostgreSQL e uma fila de mensagens [R59].
- O BullMQ, fila para Node.js, guarda os dados no Redis. A documentação manda configurar a persistência à parte e usar `maxmemory-policy` igual a `noeviction` [R60].

Svix exige PostgreSQL e Outpost exige três serviços. Os dois contrariam o motivo do time para ficar no MySQL, que é não subir infraestrutura nova ([09:07] Diego). Eles voltam a fazer sentido se o volume crescer ou se aparecerem requisitos como portal do cliente (análise).

O EventBridge seria a opção gerenciada, mas o timeout dele é de 5 segundos [R57], menor que os 10 segundos decididos (análise).

## 7. Boas Práticas e Diretrizes Técnicas

### Para quem envia (análise, com apoio das fontes citadas)

1. Gravar o evento na mesma transação do pedido, em um ponto único do código. A desvantagem citada para o outbox é o erro humano: o desenvolvedor pode esquecer de publicar o evento depois de atualizar o banco [R1].
2. Reservar as linhas em uma transação curta e fazer a chamada HTTP fora dela. Na transação interativa do Prisma, o tempo padrão para obter a transação é de 2 segundos e o tempo máximo de execução é de 5 segundos, com rollback ao estourar. A documentação recomenda transações curtas e sem chamadas de rede dentro delas [R18].
3. Assinar ID, timestamp e corpo, com horário novo a cada tentativa [R40].
4. Somar jitter aos intervalos de retry [R38, R46].
5. Tratar 3xx como falha [R20, R38].
6. Desativar o endpoint que só falha e avisar o dono [R38].
7. Limitar quantas entregas simultâneas cada endpoint recebe [R52].
8. Limpar a outbox com frequência. Com polling, os eventos já lidos podem e devem ser removidos da tabela [R3].

### Para o portal do cliente

O time vai documentar a integração no portal ([09:26] Marcos). O texto precisa cobrir (análise):

- **Deduplicar.** A Stripe avisa que um endpoint pode receber o mesmo evento mais de uma vez e pede que o cliente registre os IDs já processados. Avisa também que, em alguns casos, dois eventos diferentes são gerados para a mesma mudança, e aí a comparação é pelo ID do objeto junto com o tipo [R20]. No GitHub, o header `X-GitHub-Delivery` identifica a entrega e continua igual quando o reenvio é pedido manualmente [R23].
- **Por quanto tempo guardar os IDs.** As janelas sugeridas para o cliente guardar IDs são curtas: 5 minutos no exemplo do Standard Webhooks [R38] e o dobro da tolerância, 10 minutos, na OWASP [R40]. Essas janelas não servem para este projeto: um retry pode chegar quase 15 horas depois, e o replay manual não tem prazo. O portal precisa informar um prazo próprio (análise).
- **Não confiar na ordem de chegada**, e usar `from_status`, `to_status` e o horário do evento (análise).
- **Verificar a assinatura sobre o corpo bruto**, antes de converter o JSON [R67].
- **Comparar em tempo constante.** A comparação da assinatura deve ser em tempo constante. O GitHub pede para nunca usar `==` e cita `crypto.timingSafeEqual` [R24].
- **Responder rápido** e processar depois. O prazo é de 10 segundos ([09:42] Diego).

### O que evitar

- Repetir o retry em várias camadas, por exemplo no cliente HTTP e também na outbox (análise).
- Usar uma tabela única com fila ativa e histórico longo misturados (análise).
- Mostrar ao cliente a resposta bruta do endpoint [R43].
- Manter o secret antigo ativo depois de um vazamento [R40].

### Tamanho do payload

O Standard Webhooks recomenda payloads pequenos, em geral abaixo de 20 KB, para não impor carga desnecessária ao cliente [R38]. O GitHub limita a 25 MB e não entrega o que passa disso [R26].

O limite decidido é de 64KB, com erro acima disso ([09:24] Larissa). Falta dizer onde o erro acontece. Se a checagem for feita dentro da transação, e a falha ao inserir na outbox desfaz tudo ([09:40] Bruno), um payload grande impediria a mudança de status do pedido. Como os itens do pedido não vão no payload ([09:43] Diego), a chance é pequena, mas o ADR deve registrar a escolha (análise).

## 8. Métricas e Critérios de Avaliação

- A equipe do AWS IoT criou a métrica `AgeOfFirstAttempt`, que mede a idade da mensagem só na primeira tentativa. Ela ignora retries e mostra cedo um problema do sistema inteiro [R47].
- A idade das mensagens na fila mostra quando o sistema está ficando para trás [R47].
- A taxa de mensagens descartadas ou enviadas à DLQ é uma boa medida de disponibilidade, mas pode chegar tarde demais para ser o único alerta [R47].
- Para webhooks, a OWASP recomenda registrar horário, status da resposta, ID e tipo do evento e latência [R40].

A tabela propõe um conjunto para este projeto. Os únicos limites que vêm do time são os 10 segundos e os 2 segundos. Os demais precisam de medição antes de virar meta (análise).

| Métrica | O que mostra | Referência |
| --- | --- | --- |
| Tempo entre o commit e a primeira tentativa | Se o worker acompanha o volume | Abaixo de 10 s ([09:02] Marcos) |
| Idade do evento pendente mais antigo com data vencida | Acúmulo | Perto dos 2 s do polling ([09:10] Larissa) |
| Quantidade de pendentes, no total e por endpoint | Quem está causando o acúmulo | A definir |
| Taxa de sucesso na primeira tentativa, por endpoint | Saúde do cliente | A definir |
| Tempo de resposta por endpoint | Quem segura o worker | Abaixo de 10 s ([09:42] Diego) |
| Entradas na DLQ | Evento que o cliente não recebeu | Alertar em qualquer entrada, no início |
| Linhas presas em processamento | Queda do worker | Zero após o prazo da reserva |

A latência de 2 segundos citada como pior caso ([09:10] Larissa) vale para a espera do polling. Com um worker sequencial, o tempo real também inclui as entregas que estão na frente (análise).

## 9. Casos de Uso e Aplicações Reais

### Onfido: um cliente atrasou todos

Em 20/04/2019, um único cliente com webhooks mal configurados encheu a fila de retry da Onfido e atrasou as entregas de todos os clientes por pouco mais de uma hora. O backoff exponencial não ajudou, porque aqueles webhooks nunca teriam sucesso. A equipe esvaziou a fila de retry, ajustou o limite do cliente e planejou um circuit breaker com aviso ao cliente [R51].

### GitHub: pausa e descarte por prazo vencido

No incidente de outubro de 2018, o GitHub pausou os webhooks de propósito, acumulou mais de cinco milhões de eventos na fila e descartou cerca de 200.000 payloads que passaram do prazo interno de validade. A degradação durou 24 horas e 11 minutos [R50].

A lição para a política de retry é que todo prazo de validade precisa considerar também uma parada do próprio sistema, e não só do cliente (análise).

### Atlassian: isolamento em escala

A Atlassian entrega mais de 10 bilhões de eventos por mês com filas separadas por pipeline, retry com backoff e jitter, DLQ e um limite de entregas simultâneas por destinatário. Cada reserva desse limite expira em pouco tempo, para uma queda não prender capacidade [R52].

### Shopify: MySQL no lugar do Redis

No mesmo caso, houve deadlock quando dois fluxos tocavam duas tabelas em ordem diferente, resolvido com ordem única de aquisição. A chave primária auto incremental causava dois locks por reserva, reduzidos a um com chave composta. Em vendas de pico, a CPU do banco de escrita ficou abaixo de 50% [R9]. O caso é de reserva de estoque, e não de webhooks, mas usa a mesma técnica de fila em tabela (análise).

### Zapier: outbox abandonado

O Zapier usou outbox em SQLite local, em disco de cada pod, com pico em torno de 15.000 eventos por segundo e 50 arquivos por pod. Em março de 2026 contou que decidiu abandonar o modelo: o disco local era um dos principais pontos de falha, acúmulos grandes atrasavam a recuperação e o primeiro desenho dava erro `SQLITE_BUSY` [R6]. O caso tem outra escala e outro banco, então não serve como argumento contra o outbox em MySQL. Serve de alerta sobre o custo de recuperar uma fila que acumulou (análise).

### Symfony: fila lenta em MySQL

Usuários do Symfony Messenger com MySQL 8.0.15 relataram teto de 3 a 4 mensagens por segundo e acúmulo de cerca de 80.000. A mesma consulta levava cerca de 0,002 s sem lock, 2 s com `FOR UPDATE` e 0,2 s com `SKIP LOCKED`. Subir de 8 para 80 processos piorou [R11].

### Percona: teste comparativo

Em teste da Percona com fila dinâmica (20 segundos, 5 escritores e 5 processadores), o processamento básico deixou 143.863 linhas para trás, o por blocos deixou 53 e o com `SKIP LOCKED` deixou 0. O teste rodou em um laptop, em 2020 [R10].

### Pico depois da recuperação

Depois de um atraso, o cliente recebe o acumulado de uma vez. A Hookdeck relata um caso da Shopify com cerca de 8 horas de atrasos e volume de até 3 vezes o normal [R49].

## 10. Riscos, Desafios e Limitações

| Risco | Como aparece aqui | Mitigação possível (análise) |
| --- | --- | --- |
| Endpoint fora do ar trava a fila | Um worker sequencial espera até 10 s por chamada. Com 50 eventos ([09:38] Diego), são 500 s, mais de 8 minutos (análise) | Concorrência limitada por endpoint |
| Ordem invertida por retry | O evento seguinte passa na frente (seção 4) | Documentar, ou bloquear por pedido |
| Retries sincronizados | Vários eventos falham juntos e voltam juntos | Jitter |
| Linha presa em processamento | O worker cai no meio do envio | Prazo na reserva |
| Dois workers ao mesmo tempo | O deploy sobrepõe versões | Lock nomeado ou parada antes da subida |
| Worker bloqueia pedidos | Leitura com lock em REPEATABLE READ | Leitura sem lock ou READ COMMITTED |
| Transação de pedido mais longa | Consulta de webhooks e inserções dentro do `changeStatus` | Consulta por índice e uma inserção em lote |
| Tabela grande demais | Entregues ficam cerca de 30 dias ([09:08] Diego), com arquivamento fora do escopo | Rotina de limpeza desde o início |

A AWS descreve proteção contra vizinho barulhento em sistemas multitenant e o desvio do excesso para filas separadas. Descreve também o comportamento bimodal das filas: sem acúmulo a latência é baixa, e com acúmulo o sistema entra em um modo muito mais lento [R47].

No InnoDB, uma linha apagada só sai fisicamente do disco no purge. Carga de escrita alta ou transação longa aumentam a lista de histórico, e muita escrita concentrada em uma tabela pode deixar o purge lento e aumentar o arquivo [R12].

### Eventos duplicados na origem (análise)

Em `src/modules/orders/order.service.ts`, o `changeStatus` lê o pedido sem lock e depois atualiza pelo `id`, sem conferir o status anterior. Duas chamadas simultâneas podem ler o mesmo status e passar pela validação. Hoje isso gera duas linhas no histórico. Com a outbox, geraria dois eventos com IDs diferentes, que o cliente não consegue deduplicar pelo `X-Event-Id`. Atualizar com a condição do status anterior resolveria. Não testei o cenário em execução.

### Limites desta pesquisa

- Não encontrei relato confiável de um time que tenha usado outbox com polling em MySQL para webhooks e se arrependido. As críticas achadas são gerais ou de outra escala.
- A busca indicou um relato da Gusto sobre tempestade de retries em webhooks, mas a página recusou o acesso e não pude confirmar o conteúdo. Por isso ele não é usado como evidência.
- As fontes foram lidas em 21/12/2026, com uma ferramenta que extrai trechos das páginas, e não na íntegra. As que mais pesam nas decisões (OWASP, Standard Webhooks e Stripe) foram conferidas de novo. Vale abrir a página antes de citar um trecho literal em um ADR.
- A documentação do Prisma 5 não abriu. Os limites de transação citados vêm da página da versão 6 [R18].
- Parte das fontes sobre retry, SSRF e isolamento é de empresas que vendem soluções de webhooks: Svix, Hookdeck e Convoy. As recomendações usadas delas também aparecem, na maior parte, em OWASP, AWS ou Stripe (análise).
- Não houve teste de carga. As contas de tempo são aritmética sobre os valores decididos (análise).
- A pesquisa não avaliou a LGPD.

## 11. Considerações de Segurança, Confiabilidade e Governança

### SSRF: chamar a URL do cliente

A reunião decidiu exigir `https` ([09:23] Sofia). Isso protege o conteúdo no caminho, mas não impede que a URL aponte para um endereço interno (análise).

- Validar a URL no cadastro não basta, porque o DNS pode mudar depois [R54]. A verificação precisa valer para o IP em que a conexão é feita, rejeitando todo endereço que não seja público [R40, R41].
- A OWASP recomenda desativar redirecionamentos ou repetir a verificação em cada salto [R40].
- A segunda camada é a rede: isolar o worker ou seu proxy de saída em um segmento sem rota para serviços internos [R40]. A Convoy recomenda usar o filtro de IP e o proxy juntos [R55].
- O Smokescreen, da Stripe, é um proxy HTTP CONNECT que só permite conexão com IPs públicos por padrão. A página não confirma proteção contra DNS rebinding [R56].
- Em julho de 2026, a Svix corrigiu uma falha em que URLs com IPv6 literal entre colchetes passavam pelo filtro de IP. Quem podia criar endpoints conseguia apontar para endereços internos [R53].

O caso da Svix mostra que até um filtro feito por especialistas falha, e por isso a segunda camada na rede importa (análise). O projeto tem dois cenários (análise):

| Cenário | Defesa possível |
| --- | --- |
| O time controla a rede de saída | Filtro de IP no momento da conexão e proxy ou segmento isolado |
| O time não controla a rede de saída | Só o filtro de IP no momento da conexão, com risco maior registrado no ADR |

### Histórico de entregas

O cliente poderá ver payload, resposta e tempo de cada entrega ([09:34] Marcos). Em um cenário da OWASP, a API testa o webhook e mostra a resposta, e assim o atacante lê credenciais do ambiente de nuvem. A recomendação é não devolver respostas brutas ao cliente [R43]. A PlanetScale faz o mesmo alerta sobre exibir a resposta na tela [R54].

Guardar o código HTTP, o tempo e um trecho curto da resposta atende ao pedido com menos exposição (análise).

### Quem pode alterar o webhook de quem

A OWASP define autorização por objeto como a checagem de que o usuário só acessa os objetos permitidos a ele, e pede essa checagem em toda função que usa um ID enviado pelo cliente [R42].

A Stripe trata a permissão de criar ou alterar webhooks como credencial administrativa, porque ela dá acesso ao conteúdo de qualquer evento da conta [R67].

Na reunião, qualquer usuário autenticado pode gerenciar webhooks ([09:37] Sofia), e o `customer_id` vem no body ou no path ([09:32] Larissa). No código, o modelo `User` de `prisma/schema.prisma` não tem ligação com `Customer`, e o token de `src/middlewares/auth.middleware.ts` só carrega `id`, `email` e `role`. O sistema não consegue verificar se o usuário representa aquele cliente. Um usuário de um cliente poderia cadastrar um endpoint e receber os eventos de outro, ou trocar o secret dele (análise).

### Guarda do secret

A OWASP recomenda guardar os secrets de assinatura em um gerenciador de secrets e deixar fora dos logs tanto os secrets quanto os valores de assinatura [R40].

Diferente de uma senha, o secret de HMAC não pode ser guardado só como hash, porque o worker precisa dele para assinar. A opção é cifrar no banco com a chave fora dele (análise). O logger em `src/shared/logger/index.ts` oculta senha e token, mas ainda não oculta campos de secret nem de assinatura.

### Logs e dados pessoais

A OWASP recomenda não registrar em log o corpo completo das requisições, que costuma ter dados pessoais [R40].

### Permissão e prazo do replay

O replay exige ADMIN e registro de quem fez ([09:36] Sofia). O `requireRole` já existe em `src/middlewares/auth.middleware.ts`.

- O GitHub permite reenviar entregas dos últimos 3 dias, e em repositórios só quem é admin pode fazer isso [R25].
- A Stripe permite reenvio manual por até 15 dias e mantém o payload completo por 30 dias [R21].
- O GitLab mostra as entregas dos últimos dois dias [R36].

O projeto não definiu prazo para replay nem para o histórico. Um prazo ajuda também o cliente, que precisa saber por quanto tempo guardar os IDs (análise).

### Nomes dos headers

No GitHub, o ID do cadastro vai em `X-GitHub-Hook-ID` e o da entrega em `X-GitHub-Delivery` [R26]. No Standard Webhooks, `webhook-id` é o ID do evento [R38].

No projeto, `X-Webhook-Id` é o ID do cadastro ([09:44] Sofia). O nome é igual, sem o prefixo, ao que o Standard Webhooks usa para o ID do evento. Quem já integra com esse padrão pode deduplicar pelo campo errado e descartar eventos novos como repetidos. Um nome como `X-Webhook-Endpoint-Id` evitaria a confusão (análise).

## 12. Tendências e Evolução Futura

### Padronização da assinatura

O GitLab já envia `webhook-id`, `webhook-timestamp` e `webhook-signature`, mantém `Idempotency-Key` por compatibilidade e desaconselha o token em texto puro em webhooks novos [R36].

A RFC 9421, de fevereiro de 2024, padroniza assinatura de mensagens HTTP, inclusive com HMAC-SHA256 e os parâmetros `created`, `expires` e `nonce`. O corpo não é coberto diretamente: entra pelo campo Content-Digest [R44]. Nenhum dos provedores consultados para esta pesquisa descreve seus webhooks com a RFC 9421, e a adoção recente foi na direção do Standard Webhooks (análise).

### Assinatura assimétrica

O Standard Webhooks também define assinatura assimétrica com ed25519, em que só quem envia tem a chave privada. Custa mais CPU, mas evita que um secret compartilhado vaze do lado do cliente [R38]. Ela resolveria o problema de cliente que vaza secret em log ([09:22] Diego), ao custo de exigir uma biblioteca menos comum do lado dele (análise).

### Payloads menores e consulta de eventos

A Stripe já indica o formato só com identificadores para integrações novas [R21], e tanto Stripe quanto Svix oferecem consulta de eventos como complemento ao webhook [R34, R67].

### Fim de suporte da base atual

Node.js 20 e MySQL 8.0 saíram de suporte em abril de 2026 [R63, R65]. Uma feature que passa a fazer chamadas para fora da rede aumenta a importância de estar em versão com correção de segurança (análise).

## 13. Impactos e Relações com o Ecossistema

### Código (análise)

| Arquivo | O que muda |
| --- | --- |
| `src/modules/orders/order.service.ts` | O `changeStatus` chama `publishWebhookEvent(tx, order, fromStatus, toStatus)` dentro da transação ([09:41] Bruno). A chamada deve ficar depois da atualização e do histórico |
| `src/modules/orders/order.status.ts` | Serve de base para o cliente reconhecer evento antigo. Não muda |
| `prisma/schema.prisma` | Ganha as tabelas de configuração, outbox, DLQ e entregas. Pode precisar da ligação entre usuário e cliente |
| `src/server.ts` | Modelo para a entrada do worker. O encerramento atual desconecta o Prisma sem esperar o trabalho em andamento, e no worker isso deixaria linha presa |
| `src/config/database.ts` | `createPrismaClient` já permite uma instância nova por processo ([09:30] Bruno) |
| `src/config/env.ts` | Recebe os parâmetros do worker, como a chave para cifrar secrets |
| `src/shared/errors/http-errors.ts` | Recebe as classes de erro com prefixo `WEBHOOK_` ([09:29] Larissa). `NotFoundError` hoje fixa o código `NOT_FOUND`, então `WEBHOOK_NOT_FOUND` pede outra classe ou um ajuste |
| `src/middlewares/error.middleware.ts` | Trata `AppError`, Zod e Prisma na API. Não atua no worker, que precisa do próprio tratamento |
| `src/middlewares/auth.middleware.ts` | `requireRole` atende ao replay. A checagem por cliente não existe |
| `src/shared/logger/index.ts` | Ocultar secret e assinatura. O nome do serviço está fixo como `order-management-api`, e o worker precisa se identificar |
| `src/routes/index.ts` e `src/app.ts` | Registro das rotas novas |

### Evento na criação do pedido (análise)

O pedido nasce como `PENDING` no método `create`, que grava o histórico sem passar pelo `changeStatus`. Como a reunião só citou o `changeStatus` ([09:40] Bruno), um webhook que assine `PENDING` nunca dispararia. O contrato precisa recusar esse status no filtro ou o time precisa incluir a criação.

### Pessoas e processos (análise)

- **Clientes:** precisam deduplicar, tolerar inversão de ordem e verificar a assinatura.
- **Produto:** o portal passa a fazer parte do contrato, não só da divulgação.
- **Segurança:** há pontos novos para a revisão que já está reservada ([09:46] Sofia): SSRF, dono do webhook e guarda do secret.
- **Operação:** passa a existir um processo que precisa de monitoramento e de regra para deploy.

## 14. Decisões e Oportunidades Técnicas (ADRs Candidatos)

As decisões tomadas na reunião aparecem com o que a pesquisa acrescenta. As recomendações são marcadas como "(análise)" e não valem como decisão até o time aprovar.

### DR-DEC-01: Como registrar o evento sem perder nem inventar notificação?
- **Situação:** decidido na reunião ([09:08] Larissa)
- **Alternativas:** Outbox em MySQL: evento atômico com o pedido e sem infraestrutura nova, ao custo de cuidar da tabela. Chamada síncrona: simples, mas cliente lento trava o pedido, rejeitada ([09:04] Bruno). Redis Streams: feito para fila, rejeitado por exigir infraestrutura ([09:07] Larissa). CDC sobre a outbox: ordem de commit e sem polling, com mais um componente, não discutido.
- **Critérios de escolha:** atomicidade com a mudança de status, custo de operação para um time pequeno, volume esperado.
- **O que a pesquisa indica:** Confirma a escolha. O padrão garante envio se, e somente se, a transação confirmar [R1]. A ressalva é usar banco como fila com muitos workers e carga alta [R4]. Com colunas equivalentes às do Debezium [R5], a troca futura por CDC fica mais simples (análise).

### DR-DEC-02: Como o worker encontra e reserva os eventos?
- **Situação:** decidido na reunião ([09:10] Larissa)
- **Alternativas:** Polling de 2 s em processo separado: simples e dentro dos 10 s, com consulta constante. Trigger no banco: não avisa processo externo, rejeitada ([09:09] Diego). Worker dentro da API: menos um processo, mas cai junto com ela, rejeitado ([09:11] Diego).
- **Critérios de escolha:** latência máxima, isolamento da API, comportamento em queda e em deploy.
- **O que a pesquisa indica:** O intervalo atende ao requisito enquanto o worker não acumula fila. Faltam três definições: prazo para a reserva, filtro pela data da próxima tentativa e como impedir dois workers ao mesmo tempo (análise). Se houver leitura com lock, READ COMMITTED evita bloquear inserções [R8, R9].

### DR-DEC-03: Qual é a política de retry e quando desistir?
- **Situação:** decidido na reunião ([09:17] Larissa)
- **Alternativas:** 5 tentativas em 1m/5m/30m/2h/12h com DLQ em tabela separada: cobre meio dia de queda e termina. 3 tentativas: libera antes, rejeitada por não cobrir manutenção ([09:16] Diego). Retry sem fim: nunca desiste, rejeitada por deixar evento pendurado ([09:15] Diego). Janela de dias, como Stripe e Standard Webhooks: cobre um fim de semana, com mais eventos acumulados. Marcar falha na própria outbox: uma tabela a menos, rejeitada em favor da tabela separada ([09:18] Diego).
- **Critérios de escolha:** maior queda que o cliente pode ter sem perder evento, volume parado, custo do replay manual.
- **O que a pesquisa indica:** A janela é razoável, mas curta para uma queda de fim de semana: o Standard Webhooks recomenda vários dias [R38] e a Stripe usa três [R20]. A DLQ com replay compensa. O ADR deve fixar se são 5 ou 6 envios, incluir jitter [R38, R46] e dizer o que fazer com 4xx, `410` e `Retry-After` (análise). O timeout de 10 s é igual ao do GitHub [R23] e menor que os 15 a 30 s do Standard Webhooks [R38].

### DR-DEC-04: Que garantia de entrega o cliente recebe e como ele deduplica?
- **Situação:** decidido na reunião ([09:26] Larissa)
- **Alternativas:** At-least-once com `X-Event-Id`: simples e conhecido, com a deduplicação no cliente. Exactly-once: tira esse trabalho do cliente, rejeitado por exigir coordenação dos dois lados ([09:25] Diego). At-most-once, sem retry: nunca duplica, mas perde eventos.
- **Critérios de escolha:** se perder evento é pior que repetir, esforço do cliente.
- **O que a pesquisa indica:** Confirma a escolha: a Stripe pede deduplicação por ID [R20]. A reunião citou Stripe e GitHub como referência ([09:25] Diego). No GitHub isso vale para o identificador, mas não para o retry, porque ele não reenvia sozinho [R22, R23]. O ADR deve dizer que o ID se mantém nos retries e no replay, e por quanto tempo o cliente precisa guardá-lo (análise).

### DR-DEC-05: Que ordem o sistema promete?
- **Situação:** decidido na reunião ([09:13] Larissa)
- **Alternativas:** Melhor esforço, com dados para o cliente ordenar: não bloqueia nada e pede cuidado do cliente. Ordem estrita por pedido: o evento seguinte espera o anterior terminar, e uma falha segura o pedido por horas. Ordem global: não foi pedida pelos clientes ([09:14] Marcos).
- **Critérios de escolha:** se o cliente precisa de cada etapa ou só do estado atual, atraso aceitável em caso de falha.
- **O que a pesquisa indica:** **Contraria a premissa da reunião.** A ordem por pedido com um único worker ([09:12] Diego) só vale sem falhas. Com o primeiro retry, um evento mais novo passa na frente. Stripe, Shopify e Wise não prometem ordem [R20, R27, R37]. Recomendação: declarar melhor esforço e ensinar o cliente a usar `from_status`, `to_status` e o horário do evento (análise).

### DR-DEC-06: O que a assinatura cobre?
- **Situação:** decidido na reunião ([09:22] Sofia)
- **Alternativas:** Só o corpo, como decidido: mais simples e igual a GitHub e Shopify. ID, timestamp e corpo: protege contra replay, com uma regra a mais para o cliente. Adotar o Standard Webhooks inteiro: bibliotecas prontas, mas troca os nomes dos headers definidos. Assinatura assimétrica: o cliente não guarda secret, com mais complexidade.
- **Critérios de escolha:** proteção contra replay, facilidade para o cliente, compatibilidade com bibliotecas.
- **O que a pesquisa indica:** **Contraria parte da decisão.** HMAC-SHA256 e secret por endpoint são o usual. Mas o `X-Timestamp` foi incluído para detectar replay ([09:44] Diego) e, fora da assinatura, não cumpre esse papel. OWASP, Stripe e Standard Webhooks assinam o timestamp [R20, R38, R40]. GitHub e Shopify assinam só o corpo [R24, R29], então há precedente para a escolha atual. Recomendação: assinar `event_id.timestamp.body` antes do primeiro cliente integrar, porque mudar depois quebra todos (análise).

### DR-DEC-07: Como trocar o secret sem parar as entregas e sem manter um secret vazado?
- **Situação:** decidido na reunião ([09:22] Sofia)
- **Alternativas:** 24 h de convivência sempre, como decidido: troca tranquila, mas o secret vazado continua valendo. Revogação imediata sempre: segura, mas derruba a integração até o cliente trocar. Os dois modos, com escolha na chamada: cobre os dois casos com um parâmetro a mais.
- **Critérios de escolha:** motivo da troca, tempo que o cliente leva para atualizar.
- **O que a pesquisa indica:** **Contraria a decisão no caso de vazamento.** A OWASP manda revogar na hora quando há suspeita [R40], e a Stripe oferece as duas opções [R20]. O vazamento foi justamente o caso citado na reunião ([09:22] Diego). Na troca planejada, falta definir que o worker envia uma assinatura para cada secret ativo, como Stripe e Standard Webhooks [R20, R38]. Recomendação: oferecer os dois modos (análise).

### DR-DEC-08: O payload é um retrato do momento ou só um aviso?
- **Situação:** decidido na reunião ([09:52] Bruno)
- **Alternativas:** Snapshot enxuto na inserção: o evento reflete o momento da mudança e pode chegar velho. Montar na hora do envio: sempre atual, mas mistura estados, rejeitada ([09:52] Larissa). Só identificadores: menor e sem versão, mas exige uma chamada a mais do cliente.
- **Critérios de escolha:** se o cliente precisa do histórico ou do estado atual, exposição de dados, esforço de versionar.
- **O que a pesquisa indica:** Confirma a escolha para quem precisa de um ponto no tempo [R21]. A Stripe recomenda o formato só com identificadores em integrações novas [R21], mas aqui ele traria de volta as consultas ao `GET /orders` que os clientes querem evitar (análise). O ADR deve registrar um campo de versão do payload, o limite de 64KB e onde o erro acontece (análise).

### DR-DEC-09: Como impedir que um cliente atrase os outros?
- **Situação:** em aberto na reunião ([09:39] Diego)
- **Alternativas:** Só observar, como ficou: nada a construir, com risco de fila parada. Entregas em paralelo com limite por endpoint: isola o lento e complica um pouco o worker. Limite de envios por segundo por endpoint: protege o cliente, mas não resolve o endpoint fora do ar. Uma fila ou um worker por cliente: isolamento máximo, com mais operação.
- **Critérios de escolha:** quantidade de endpoints, frequência de falhas, meta de 10 s para todos.
- **O que a pesquisa indica:** A reunião tratou o tema como proteção ao cliente que recebe. As fontes mostram que ele também protege os outros clientes: na Onfido, um só atrasou todos por mais de uma hora [R51], e a Atlassian limita entregas simultâneas por destinatário [R52]. Com volume baixo e endpoints saudáveis, observar basta. Com um endpoint fora do ar, bastam 50 eventos para segurar a fila por mais de 8 minutos. Recomendação: limitar a concorrência por endpoint já na primeira versão e deixar o limite por segundo para depois (análise).

### DR-DEC-10: Como evitar que o worker acesse a rede interna?
- **Situação:** só da pesquisa
- **Alternativas:** Só exigir `https`: já decidido, mas não cobre endereços internos. Validar o IP no cadastro: barra o caso simples e falha se o DNS mudar. Validar o IP na conexão: cobre a mudança de DNS e exige cliente HTTP configurado. Proxy de saída ou rede isolada: segunda camada forte, com mais infraestrutura.
- **Critérios de escolha:** controle sobre a rede de saída, sensibilidade do que o worker alcança, custo de operação.
- **O que a pesquisa indica:** OWASP e Standard Webhooks pedem defesa contra SSRF de quem envia webhooks [R38, R40], e a PlanetScale chama essa a principal vulnerabilidade [R54]. Recomendação: validar o IP na conexão, não seguir redirecionamento e não devolver a resposta bruta. Usar também isolamento de rede se a hospedagem permitir. Levar o tema à revisão de segurança (análise).

### DR-DEC-11: Um evento com vários endpoints gera uma linha ou várias?
- **Situação:** só da pesquisa
- **Alternativas:** Uma linha por evento: transação mais leve, sem status por destino. Uma linha por endpoint: retry e DLQ independentes, com mais linhas. Evento e entregas em tabelas separadas: modelo mais claro e já útil para o histórico, com mais uma tabela.
- **Critérios de escolha:** quantos endpoints por cliente, necessidade de histórico por endpoint, tamanho da transação do pedido.
- **O que a pesquisa indica:** A Shopify separa o ID da entrega do ID do evento [R29]. O endpoint de histórico ([09:34] Marcos) e o `X-Webhook-Id` ([09:44] Sofia) já pedem controle por endpoint. Recomendação: evento e entregas em tabelas separadas, com `X-Event-Id` igual para todos os endpoints (análise).

### DR-DEC-12: Como garantir que um usuário só mexe nos webhooks do próprio cliente?
- **Situação:** só da pesquisa
- **Alternativas:** Qualquer usuário autenticado: nada a construir, com exposição entre clientes. Só ADMIN gerencia: seguro e simples, mas tira a autonomia do cliente. Ligar usuário a cliente e checar em cada chamada: resolve a causa e muda o modelo de dados.
- **Critérios de escolha:** se clientes reais terão usuário no sistema, prazo da entrega, dados expostos.
- **O que a pesquisa indica:** A OWASP pede checagem por objeto em toda função que recebe um ID [R42], e a Stripe trata a escrita de webhooks como credencial administrativa [R67]. O papel do usuário foi discutido ([09:37] Sofia), mas a posse do webhook não. Recomendação: resolver antes de abrir a API aos clientes. Se o prazo apertar, restringir a ADMIN no início (análise).

### DR-DEC-13: O que fazer com um endpoint que nunca responde?
- **Situação:** só da pesquisa
- **Alternativas:** Continuar tentando cada evento: nenhum evento perde sua chance, com desperdício e DLQ cheia. Suspender por um tempo, como o GitLab: alivia a fila e volta sozinho. Desativar após dias de falha, como a Svix: definitivo e simples, mas exige avisar o cliente.
- **Critérios de escolha:** canal disponível para avisar, volume parado, facilidade de reativar.
- **O que a pesquisa indica:** Shopify, Slack, Svix e GitLab desativam ou suspendem [R28, R30, R31, R36]. O aviso por email está fora desta fase ([09:37] Larissa), então o estado precisa aparecer no `GET` do webhook. Desativar em silêncio seria pior que insistir (análise).

### DR-DEC-14: Quanto do projeto atual a feature reaproveita?
- **Situação:** decidido na reunião ([09:30] Larissa)
- **Alternativas:** Reaproveitar módulo, erros, logger, Zod e Prisma: consistente e sem biblioteca nova. Serviço separado, com stack própria: isolamento total, com mais operação.
- **Critérios de escolha:** consistência, tamanho do time, isolamento de falhas.
- **O que a pesquisa indica:** Nada nas fontes contraria o reaproveitamento. O código mostra três ajustes: o middleware de erro não atua no worker, o logger não oculta secrets e a reserva com `SKIP LOCKED` exige SQL bruto, porque o Prisma não tem lock de linha na API [R19] (análise).

### DR-DEC-15: Construir ou usar um servidor de webhooks pronto?
- **Situação:** só da pesquisa
- **Alternativas:** Construir sobre o MySQL: controle total e stack conhecida, com todo o cuidado de segurança por conta do time. Svix auto-hospedado: retry, assinatura e bloqueio de IP interno prontos, com PostgreSQL. Outpost: mais destinos e portal, com Redis, PostgreSQL e fila. Serviço gerenciado: menos operação, com custo e dados de pedidos em terceiros.
- **Critérios de escolha:** volume, tempo do time, política sobre dados em terceiros, infraestrutura aceita.
- **O que a pesquisa indica:** As opções prontas exigem banco ou fila que o projeto não tem [R58, R59], o que conflita com o motivo da escolha pelo MySQL. Recomendação: manter a construção própria e registrar a alternativa no ADR do outbox, com o gatilho para rever (análise).

## 15. Próximos Passos e Aplicação Prática

### Ordem sugerida das conversas (análise)

1. **Antes dos ADRs, com a Sofia:** assinatura (DR-DEC-06), rotação (DR-DEC-07), SSRF (DR-DEC-10) e dono do webhook (DR-DEC-12). São as que ficam caras depois que o primeiro cliente integrar.
2. **Com o Diego:** número de envios e jitter (DR-DEC-03), ordem (DR-DEC-05), concorrência por endpoint (DR-DEC-09) e reserva do worker (DR-DEC-02).
3. **Com o Marcos:** o que o portal promete sobre ordem e duplicação (DR-DEC-04 e DR-DEC-05) e o que acontece com endpoint que só falha (DR-DEC-13).
4. **Com o Bruno:** linhas por endpoint (DR-DEC-11), evento na criação do pedido e corrida no `changeStatus`.

### Do candidato ao ADR (análise)

O desafio pede de 5 a 8 ADRs, com origem na reunião ou no código. Um agrupamento possível:

| ADR | Candidatos |
| --- | --- |
| Outbox no MySQL | DR-DEC-01, com DR-DEC-15 como alternativa |
| Worker separado em polling | DR-DEC-02 e DR-DEC-05 |
| Retry com backoff e DLQ | DR-DEC-03 |
| HMAC-SHA256 com secret por endpoint | DR-DEC-06 e DR-DEC-07 |
| At-least-once com `X-Event-Id` | DR-DEC-04 |
| Reuso dos padrões do projeto | DR-DEC-14 |
| Payload em snapshot | DR-DEC-08 |

DR-DEC-09 cabe no RFC como questão em aberto. Os candidatos "só da pesquisa" (DR-DEC-10 a DR-DEC-13) não têm origem na reunião: precisam de uma decisão do time antes de virar ADR ou requisito.

### Experimentos curtos (análise)

- Medir a mudança de status com o worker lendo a outbox vazia, nos dois níveis de isolamento, para confirmar ou descartar o bloqueio por gap lock.
- Enviar 50 eventos com um endpoint que nunca responde e medir o atraso de um segundo cliente.
- Derrubar o worker no meio de um envio e conferir se a linha volta a ser processada.
- Chamar `changeStatus` duas vezes ao mesmo tempo para o mesmo pedido e contar os eventos.

## 16. Referências e Leituras Recomendadas

- **R1:** [Pattern: Transactional outbox](https://microservices.io/patterns/data/transactional-outbox). Chris Richardson, sem data. Definição do padrão, garantia ligada ao commit e possibilidade de duplicação.
- **R2:** [Pattern: Polling publisher](https://microservices.io/patterns/data/polling-publisher.html). Chris Richardson, sem data. Vantagens e desvantagens da leitura por polling.
- **R3:** [Revisiting the Outbox Pattern](https://www.morling.dev/blog/revisiting-the-outbox-pattern/). Gunnar Morling, 31/10/2024. Polling contra CDC, ordem e alternativas ao outbox.
- **R4:** [Transactionally Staged Job Drains in Postgres](https://brandur.org/job-drain). brandur.org, 20/09/2017. Tabela intermediária na mesma transação e escala de workers no banco.
- **R5:** [Outbox Event Router](https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html). Debezium, versão stable. Colunas da outbox para CDC e ordem por agregado.
- **R6:** [Lessons from using the outbox pattern at scale](https://zapier.com/blog/lessons-from-using-outbox-pattern-at-scale). Zapier, Sugat Mahanti, 30/03/2026. Caso de abandono de um outbox local.
- **R7:** [Locking Reads](https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html). MySQL 8.0 Reference Manual. Semântica e limites de `SKIP LOCKED`.
- **R8:** [Transaction Isolation Levels](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html). MySQL 8.0 Reference Manual. Gap locks em cada nível de isolamento.
- **R9:** [We replaced Redis with MySQL for inventory reservations, and it scaled](https://shopify.engineering/scaling-inventory-reservations). Shopify, Emilie Noel, 12/05/2026. `SKIP LOCKED` em produção, gap locks e deadlocks.
- **R10:** [Using SKIP LOCK for Queue Processing in MySQL](https://www.percona.com/blog/using-skip-lock-for-queue-processing-in-mysql/). Percona, Marco Tusa, 03/08/2020. Teste comparativo de fila em MySQL.
- **R11:** [Bad performances with the Doctrine/MySQL transport](https://github.com/symfony/symfony/issues/47828). Symfony, issue 47828, 11/10/2022. Relato de fila lenta por espera de lock.
- **R12:** [Purge Configuration](https://dev.mysql.com/doc/refman/8.0/en/innodb-purge-configuration.html). MySQL 8.0 Reference Manual. Custo de tabelas com muita escrita.
- **R13:** [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.0/en/innodb-index-types.html). MySQL 8.0 Reference Manual. Efeito do tamanho da chave primária.
- **R14:** [The JSON Data Type](https://dev.mysql.com/doc/refman/8.0/en/json.html). MySQL 8.0 Reference Manual. Normalização de documentos JSON.
- **R15:** [Locking Functions](https://dev.mysql.com/doc/refman/8.0/en/locking-functions.html). MySQL 8.0 Reference Manual. Semântica de `GET_LOCK()`.
- **R16:** [RFC 9562: Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/rfc/rfc9562.html). IETF, 2024. UUIDv7 e localidade de índice.
- **R17:** [Changelog de 08/08/2024](https://prisma.io/changelog/2024-08-08). Prisma ORM 5.18.0. Suporte a `uuid(7)` no schema.
- **R18:** [Transactions and batch queries](https://www.prisma.io/docs/v6/orm/prisma-client/queries/transactions). Prisma ORM v6 (a página da v5 não abriu). Limites de tempo, isolamento e erro P2034.
- **R19:** [Row locking support in find queries](https://github.com/prisma/prisma/issues/17136). Prisma, issue 17136, aberta em 04/01/2023. Falta de `FOR UPDATE` na API do Prisma.
- **R20:** [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks). Stripe, sem data. Retry, ordem, duplicação, assinatura e rotação.
- **R21:** [How events work](https://docs.stripe.com/events/how-events-work). Stripe, sem data. Eventos thin e snapshot, retenção e recuperação.
- **R22:** [Handling failed webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries). GitHub, sem data. Ausência de reenvio automático.
- **R23:** [Best practices for using webhooks](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks). GitHub, sem data. Prazo de resposta e identificador da entrega.
- **R24:** [Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries). GitHub, sem data. Assinatura só do corpo e comparação em tempo constante.
- **R25:** [Redelivering webhooks](https://docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/redelivering-webhooks). GitHub, sem data. Janela e permissão para reenvio manual.
- **R26:** [Webhook events and payloads](https://docs.github.com/en/webhooks/webhook-events-and-payloads). GitHub, sem data. Headers e limite de payload.
- **R27:** [About webhooks](https://shopify.dev/docs/apps/build/webhooks). Shopify, sem data. Ausência de garantia de ordem e reconciliação.
- **R28:** [Troubleshooting webhooks](https://shopify.dev/docs/apps/build/webhooks/troubleshooting-webhooks). Shopify, sem data. Retry, timeout e remoção de assinatura.
- **R29:** [Verify webhook deliveries](https://shopify.dev/docs/apps/build/webhooks/verify-deliveries). Shopify, sem data. Corpo bruto, rotação e identificadores.
- **R30:** [Events API](https://docs.slack.dev/apis/events-api/). Slack, sem data. Retry, desativação e limite de entrega.
- **R31:** [Retry schedule](https://docs.svix.com/retries.md). Svix, sem data. Tabela de retry e desativação de endpoint.
- **R32:** [Guaranteeing webhook ordering](https://www.svix.com/blog/guaranteeing-webhook-ordering/). Svix, 27/07/2022. Por que ordem estrita custa caro.
- **R33:** [FIFO endpoints](https://docs.svix.com/advanced-endpoints/fifo-endpoints). Svix, sem data. Entrega em ordem com bloqueio.
- **R34:** [Polling endpoints](https://docs.svix.com/polling-endpoints). Svix, sem data. Consumo por consulta como complemento.
- **R35:** [Rate limiting](https://docs.svix.com/rate-limiting). Svix, sem data. Limite de envio por endpoint.
- **R36:** [Webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/). GitLab, sem data. Desativação automática e assinatura no formato Standard Webhooks.
- **R37:** [Event ordering](https://docs.wise.com/guides/developer/webhooks/event-ordering.md). Wise, sem data. Campos para o cliente ordenar eventos.
- **R38:** [Standard Webhooks specification](https://raw.githubusercontent.com/standard-webhooks/standard-webhooks/main/spec/standard-webhooks.md). Standard Webhooks, branch main lida em 21/12/2026. Assinatura, retry, timeout, rotação e SSRF.
- **R39:** [Standard Webhooks](https://github.com/standard-webhooks/standard-webhooks). Repositório do projeto, lido em 21/12/2026. Mantenedores, adoção e bibliotecas.
- **R40:** [Webhook Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Webhook_Security_Cheat_Sheet.html). OWASP, sem data. Assinatura, rotação, SSRF e logs para quem envia.
- **R41:** [Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). OWASP, sem data. Defesas contra SSRF e DNS rebinding.
- **R42:** [API1:2023 Broken Object Level Authorization](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization). OWASP, 2023. Autorização por objeto.
- **R43:** [API7:2023 Server Side Request Forgery](https://api-security.owasp.org/editions/2023/en/0xa7-server-side-request-forgery). OWASP, 2023. SSRF por webhook e exposição da resposta.
- **R44:** [RFC 9421: HTTP Message Signatures](https://www.rfc-editor.org/rfc/rfc9421.html). IETF, fevereiro de 2024. Padrão geral de assinatura HTTP.
- **R45:** [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html). IETF, 2022. Header `Retry-After`.
- **R46:** [Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter). Amazon Builders' Library, sem data na página lida. Riscos do retry, jitter e timeout.
- **R47:** [Avoiding insurmountable queue backlogs](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs). Amazon Builders' Library, sem data na página lida. Métricas e isolamento de filas.
- **R48:** [Outbound webhook retry best practices](https://hookdeck.com/docs/outpost/guides/outbound-webhook-retry-best-practices.md). Hookdeck, sem data. Classificação de erros e jitter. O autor vende solução na área.
- **R49:** [The Recovery Surge](https://hookdeck.com/blog/recovery-surge-webhook-failure-mode.md). Hookdeck, sem ano na página. Pico após recuperação de um provedor. O autor vende solução na área.
- **R50:** [October 21 post-incident analysis](https://blog.github.com/news-insights/company-news/oct21-post-incident-analysis/). GitHub, 2018. Fila de webhooks acumulada e payloads descartados.
- **R51:** [Slow delivery of webhook messages](https://status.onfido.com/incidents/51s22tksljv4). Onfido, incidente de 20/04/2019, análise de 01/07/2019. Um cliente atrasou todos os outros.
- **R52:** [Inside Atlassian's webhook delivery platform](https://www.atlassian.com/blog/how-we-build/inside-atlassians-webhook-delivery-platform). Atlassian, Ashwin Nair, 28/07/2026. Isolamento e limite de concorrência por destinatário.
- **R53:** [SVIXSEC-2026-0001](https://www.svix.com/blog/svixsec-2026-001/.md). Svix, 17/07/2026. Falha real em filtro de SSRF.
- **R54:** [Securing webhooks](https://planetscale.com/blog/securing-webhooks). PlanetScale, Mike Coutermarsh, 21/11/2023. Defesas usadas em produção.
- **R55:** [Tackling SSRF](https://www.getconvoy.io/docs/webhook-guides/tackling-ssrf). Convoy, sem data. Filtro de IP e proxy de saída. O autor mantém produto na área.
- **R56:** [Smokescreen](https://github.com/stripe/smokescreen). Stripe, repositório lido em 21/12/2026. Proxy de saída contra SSRF.
- **R57:** [API destinations as targets in Amazon EventBridge](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-api-destinations.html). AWS, sem data. Timeout, retry e códigos de erro.
- **R58:** [Svix webhooks server](https://github.com/svix/svix-webhooks). Svix, repositório lido em 21/12/2026. Licença e dependências.
- **R59:** [Outpost](https://github.com/hookdeck/outpost). Hookdeck, repositório lido em 21/12/2026. Licença e dependências.
- **R60:** [Going to production](https://docs.bullmq.io/guide/going-to-production). BullMQ, sem data. Exigências de persistência do Redis.
- **R61:** [Client API](https://raw.githubusercontent.com/nodejs/undici/main/docs/docs/api/Client.md). undici, branch main lida em 21/12/2026. Timeouts padrão e limite de resposta.
- **R62:** [Fetch API](https://raw.githubusercontent.com/nodejs/undici/main/docs/docs/api/Fetch.md). undici, branch main lida em 21/12/2026. Opção `redirect` e leitura do corpo.
- **R63:** [Release schedule](https://raw.githubusercontent.com/nodejs/Release/main/schedule.json). Node.js, lido em 21/12/2026. Datas de fim de suporte.
- **R64:** [Node.js releases](https://nodejs.org/en/about/previous-releases). Node.js, lido em 21/12/2026. Situação de cada versão.
- **R65:** [MySQL 8.0 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/index.html). Oracle, versão 8.0.46. Fim de vida do MySQL 8.0.
- **R66:** [What Is New in MySQL 8.4](https://dev.mysql.com/doc/refman/8.4/en/mysql-nutshell.html). MySQL 8.4 Reference Manual. Mudanças na autenticação.
- **R67:** [Manage webhook endpoints](https://docs.stripe.com/webhooks/signature). Stripe, sem data. Recuperação de eventos, corpo bruto e permissões.

### Fontes do projeto

- `TRANSCRICAO.md`
- `src/modules/orders/order.service.ts`, `src/modules/orders/order.status.ts`, `src/modules/orders/order.routes.ts`
- `src/app.ts`, `src/server.ts`, `src/routes/index.ts`
- `src/config/env.ts`, `src/config/database.ts`
- `src/middlewares/auth.middleware.ts`, `src/middlewares/error.middleware.ts`, `src/middlewares/validate.middleware.ts`
- `src/shared/errors/http-errors.ts`, `src/shared/logger/index.ts`
- `src/modules/users/user.routes.ts`, `src/modules/customers/customer.schemas.ts`
- `prisma/schema.prisma`, `package.json`, `package-lock.json`, `docker-compose.yml`
