# Notas: armazenamento das secrets de webhook

Escopo: perguntas 1, 2, 4 e 5 do briefing. Pesquisa feita em 22/12/2026.

## Pergunta 1: ameaças

- A camada de criptografia deve sair do modelo de ameaças. A criptografia no hardware protege contra roubo físico do servidor, mas não contra um atacante que o comprometeu remotamente [R1].
- A criptografia do InnoDB decifra a chave do tablespace quando uma aplicação ou usuário autenticado acessa os dados [R2].
- O `mysqldump` gera comandos SQL que recriam os objetos e os dados, e exige ao menos o privilégio `SELECT` nas tabelas [R5].
- A criptografia do binlog vem desligada por padrão. Mesmo com ela ligada, cópias feitas com `mysqlbinlog` ficam sem criptografia [R4].
- O GitHub já cifra os dados em repouso e cifra colunas sensíveis como defesa adicional contra leitura ou alteração em acesso indevido ao banco e contra exposição acidental em logs [R8].
- No desenho do Cash App, quem tem só o banco não decifra os dados sem a chave de serviço. Continua possível explorar o serviço (execução remota de código, por exemplo) para que ele decifre [R9].
- Na CircleCI, em dezembro de 2022, os dados levados estavam cifrados em repouso, mas o invasor extraiu as chaves de um processo em execução. A empresa recomendou que os clientes trocassem seus segredos [R10].
- Guardar chaves separadas dos dados impede que quem obtém só um dos dois, por SQL injection por exemplo, decifre o conteúdo [R1].
- Contra SQL injection, a OWASP recomenda consultas parametrizadas, privilégio mínimo por conta e views que limitem a leitura de campos [R11].
- O Prisma alerta para SQL injection ao montar texto com entrada não confiável em `$queryRaw` e em `$queryRawUnsafe` [R12]. O código em `src/` não usa consultas cruas hoje.

## Pergunta 2: comparação das opções

- O InnoDB usa uma chave mestra e chaves por tablespace: ECB para cifrar a chave do tablespace e CBC para os dados. Redo log e undo log exigem opções próprias, `innodb_redo_log_encrypt` e `innodb_undo_log_encrypt` [R2].
- Se a chave mestra do InnoDB for perdida, os dados cifrados não são recuperáveis [R2].
- Na edição Community, o keyring disponível é em arquivo local (`component_keyring_file`). AWS KMS, HashiCorp Vault, KMIP e OCI ficam na Enterprise. O manual avisa que o keyring em arquivo não é solução de conformidade: padrões como PCI e FIPS pedem gestão de chaves em cofre ou HSM [R3].
- O RDS cifra armazenamento, logs, backups automáticos, réplicas e snapshots com AES-256 e decifra de forma transparente, sem mudar a aplicação. Não dá para ligar a criptografia em uma instância existente, só criando outra [R7].
- As funções `AES_ENCRYPT()` e `AES_DECRYPT()` usam `aes-128-ecb` por padrão. As alternativas são CBC, CFB1, CFB8, CFB128 e OFB, sem modo autenticado. Com dado ou chave inválidos, a decifragem pode devolver lixo em vez de `NULL` [R6].
- Valores e chaves passados a essas funções vão em texto claro ao servidor se a conexão não usar SSL e aparecem nos logs em que forem gravados. O manual sugere cifrar no cliente [R6].
- Na criptografia de envelope, o KMS gera uma chave de dados, devolve uma cópia em claro e outra cifrada, e a cifrada pode ficar junto dos dados. O KMS não guarda nem controla as chaves de dados [R17].
- O `Encrypt` do KMS aceita até 4096 bytes e cita senhas de banco como uso típico. O resultado é binário e pode chegar a 6144 bytes [R18].
- O Cash App evitou uma chamada ao KMS por operação por causa de latência, disponibilidade e custo. A chave de serviço, cifrada pelo KMS, é decifrada na inicialização e fica em memória [R9].
- O Google recomenda uma chave de dados nova a cada escrita e nunca a mesma para dois usuários [R21]. Diverge do desenho de chave de serviço do Cash App [R9].
- Preço do AWS KMS em 22/12/2026: US$ 1 por mês por chave, US$ 0,03 por 10.000 chamadas no exemplo da página e 20.000 chamadas grátis por mês. A primeira e a segunda rotação somam US$ 1 por mês cada [R20].
- O MySQL 8.0 chegou ao fim de vida em abril de 2026, na versão 8.0.46. A Oracle orienta migrar para o 8.4 LTS ou para uma versão Innovation [R29].

## Pergunta 4: algoritmo, nonce e vínculo com o registro

