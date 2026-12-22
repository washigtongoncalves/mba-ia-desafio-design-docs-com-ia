# Notas da pesquisa: entrega confiável de webhooks

Achados brutos por pergunta. As fontes foram lidas em 21/12/2026.

## 1. Outbox lida por polling: quando funciona e quando times abandonam

- O outbox grava a mensagem no banco, na mesma transação que altera a entidade de negócio, e um processo separado envia a mensagem depois. A mensagem sai se, e somente se, a transação confirmar [R1].
- O processo que envia pode publicar a mesma mensagem mais de uma vez, por exemplo se cair depois de publicar e antes de registrar que publicou. Por isso o consumidor precisa ser idempotente [R1].
- A desvantagem citada para o outbox é o erro humano: o desenvolvedor pode esquecer de publicar o evento depois de atualizar o banco [R1].
- A leitura por polling funciona com qualquer banco SQL, mas publicar em ordem é "tricky" (difícil de acertar) [R2].
- Com transações paralelas, a ordem das linhas na outbox pode não ser a ordem dos commits, e campos de timestamp ou de sequência não resolvem isso. A leitura do log do banco (CDC) evita o problema porque os eventos saem na ordem de commit [R3].
- Gunnar Morling prefere a leitura do log sempre que possível, porque o polling pode criar picos de carga a cada consulta. Ele também diz que o custo extra de escrita da outbox costuma ser insignificante e mais teórico do que demonstrado [R3].
- Com polling, os eventos já lidos podem e devem ser removidos da tabela [R3].
- Motores de execução durável, como Temporal, Restate e DBOS, podem dispensar o time de cuidar de outbox e retries. Confirmar em duas fases (2PC) reduz a disponibilidade, porque o serviço passa a depender do banco e do broker ao mesmo tempo [R3].
- Um job enfileirado no meio da transação, fora do banco, pode rodar antes do commit ou continuar na fila depois de um rollback. Se for enfileirado depois do commit, uma queda entre os dois passos perde o trabalho em silêncio [R4].
- Vários workers disputando locks de jobs no próprio banco não escalam bem sob carga alta, e transações longas aumentam o tempo para um worker achar um job livre. A saída proposta é um processo que lê a tabela em lote e repassa a uma fila dedicada, como o Redis [R4].
- O Debezium, ferramenta de CDC, espera por padrão uma tabela com as colunas `id`, `aggregatetype`, `aggregateid`, `type` e `payload`, e usa o `aggregateid` como chave para manter a ordem por agregado no Kafka [R5].
- O Zapier usou outbox em SQLite local, em disco de cada pod, com pico em torno de 15.000 eventos por segundo e 50 arquivos por pod. Em março de 2026 contou que decidiu abandonar o modelo: o disco local era um dos principais pontos de falha, acúmulos grandes atrasavam a recuperação e o primeiro desenho dava erro `SQLITE_BUSY` [R6].
- Não encontrei relato confiável de um time que tenha usado outbox com polling em MySQL para webhooks e se arrependido. As críticas achadas são gerais ou de outra escala.

## 2. MySQL 8.0 e Prisma 5 como fila

