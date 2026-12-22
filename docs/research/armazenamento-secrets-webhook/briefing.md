Resumo Preparatório para Deep Research

Tema técnico: armazenamento seguro, no MySQL, das secrets usadas para assinar webhooks com HMAC-SHA256.

Motivação / Problema a resolver: cada endpoint de webhook terá uma secret própria, guardada na tabela de configuração junto com url, customer_id e estado ativo ([09:21] Sofia, [09:21] Bruno). A reunião não disse como proteger esse valor no banco. O worker precisa da secret original para assinar cada envio, então guardar só um hash, como o projeto faz com senhas em `src/modules/users/user.service.ts`, não serve (análise). Quem conseguir ler a tabela ou um backup com as secrets em texto puro poderá forjar notificações em nome da plataforma (análise). O time já viu um cliente vazar a secret no log da aplicação dele ([09:22] Diego).

Foco principal: segurança. Em segundo lugar, o custo de operação para um time pequeno.

Contexto de aplicação: API de pedidos em produção, com webhooks só de saída. A API gera a secret e a devolve na criação do webhook ([09:31] Marcos). Um worker, em processo separado e no mesmo banco, vai ler a secret para assinar os envios ([09:11] Diego, [09:30] Bruno). Na rotação, duas secrets do mesmo endpoint ficam válidas por 24 horas ([09:21] Sofia).

Nível de profundidade desejado: prática, com a base conceitual necessária para comparar as opções (suposição).

Tecnologias ou stacks relevantes: Node.js 20 ou superior, TypeScript 5.6.3, Prisma 5.22.0, Zod 3.23.8, Pino 9.5.0 e MySQL 8.0 (imagem do `docker-compose.yml`). Hoje os segredos da aplicação, como o JWT_SECRET, chegam por variável de ambiente (`src/config/env.ts`). O projeto não tem código de criptografia reversível nem integração com cofre de segredos.

Desejo de incluir casos reais ou exemplos: sim, com provedores de webhook conhecidos e exemplos de código na stack do projeto (suposição).

Resultado esperado: comparativo técnico das opções, com recomendação por cenário de hospedagem, para apoiar um ADR sobre a proteção das secrets e a revisão de segurança da Sofia ([09:46] Sofia) (suposição).

O que já está decidido:
- Assinatura HMAC-SHA256 sobre o corpo do request, uma secret por endpoint e rotação com 24 horas de convivência ([09:22] Sofia).
- A secret é gerada pela plataforma, não pelo cliente, e devolvida na criação ([09:31] Marcos).
- A secret fica na tabela de configuração de webhook ([09:21] Bruno, confirmado por Sofia). A pesquisa trata de como protegê-la ali. Guardá-la em um cofre externo entra só como contraponto.
- Reuso máximo do que o projeto já tem ([09:30] Larissa). O time também evitou infraestrutura nova ao descartar o Redis ([09:07] Diego). Isso não foi dito sobre serviços de chaves, mas é um critério a pesar (análise).

O que ainda não se sabe:
- Hospedagem em produção: não há provedor de nuvem nem tipo de MySQL definido no material. Isso muda quais serviços de chaves e quais recursos do banco estão disponíveis. A resposta deve cobrir nuvem com serviço gerenciado de chaves e servidor próprio sem esse serviço.
- Regras de compliance ou exigências contratuais dos clientes: nada foi citado. A resposta deve separar o que é boa prática do que só vale sob uma norma específica.
- Volume de webhooks e de envios: não informado. A resposta deve avaliar o custo de decifrar a cada envio em volume baixo e em volume alto, sem presumir um número.
- Quem acessa o banco e os backups de produção: não informado. A resposta deve deixar claro contra qual tipo de acesso cada opção protege.
- Se a secret pode ser consultada de novo depois da criação: a reunião não definiu. A resposta deve comparar "mostrar só uma vez" com "permitir nova consulta".

Perguntas que a pesquisa precisa responder (documento curto, a pedido do usuário):
1. Contra quais ameaças cada opção protege (vazamento de backup, SQL injection, acesso interno ao banco, invasão da aplicação) e quais continuam abertas?
2. Como se comparam texto puro com controle de acesso, criptografia do disco ou da tabela no MySQL, funções de criptografia do próprio MySQL, criptografia na aplicação e criptografia de envelope com serviço de chaves?
4. Se a criptografia for na aplicação, qual algoritmo usar, como tratar nonce e autenticação, e como impedir que um valor cifrado seja copiado para o registro de outro webhook?
5. Onde guardar a chave de criptografia, com e sem serviço gerenciado, e como API e worker a acessam?

Fora desta pesquisa, por escolha do usuário na aprovação do briefing:
3. É viável derivar as secrets de uma chave mestra em vez de guardá-las? Como ficariam a rotação e o impacto de um vazamento dessa chave?
6. Como trocar a chave de criptografia sem parar os envios e sem trocar as secrets dos clientes?
7. Como modelar no banco a secret atual e a anterior durante as 24 horas, e como apagar a anterior de fato, inclusive em backups?
8. O que provedores de webhook conhecidos documentam sobre geração, exibição, rotação e armazenamento das secrets?
9. O que custa cifrar na aplicação com Prisma 5.22 e Node 20: módulo nativo ou biblioteca, latência por envio, cache da chave ou da secret decifrada e risco de perder a chave?
10. Como evitar que a secret vaze por logs, erros e respostas da API? Hoje a lista de campos ocultados em `src/shared/logger/index.ts` cobre senhas e tokens, mas não um campo `secret`.