- A OWASP recomenda AES com chave de pelo menos 128 bits, idealmente 256, e modos autenticados, com GCM e CCM como primeira escolha [R1].
- O AES-256-GCM da RFC usa nonce de 12 octetos e tag de 16 octetos [R14].
- Repetir o nonce com a mesma chave revela o XOR dos dois textos e permite recuperar a chave interna de integridade, o que facilita forjar mensagens [R14].
- O NIST trata a unicidade do IV como quase tão importante quanto o sigilo da chave e limita a 2^32 as cifragens por chave com IV aleatório, somando todas as instâncias [R13].
- No Node.js 20, o IV deve ser imprevisível e único, mas não precisa ser secreto. `setAAD()` vem antes de `update()`, `getAuthTag()` depois de `final()`, e a decifragem lança erro em `final()` se a autenticação falhar. Desde a 20.13.0, usar tag de GCM diferente de 128 bits sem `authTagLength` está obsoleto [R15].
- O texto devolvido por `decipher.update()` ainda não foi autenticado; a garantia só vem em `final()` [R15].
- Sem vínculo com o registro, um atacante com escrita no banco copia um valor cifrado para outra linha e faz a aplicação decifrá-lo. A defesa é incluir tabela, coluna e chave primária nos dados autenticados (AAD), sem concatenação ambígua [R16].
- Com várias chaves possíveis por registro em sistema com múltiplos clientes, um modo que não se compromete com a chave enfraquece essa defesa [R16].
- O contexto de criptografia do KMS cumpre o papel do AAD: sem o mesmo contexto, a decifragem falha. Ele aparece em claro no CloudTrail e não pode conter dado sensível [R19].
- O Node.js 20 chegou ao fim de vida em 30/04/2026. O 22 vai até 30/04/2027 e o 24 até 30/04/2028 [R30].
- Exemplo de código executado no Node.js 24.15.0: ida e volta correta e rejeição de valor copiado para outro webhook, de outro cliente, com identificador de chave trocado, adulterado ou truncado. Uma secret de 43 caracteres ocupou 101 caracteres cifrada.

## Pergunta 5: onde guardar a chave

- A OWASP prefere serviços de chaves ou cofres. Sem eles: não colocar a chave no código nem no controle de versão, restringir permissões de arquivos e evitar variáveis de ambiente, expostas por exemplo em `/proc/self/environ` [R1].
- Para contêineres, a OWASP só recomenda variável de ambiente quando arquivo montado e busca direta no cofre não forem possíveis [R23].
- O systemd entrega credenciais em arquivo restrito ao usuário do serviço, sem repassá-las aos processos filhos, e pode cifrá-las com chave do TPM2 ou do próprio host [R24].
- O Docker Compose monta cada secret como arquivo em `/run/secrets` e libera o acesso serviço por serviço [R25].
- Posição contrária: o Twelve-Factor App recomenda guardar configuração, credenciais inclusive, em variáveis de ambiente [R26].
- No ECS, a role da tarefa entrega credenciais próprias a cada serviço e o CloudTrail registra o uso. A AWS avisa que contêiner não é fronteira de segurança: em EC2, uma tarefa pode alcançar credenciais de outra [R22].
- A permissão no KMS é por operação (`kms:Encrypt`, `kms:Decrypt`) e pode exigir um contexto [R18, R19].
- O motor Transit do Vault cifra como serviço, sem guardar os dados, em infraestrutura própria [R27].
- Dados cifrados com chave perdida não voltam, então a chave precisa de backup. Uma chave deve ter uma só finalidade [R28].
- Não confirmado: o artigo da InfoQ sobre criptografia na aplicação não abriu e não foi usado.

## Referências