- `SKIP LOCKED` devolve só as linhas que não estão travadas, sem esperar. O manual avisa que o resultado é uma visão inconsistente dos dados, imprópria para uso geral, mas útil para tabelas parecidas com filas. Também avisa que esses comandos não são seguros para replicação baseada em statement [R7].
- No nível padrão do InnoDB, REPEATABLE READ, uma leitura com lock por faixa usa gap locks ou next-key locks e bloqueia inserções de outras sessões naquele intervalo. Em READ COMMITTED o InnoDB trava só os registros de índice e permite inserir ao lado, com duas condições: podem aparecer linhas fantasma e o log binário precisa ser baseado em linha [R8].
- A Shopify trocou Redis por MySQL na reserva de estoque, com `SKIP LOCKED`. Encontrou gap locks em tabela vazia, inclusive no registro "supremum", que bloqueavam a transação de inserção e podiam gerar deadlock. Resolveu passando essas transações para READ COMMITTED [R9].
- No mesmo caso, houve deadlock quando dois fluxos tocavam duas tabelas em ordem diferente, resolvido com ordem única de aquisição. A chave primária auto incremental causava dois locks por reserva, reduzidos a um com chave composta. Em vendas de pico, a CPU do banco de escrita ficou abaixo de 50% [R9].
- Em teste da Percona com fila dinâmica (20 segundos, 5 escritores e 5 processadores), o processamento básico deixou 143.863 linhas para trás, o por blocos deixou 53 e o com `SKIP LOCKED` deixou 0. O teste rodou em um laptop, em 2020 [R10].
- Usuários do Symfony Messenger com MySQL 8.0.15 relataram teto de 3 a 4 mensagens por segundo e acúmulo de cerca de 80.000. A mesma consulta levava cerca de 0,002 s sem lock, 2 s com `FOR UPDATE` e 0,2 s com `SKIP LOCKED`. Subir de 8 para 80 processos piorou [R11].
- No InnoDB, uma linha apagada só sai fisicamente do disco no purge. Carga de escrita alta ou transação longa aumentam a lista de histórico, e muita escrita concentrada em uma tabela pode deixar o purge lento e aumentar o arquivo [R12].
- Cada índice secundário do InnoDB carrega as colunas da chave primária, então uma chave longa faz todos os índices ocuparem mais espaço [R13].
- UUIDs sem ordem temporal, como o v4, têm baixa localidade em índices de banco. O UUIDv7 começa com um timestamp Unix de 48 bits em milissegundos e melhora essa localidade [R16].
- O Prisma aceita `uuid(7)` no schema desde a versão 5.18.0, e o padrão continua sendo o v4 [R17].
- Uma coluna `JSON` do MySQL normaliza o documento: descarta chaves duplicadas, remove espaços extras e reordena as chaves. A ordem pode mudar entre versões do MySQL [R14].
- `GET_LOCK()` cria um lock nomeado e exclusivo por sessão, no servidor inteiro. Ele só sai com `RELEASE_LOCK()` ou com o fim da sessão, e não é liberado em commit nem em rollback [R15].
- Na transação interativa do Prisma, o tempo padrão para obter a transação é de 2 segundos e o tempo máximo de execução é de 5 segundos, com rollback ao estourar. A documentação recomenda transações curtas e sem chamadas de rede dentro delas [R18].
- O Prisma usa o nível de isolamento configurado no banco, que no MySQL é REPEATABLE READ, e aceita outro nível por transação. Conflito de escrita ou deadlock volta como erro `P2034`, e a recomendação é repetir a transação [R18].
- O Prisma não tem `FOR UPDATE` nas consultas `find*()`. O pedido está aberto desde janeiro de 2023, e a saída relatada é SQL bruto com `$queryRaw` dentro da transação [R19].

## 3. Duplicação e ordem nos provedores

- A Stripe avisa que um endpoint pode receber o mesmo evento mais de uma vez e pede que o cliente registre os IDs já processados. Avisa também que, em alguns casos, dois eventos diferentes são gerados para a mesma mudança, e aí a comparação é pelo ID do objeto junto com o tipo [R20].
- No GitHub, o header `X-GitHub-Delivery` identifica a entrega e continua igual quando o reenvio é pedido manualmente [R23].
- O GitHub não reenvia automaticamente entregas que falharam. O dono do webhook reenvia à mão ou com um script [R22].
- A Shopify usa dois identificadores: `X-Shopify-Webhook-Id` identifica a entrega e se repete nos retries, e `X-Shopify-Event-Id` é igual em todas as assinaturas que receberam o mesmo evento [R29].
- A Stripe não garante a ordem de entrega e pede que o cliente não use o campo `created` para ordenar nem para detectar duplicação, porque ele tem precisão de segundos [R20].
- A Shopify não garante ordem dentro de um tópico nem entre tópicos do mesmo recurso. Sugere ordenar pelo header `X-Shopify-Triggered-At` ou pelo `updated_at` do payload, e recomenda uma rotina de reconciliação, porque a entrega não é garantida [R27].
- A Wise avisa que notificações podem chegar fora de ordem e orienta comparar `data.occurred_at`. O campo `sent_at` indica o envio, não a ocorrência. Um dos eventos, `balances#update`, traz um número de sequência em que valor maior é sempre mais recente e buracos não indicam perda [R37].
- Para a Svix, ordem estrita custa caro: ou uma falha bloqueia todas as mensagens seguintes, ou a ordem se perde. Mesmo enviando em ordem, o cliente pode terminar o processamento fora dela. A empresa sugere enviar identificadores e deixar o cliente buscar o estado atual, e não recomenda números de sequência [R32].
- O modo FIFO da Svix entrega em ordem, mas cada chamada espera o sucesso da anterior, com vazão menor. O envio em lotes compensa parte da perda [R33].
- A Stripe recomenda eventos "thin", só com identificadores, para integrações novas, e o cliente busca o estado atual na API. Indica o formato snapshot quando é preciso ver o recurso em um ponto no tempo ou auditar os campos alterados. O snapshot pode chegar desatualizado e fica preso a uma versão da API [R21].
- A Stripe permite listar eventos não entregues dos últimos 30 dias pela API, com o filtro `delivery_success`, para o cliente se recuperar de uma queda [R67].
- A Svix oferece um endpoint de consulta em que o cliente lê a lista de eventos no próprio ritmo e guarda a posição (`offset`) [R34].

## 4. Política de retry

- A Stripe tenta por até três dias, com atraso exponencial, em modo de produção [R20].
- A Shopify tenta 8 vezes em 4 horas, considera falha se o cliente não responde em 5 segundos e remove a assinatura se as falhas continuam [R28].
- O Slack espera resposta em até 3 segundos e tenta de novo até três vezes: quase imediatamente, após 1 minuto e após 5 minutos. Com um recurso opcional, segue de hora em hora por 24 horas [R30].
- A Svix faz 8 tentativas no total: imediata, 5 segundos, 5 minutos, 30 minutos, 2 horas, 5 horas, 10 horas e mais 10 horas, cerca de 27,5 horas ao todo. A resposta tem de chegar em 30 segundos [R31].
- O Standard Webhooks recomenda uma agenda de vários dias com backoff exponencial e jitter. O exemplo da especificação soma 75,5 horas. O timeout sugerido fica entre 15 e 30 segundos [R38].
- O EventBridge, da AWS, usa timeout de 5 segundos e, por padrão, até 24 horas ou 185 tentativas nos event buses. Depois disso manda para a DLQ, se houver uma, ou descarta [R57].
- O GitHub espera uma resposta 2XX em até 10 segundos [R23].
- A AWS recomenda jitter não só em retries, mas em todo timer e tarefa periódica, para espalhar os picos. Lembra que retry é "egoísta": gasta mais tempo do servidor para aumentar a própria chance de sucesso, e pode atrasar a recuperação de um sistema sobrecarregado [R46].
- Retry em várias camadas multiplica a carga. No exemplo da AWS, 3 retries em cinco camadas chegam a 243 vezes a carga no banco. A orientação é repetir em um único ponto [R46].
- A AWS sugere escolher o timeout pela latência medida do destino, por exemplo o p99,9, para uma taxa aceitável de 0,1% de timeouts falsos [R46].
- Para a AWS, circuit breaker cria um comportamento modal difícil de testar e pode atrasar a recuperação. A preferência relatada é limitar retries com token bucket [R46].
- A Hookdeck trata 5xx e 429 como erros que valem retry, e os demais 4xx, inclusive o `410 Gone`, como permanentes, que vão direto para a DLQ. Recomenda full jitter, com `delay = random(0, exponential_delay)` [R48].
- O EventBridge repete apenas em `401`, `407`, `409`, `429` e `5xx`. Outros 4xx e os 3xx não são repetidos [R57].
- No Standard Webhooks, `410 Gone` significa que o cliente não quer mais receber e o envio deve parar. Em `429`, `502` e `504`, a recomendação é reduzir o ritmo [R38].
- O Slack deixa o cliente recusar o retry de um evento com o header `x-slack-no-retry: 1` [R30].
- `Retry-After` é o header padrão para o servidor dizer quanto tempo esperar antes da próxima requisição, em data ou em segundos [R45]. A Svix o respeita com teto de 7 dias [R31].
- Stripe e Standard Webhooks tratam redirecionamento 3xx como falha de entrega [R20, R38]. O Slack segue até dois redirecionamentos [R30].
- A Svix desativa o endpoint quando todas as tentativas falham por 5 dias e avisa a empresa que envia por um evento próprio [R31].
- O GitLab suspende o webhook após quatro falhas seguidas, por 1 minuto no começo e até 24 horas depois. Após 40 falhas seguidas, desativa de vez, e só um teste com resposta 2xx reativa [R36].
- O Slack suspende a assinatura quando mais de 95% das tentativas falham em 60 minutos, mas só para apps com pelo menos 1.000 eventos por hora [R30].
- O Standard Webhooks recomenda desativar endpoints que falham por muito tempo e avisar o cliente por outro canal, como email [R38].
- O GitHub permite reenviar entregas dos últimos 3 dias, e em repositórios só quem é admin pode fazer isso [R25].
- A Stripe permite reenvio manual por até 15 dias e mantém o payload completo por 30 dias [R21].
- O GitLab mostra as entregas dos últimos dois dias [R36].