- **R1:** [Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html). OWASP, sem data. Camadas de criptografia, modos autenticados, guarda e separação de chaves.
- **R2:** [InnoDB Data-at-Rest Encryption](https://dev.mysql.com/doc/refman/8.0/en/innodb-data-encryption.html). Oracle, manual do MySQL 8.0. O que a criptografia de tablespace cobre, modos e perda da chave mestra.
- **R3:** [The MySQL Keyring](https://dev.mysql.com/doc/refman/8.0/en/keyring.html). Oracle, manual do MySQL 8.0. Quais keyrings existem em cada edição.
- **R4:** [Encrypting Binary Log Files and Relay Log Files](https://dev.mysql.com/doc/refman/8.0/en/replication-binlog-encryption.html). Oracle, manual do MySQL 8.0. Criptografia do binlog e cópias feitas com mysqlbinlog.
- **R5:** [mysqldump](https://dev.mysql.com/doc/refman/8.0/en/mysqldump.html). Oracle, manual do MySQL 8.0. Conteúdo do backup lógico e privilégio exigido.
- **R6:** [Encryption and Compression Functions](https://dev.mysql.com/doc/refman/8.0/en/encryption-functions.html). Oracle, manual do MySQL 8.0. Modos, exposição de chaves e comportamento das funções AES.
- **R7:** [Encrypting Amazon RDS resources](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html). AWS, sem data. O que a criptografia do RDS cobre e seus limites.
- **R8:** [Why and how GitHub encrypts sensitive database columns using ActiveRecord::Encryption](https://blog.github.com/engineering/why-and-how-github-encrypts-sensitive-database-columns-using-activerecordencryption/). GitHub, 26/10/2022, atualizado em 26/09/2023. Caso real de criptografia de colunas.
- **R9:** [App-Layer Encryption in AWS](https://code.cash.app/app-layer-encryption). Cash App, 04/03/2020. Modelo de ameaças e chave de serviço protegida por KMS.
- **R10:** [CircleCI incident report for January 4, 2023 security incident](https://circleci.com/blog/jan-4-2023-incident-report/). CircleCI, janeiro de 2023. Chaves extraídas de um processo em execução.
- **R11:** [SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html). OWASP, sem data. Consultas parametrizadas, privilégio mínimo e views.
- **R12:** [Raw queries](https://www.prisma.io/docs/orm/prisma-client/using-raw-sql/raw-queries). Prisma, documentação atual, não específica da 5.22. Risco de SQL injection em consultas cruas.
- **R13:** [SP 800-38D: Galois/Counter Mode (GCM) and GMAC](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf). NIST, novembro de 2007. Unicidade do IV e limite de usos por chave.
- **R14:** [RFC 5116: An Interface and Algorithms for Authenticated Encryption](https://www.rfc-editor.org/rfc/rfc5116.txt). IETF, janeiro de 2008. Dados associados, tamanhos do AES-256-GCM e efeito de repetir o nonce.
- **R15:** [Crypto](https://nodejs.org/docs/latest-v20.x/api/crypto.html). Node.js, documentação da versão 20. API de GCM usada no exemplo.
- **R16:** [Database Cryptography Fur the Rest of Us](https://soatok.blog/2023/03/01/database-cryptography-fur-the-rest-of-us/). Soatok, 01/03/2023. Análise de especialista sobre cópia de valores cifrados entre registros.
- **R17:** [Generate data keys](https://docs.aws.amazon.com/kms/latest/developerguide/data-keys.html). AWS KMS, sem data. Como funciona a criptografia de envelope.
- **R18:** [Encrypt](https://docs.aws.amazon.com/kms/latest/APIReference/API_Encrypt.html). AWS KMS, referência da API. Limite de tamanho e permissão da operação.
- **R19:** [Encryption context](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html). AWS KMS, sem data. Contexto como dado autenticado, política e auditoria.
- **R20:** [AWS KMS Pricing](https://aws.amazon.com/kms/pricing/). AWS, consultado em 22/12/2026. Preço por chave e por chamada.
- **R21:** [Envelope encryption](https://docs.cloud.google.com/kms/docs/envelope-encryption). Google Cloud, sem data. Boas práticas para chaves de dados e chaves mestras.
- **R22:** [Amazon ECS task IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html). AWS, sem data. Credencial própria por serviço e seus limites.
- **R23:** [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html). OWASP, sem data. Arquivo montado contra variável de ambiente.
- **R24:** [System and Service Credentials](https://systemd.io/CREDENTIALS/). Projeto systemd, sem data. Entrega de chaves a serviços em servidor próprio.
- **R25:** [Manage secrets securely in Docker Compose](https://docs.docker.com/compose/how-tos/use-secrets/). Docker, sem data. Secrets como arquivos e acesso por serviço.
- **R26:** [The Twelve-Factor App: Config](https://12factor.net/config). Sem data. A posição a favor de variáveis de ambiente.
- **R27:** [Transit secrets engine](https://developer.hashicorp.com/vault/docs/secrets/transit). HashiCorp Vault, sem data. Criptografia como serviço em infraestrutura própria.
- **R28:** [Key Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Key_Management_Cheat_Sheet.html). OWASP, sem data. Backup, perda e finalidade única das chaves.
- **R29:** [MySQL 8.0 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/). Oracle, versão 8.0.46. Fim de vida do MySQL 8.0.
- **R30:** [Node.js Release Working Group](https://github.com/nodejs/release). Node.js, consultado em 22/12/2026. Fim de vida do Node.js 20.