## 5. Assinatura e rotação de secret

- A OWASP recomenda que quem envia assine juntos o ID do evento, o timestamp da entrega e o corpo bruto, e gere timestamp e assinatura novos a cada retry. Quem recebe deve rejeitar timestamps fora de uma tolerância pequena [R40].
- A mesma página observa que a assinatura do GitHub cobre só o corpo e não autentica nem o horário nem o header `X-GitHub-Delivery` [R40].
- A Stripe assina timestamp e corpo com HMAC-SHA256. Como o timestamp faz parte do conteúdo assinado, um invasor não consegue trocá-lo sem invalidar a assinatura. As bibliotecas toleram 5 minutos por padrão, e cada retry recebe timestamp e assinatura novos [R20].
- O Standard Webhooks assina `msg_id.timestamp.payload` com HMAC-SHA256 e envia os headers `webhook-id`, `webhook-timestamp` e `webhook-signature`. O secret deve ter entre 24 e 64 bytes aleatórios, com prefixo `whsec_` [R38].
- GitHub e Shopify assinam só o corpo com HMAC-SHA256 [R24, R29].
- A assinatura precisa ser calculada sobre os bytes exatos do corpo. Frameworks que reordenam chaves, removem espaços ou reconvertem o JSON quebram a verificação [R67].
- A comparação da assinatura deve ser em tempo constante. O GitHub pede para nunca usar `==` e cita `crypto.timingSafeEqual` [R24].
- Na Stripe, o secret antigo pode expirar na hora ou conviver com o novo por até 7 dias. Durante a convivência, ela envia uma assinatura para cada secret ativo, e o cliente aceita se uma delas conferir [R20].
- No Standard Webhooks, o header de assinatura é uma lista separada por espaço, e durante a rotação quem envia assina com a chave atual e com a antiga. A especificação não fixa a duração [R38].
- A Shopify não envia duas assinaturas: o cliente testa o secret atual e depois o antigo, e a troca pode levar até uma hora para valer [R29].
- A OWASP separa os dois casos. Na rotação planejada, quem envia assina com os dois secrets durante a convivência. Na suspeita de vazamento, o secret antigo deve ser revogado imediatamente, porque aceitar um secret comprometido durante a convivência ainda permite entregas forjadas [R40].
- A OWASP recomenda guardar os secrets de assinatura em um gerenciador de secrets e deixar fora dos logs tanto os secrets quanto os valores de assinatura [R40].
- A OWASP recomenda não registrar em log o corpo completo das requisições, que costuma ter dados pessoais [R40].
- As janelas sugeridas para o cliente guardar IDs são curtas: 5 minutos no exemplo do Standard Webhooks [R38] e o dobro da tolerância, 10 minutos, na OWASP [R40].
- O Standard Webhooks também define assinatura assimétrica com ed25519, em que só quem envia tem a chave privada. Custa mais CPU, mas evita que um secret compartilhado vaze do lado do cliente [R38].
- A RFC 9421, de fevereiro de 2024, padroniza assinatura de mensagens HTTP, inclusive com HMAC-SHA256 e os parâmetros `created`, `expires` e `nonce`. O corpo não é coberto diretamente: entra pelo campo Content-Digest [R44].
- No GitHub, o ID do cadastro vai em `X-GitHub-Hook-ID` e o da entrega em `X-GitHub-Delivery` [R26]. No Standard Webhooks, `webhook-id` é o ID do evento [R38].

## 6. SSRF e autorização

- A OWASP lista webhooks entre os recursos que abrem espaço para SSRF, porque o servidor acessa um endereço escolhido pelo usuário [R43]. A PlanetScale chama SSRF de a principal vulnerabilidade de qualquer serviço de webhooks [R54].
- Em um cenário da OWASP, a API testa o webhook e mostra a resposta, e assim o atacante lê credenciais do ambiente de nuvem. A recomendação é não devolver respostas brutas ao cliente [R43]. A PlanetScale faz o mesmo alerta sobre exibir a resposta na tela [R54].
- Validar a URL no cadastro não basta, porque o DNS pode mudar depois [R54]. A verificação precisa valer para o IP em que a conexão é feita, rejeitando todo endereço que não seja público [R40, R41].
- A OWASP recomenda desativar redirecionamentos ou repetir a verificação em cada salto [R40].
- A segunda camada é a rede: isolar o worker ou seu proxy de saída em um segmento sem rota para serviços internos [R40]. A Convoy recomenda usar o filtro de IP e o proxy juntos [R55].
- O Smokescreen, da Stripe, é um proxy HTTP CONNECT que só permite conexão com IPs públicos por padrão. A página não confirma proteção contra DNS rebinding [R56].
- Em julho de 2026, a Svix corrigiu uma falha em que URLs com IPv6 literal entre colchetes passavam pelo filtro de IP. Quem podia criar endpoints conseguia apontar para endereços internos [R53].
- A OWASP define autorização por objeto como a checagem de que o usuário só acessa os objetos permitidos a ele, e pede essa checagem em toda função que usa um ID enviado pelo cliente [R42].
- A Stripe trata a permissão de criar ou alterar webhooks como credencial administrativa, porque ela dá acesso ao conteúdo de qualquer evento da conta [R67].

## 7. Isolamento entre clientes

- Em 20/04/2019, um único cliente com webhooks mal configurados encheu a fila de retry da Onfido e atrasou as entregas de todos os clientes por pouco mais de uma hora. O backoff exponencial não ajudou, porque aqueles webhooks nunca teriam sucesso. A equipe esvaziou a fila de retry, ajustou o limite do cliente e planejou um circuit breaker com aviso ao cliente [R51].
- A Atlassian entrega mais de 10 bilhões de eventos por mês com filas separadas por pipeline, retry com backoff e jitter, DLQ e um limite de entregas simultâneas por destinatário. Cada reserva desse limite expira em pouco tempo, para uma queda não prender capacidade [R52].
- A Svix limita mensagens por segundo por endpoint e segura o excesso em vez de descartar. Se o volume fica sempre acima do limite, o atraso cresce sem parar [R35].
- O Slack limita a 30.000 entregas por workspace e app a cada 60 minutos, e avisa com um evento próprio quando o limite é atingido [R30].
- A AWS descreve proteção contra vizinho barulhento em sistemas multitenant e o desvio do excesso para filas separadas. Descreve também o comportamento bimodal das filas: sem acúmulo a latência é baixa, e com acúmulo o sistema entra em um modo muito mais lento [R47].
- No incidente de outubro de 2018, o GitHub pausou os webhooks de propósito, acumulou mais de cinco milhões de eventos na fila e descartou cerca de 200.000 payloads que passaram do prazo interno de validade. A degradação durou 24 horas e 11 minutos [R50].
- Depois de um atraso, o cliente recebe o acumulado de uma vez. A Hookdeck relata um caso da Shopify com cerca de 8 horas de atrasos e volume de até 3 vezes o normal [R49].
- A busca indicou um relato da Gusto sobre tempestade de retries em webhooks, mas a página recusou o acesso e não pude confirmar o conteúdo. Por isso ele não é usado como evidência.

## 8. Construir ou usar pronto

- O servidor da Svix tem licença MIT, é escrito em Rust, exige PostgreSQL e usa Redis de forma opcional. Bloqueia envio para IPs internos por padrão [R58].
- O Outpost, da Hookdeck, tem licença Apache 2.0, é escrito em Go e depende de Redis, PostgreSQL e uma fila de mensagens [R59].
- O BullMQ, fila para Node.js, guarda os dados no Redis. A documentação manda configurar a persistência à parte e usar `maxmemory-policy` igual a `noeviction` [R60].
- O Standard Webhooks tem biblioteca para JavaScript e TypeScript, publicada no npm como `standardwebhooks`. O comitê técnico reúne pessoas de Zapier, Twilio, Kong, Supabase, Svix e outras, e a página cita OpenAI, Anthropic, Google Gemini e PagerDuty entre os adotantes [R39].
- A página descreve a especificação como rascunho mais recente e não informa versão estável [R39].
- O GitLab já envia `webhook-id`, `webhook-timestamp` e `webhook-signature`, mantém `Idempotency-Key` por compatibilidade e desaconselha o token em texto puro em webhooks novos [R36].

## 9. O que medir

- A equipe do AWS IoT criou a métrica `AgeOfFirstAttempt`, que mede a idade da mensagem só na primeira tentativa. Ela ignora retries e mostra cedo um problema do sistema inteiro [R47].
- A taxa de mensagens descartadas ou enviadas à DLQ é uma boa medida de disponibilidade, mas pode chegar tarde demais para ser o único alerta [R47].
- A idade das mensagens na fila mostra quando o sistema está ficando para trás [R47].
- Para webhooks, a OWASP recomenda registrar horário, status da resposta, ID e tipo do evento e latência [R40].

## 10. Cliente HTTP e versões da plataforma

- No undici, a biblioteca por trás do `fetch` do Node, os timeouts padrão são de 300 segundos para headers, 300 segundos para o corpo e 10 segundos para conectar. O limite de tamanho da resposta vem desligado [R61].
- O `fetch` aceita `redirect` como `error`, `follow` ou `manual`. A documentação avisa que métodos como `text()` e `json()` colocam o corpo inteiro na memória e não devem ser usados com respostas não confiáveis [R62].
- O Node.js 20 chegou ao fim do suporte em 30/04/2026. O 22 vai até 30/04/2027 e o 24 até 30/04/2028 [R63]. A página de versões recomenda só versões LTS em produção [R64].
- O MySQL 8.0 chegou ao fim de vida em abril de 2026, na versão 8.0.46, com recomendação de migrar para o 8.4 LTS [R65].
- No MySQL 8.4, o plugin `mysql_native_password` vem desativado e a variável `default_authentication_plugin` foi removida [R66].
- O Standard Webhooks recomenda payloads pequenos, em geral abaixo de 20 KB, para não impor carga desnecessária ao cliente [R38]. O GitHub limita a 25 MB e não entrega o que passa disso [R26].

## Referências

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

