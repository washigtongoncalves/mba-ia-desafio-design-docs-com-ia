# Deep Research: Armazenamento das secrets de webhook

**Título:** Armazenamento seguro, no MySQL, das secrets usadas para assinar webhooks com HMAC-SHA256
**Versão:** 1.0
**Data:** 22/12/2026
**Responsável:** Claude (IA), a pedido do time do projeto

## 1. Contexto e Motivação

Cada endpoint de webhook terá uma secret própria ([09:21] Sofia), guardada na tabela de configuração junto com url, customer_id e estado ativo ([09:21] Bruno). A reunião não disse como proteger esse valor.

A proteção usada para senhas em `src/modules/users/user.service.ts`, o hash com bcrypt, não serve aqui: o worker precisa da secret original para assinar cada envio. Quem ler a secret em texto puro consegue forjar notificações em nome da plataforma. (análise)

O documento responde às perguntas 1, 2, 4 e 5 do briefing: ameaças, comparação das opções, algoritmo e guarda da chave. As outras seis ficaram fora por escolha do usuário e estão listadas na seção 15.

**Resposta curta (análise):** cifrar a secret na aplicação antes de gravar, com a chave fora do banco e o valor preso ao webhook dono.

| Hospedagem | Recomendação (análise) |
| --- | --- |
| Nuvem com serviço gerenciado de chaves | Cifrar pelo serviço de chaves, com a API autorizada só a cifrar e o worker só a decifrar |
| Servidor próprio, sem esse serviço | AES-256-GCM com `node:crypto` e chave em arquivo restrito, entregue pelo systemd ou pelo Docker Compose |
| Ambos | Criptografia de disco ou do banco como camada adicional, nunca como a única |

## 2. Fundamentos e Conceitos-Chave

- **Criptografia em repouso:** protege os arquivos no disco. No InnoDB, quando uma aplicação ou usuário autenticado acessa os dados, o banco decifra a chave do tablespace e entrega o conteúdo [R2].
- **Criptografia autenticada:** além do sigilo, garante integridade e autenticidade [R1]. Um valor alterado é recusado.
- **Nonce ou IV:** valor que acompanha cada cifragem. Precisa ser único por chave e não precisa ser secreto [R15].
- **AAD (dados associados):** informação que não é cifrada, mas é autenticada junto [R14]. Serve para prender o valor cifrado ao registro dono.
- **Criptografia de envelope:** o serviço de chaves gera uma chave de dados e devolve uma cópia em claro, para uso imediato, e outra cifrada, que pode ficar junto dos dados. O AWS KMS não guarda nem controla as chaves de dados [R17].

## 3. Panorama e Abordagens Existentes

**Comparação das opções** (análise, com os fatos referenciados)

| Opção | O que ganha | O que custa |
| --- | --- | --- |
| Texto puro com controle de acesso | Nenhum trabalho novo. Privilégio mínimo e views que limitam campos reduzem a leitura [R11] | Qualquer cópia ou leitura da tabela entrega todas as secrets |
| Criptografia de disco ou tabela | Transparente para a aplicação. No RDS, cobre armazenamento, logs, backups automáticos, réplicas e snapshots, com AES-256 [R7] | Não protege contra quem consulta o banco. No RDS, não dá para ligar em uma instância existente, só criando outra [R7] |
| Funções AES do MySQL | Não exige biblioteca na aplicação | Sem modo autenticado, e a chave passa pelo servidor do banco [R6] |
| Criptografia na aplicação, chave local | O banco só vê o valor cifrado. Funciona em qualquer hospedagem | O time guarda a chave e faz o backup dela. A API e o worker precisam da mesma chave |
| Criptografia com serviço de chaves | A chave mestra não pode ser baixada [R17], o uso fica registrado no CloudTrail [R19] e a permissão pode ser separada por processo | Dependência externa, custo por chamada e vínculo com um provedor |

O Vault, da HashiCorp, tem um motor chamado Transit que cifra como serviço, sem guardar os dados [R27]. Permitiria algo parecido em servidor próprio, mas exige operar mais uma infraestrutura, o que pesa contra ele em um time que descartou o Redis por esse motivo ([09:07] Diego). (análise)

## 4. Arquiteturas e Modelos de Aplicação

Fluxo recomendado (análise). Muda entre os cenários só quem guarda a chave:

```mermaid
flowchart LR
  API[API: gera a secret] -->|cifra| K[Chave: arquivo local ou serviço de chaves]
  API -->|grava o valor cifrado| DB[(MySQL)]
  DB -->|lê o valor cifrado| W[Worker]
  W -->|decifra| K
  W -->|assina com HMAC-SHA256 e envia| C[Cliente]
```

Com um serviço de chaves, há três desenhos:

1. **Cifrar a secret direto no serviço.** O `Encrypt` do AWS KMS aceita até 4096 bytes, e a documentação cita senhas de banco como uso típico [R18]. Uma secret cabe com folga, então é o desenho mais simples. (análise)
2. **Uma chave de dados por secret.** O Google recomenda gerar uma chave de dados nova a cada escrita e nunca usar a mesma para dois usuários [R21]. Para um valor tão pequeno, faz o mesmo número de chamadas que o desenho 1 e guarda mais um campo. (análise)
3. **Uma chave de serviço, decifrada na inicialização.** O Cash App faz assim: a chave de serviço fica cifrada pelo KMS, é decifrada quando o serviço sobe e permanece em memória. O motivo foi evitar latência, risco de disponibilidade e custo de uma chamada por operação [R9].

Os desenhos 2 e 3 vêm de recomendações que divergem. A diferença é de prioridade: o Google reduz o que uma chave exposta revela, e o Cash App reduz a dependência do KMS em cada operação. (análise)

## 5. Estratégias, Algoritmos e Mecanismos

**Algoritmo.** A OWASP recomenda AES com chave de pelo menos 128 bits, idealmente 256, em modo autenticado, com GCM e CCM como primeira escolha [R1]. O AES-256-GCM da RFC 5116 usa nonce de 12 octetos e tag de 16 octetos [R14].

**Nonce.** Repetir o nonce com a mesma chave revela o XOR dos dois textos e permite recuperar a chave interna de integridade, o que facilita forjar mensagens [R14]. O NIST trata a unicidade do IV como quase tão importante quanto o sigilo da chave e limita a 2^32 as cifragens por chave com IV aleatório, somando todas as instâncias [R13]. O sistema cifra só ao criar ou rotacionar uma secret, não a cada envio. O limite, de cerca de 4,3 bilhões, fica muito distante, e um nonce aleatório novo a cada cifragem basta. (análise)

**Vínculo com o registro.** Sem ele, quem consegue escrever no banco copia um valor cifrado para outra linha e faz a aplicação decifrá-lo. A defesa é incluir tabela, coluna e chave primária no AAD, sem concatenação ambígua [R16]. No KMS, o contexto de criptografia cumpre esse papel: sem o mesmo contexto, a decifragem falha. O contexto aparece em claro no CloudTrail e não pode conter dado sensível [R19].

Neste projeto, prenda o valor ao id do webhook, ao customer_id e a um nome fixo de finalidade. Não inclua se a secret é a atual ou a anterior, senão mudar o papel dela na rotação obrigaria a cifrar de novo. (análise)

**No Node.js 20.** `setAAD()` vem antes de `update()` e `getAuthTag()` depois de `final()`. O texto devolvido por `decipher.update()` ainda não foi autenticado: a garantia só vem em `final()`, que lança erro se a autenticação falhar. Desde a 20.13.0, usar tag de GCM diferente de 128 bits sem definir `authTagLength` está obsoleto [R15].

Exemplo para a chave local (análise):

```typescript
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';

const ALGORITHM = 'aes-256-gcm';
const FORMAT = 'v1';
const IV_BYTES = 12;
const TAG_BYTES = 16;

type SecretContext = { webhookId: string; customerId: string };
type KeyRing = { currentId: string; keys: Map<string, Buffer> }; // cada chave tem 32 bytes

function buildAad(keyId: string, ctx: SecretContext): Buffer {
  return Buffer.from(
    JSON.stringify([FORMAT, keyId, 'webhook-signing-secret', ctx.customerId, ctx.webhookId]),
    'utf8',
  );
}

export function encryptSecret(plain: string, ctx: SecretContext, ring: KeyRing): string {
  const key = ring.keys.get(ring.currentId);
  if (!key) throw new Error('Current encryption key not loaded');
  const iv = randomBytes(IV_BYTES);
  const cipher = createCipheriv(ALGORITHM, key, iv, { authTagLength: TAG_BYTES });
  cipher.setAAD(buildAad(ring.currentId, ctx));
  const data = Buffer.concat([cipher.update(plain, 'utf8'), cipher.final()]);
  const packed = Buffer.concat([iv, cipher.getAuthTag(), data]).toString('base64url');
  return `${FORMAT}.${ring.currentId}.${packed}`;
}

export function decryptSecret(stored: string, ctx: SecretContext, ring: KeyRing): string {
  const [format, keyId, packed, ...rest] = stored.split('.');
  if (format !== FORMAT || !keyId || !packed || rest.length > 0) {
    throw new Error('Unknown secret format');
  }
  const key = ring.keys.get(keyId);
  if (!key) throw new Error('Encryption key not loaded');
  const raw = Buffer.from(packed, 'base64url');
  const iv = raw.subarray(0, IV_BYTES);
  const tag = raw.subarray(IV_BYTES, IV_BYTES + TAG_BYTES);
  const decipher = createDecipheriv(ALGORITHM, key, iv, { authTagLength: TAG_BYTES });
  decipher.setAAD(buildAad(keyId, ctx));
  decipher.setAuthTag(tag);
  const data = decipher.update(raw.subarray(IV_BYTES + TAG_BYTES));
  // final() lança erro se o valor, a chave ou o contexto não baterem.
  return Buffer.concat([data, decipher.final()]).toString('utf8');
}
```

O exemplo foi executado no Node.js 24.15.0, não no 20. A ida e volta funcionou, e foram rejeitados o valor copiado para outro webhook, o de outro cliente, o que teve o identificador de chave trocado, o adulterado e o truncado. Uma secret de 43 caracteres ocupou 101 caracteres cifrada. O identificador da chave no valor gravado permite ter mais de uma chave ativa no futuro, sem decidir agora como será a troca. (análise)

## 6. Tecnologias, Frameworks e Ferramentas

- **`node:crypto`:** já vem no Node.js e suporta GCM [R15]. Não exige dependência nova.
- **Node.js 20:** é a versão mínima em `package.json` e chegou ao fim de vida em 30/04/2026. O 22 vai até 30/04/2027 e o 24 até 30/04/2028 [R30].
- **MySQL 8.0:** é a imagem em `docker-compose.yml` e chegou ao fim de vida em abril de 2026, na versão 8.0.46. A Oracle orienta migrar para o 8.4 LTS ou para uma versão Innovation [R29].
- **Criptografia do InnoDB:** usa uma chave mestra e chaves por tablespace, com ECB para cifrar a chave do tablespace e CBC para os dados. Redo log e undo log exigem ligar `innodb_redo_log_encrypt` e `innodb_undo_log_encrypt` [R2].
- **Keyring do MySQL:** na edição Community, o disponível é em arquivo local (`component_keyring_file`). AWS KMS, HashiCorp Vault, KMIP e OCI ficam na Enterprise [R3].
- **`AES_ENCRYPT()` e `AES_DECRYPT()`:** usam `aes-128-ecb` por padrão. As alternativas são CBC, CFB1, CFB8, CFB128 e OFB. Com dado ou chave inválidos, a decifragem pode devolver lixo em vez de `NULL` [R6]. Para a OWASP, ECB só cabe em circunstâncias muito específicas [R1].
- **AWS KMS:** serviu de exemplo de serviço gerenciado porque a hospedagem não está definida. Não é uma sugestão de provedor. (análise)

## 7. Boas Práticas e Diretrizes Técnicas

**Onde guardar a chave**

- A OWASP prefere serviços de chaves ou cofres. Sem eles, orienta não colocar a chave no código nem no controle de versão, restringir a permissão dos arquivos e evitar variáveis de ambiente, expostas por exemplo em `/proc/self/environ` [R1].
- Para contêineres, a OWASP só recomenda variável de ambiente quando arquivo montado e busca direta no cofre não forem possíveis [R23].
- O systemd entrega credenciais em arquivo restrito ao usuário do serviço, sem repassá-las aos processos filhos, e pode cifrá-las com chave do TPM2 ou do próprio host [R24].
- O Docker Compose monta cada secret como arquivo em `/run/secrets` e libera o acesso serviço por serviço [R25].
- **Posição contrária:** o Twelve-Factor App recomenda guardar configuração, credenciais inclusive, em variáveis de ambiente [R26]. É o que o projeto faz hoje com o `JWT_SECRET` em `src/config/env.ts`.

Em servidor próprio, o arquivo é a melhor opção, com o caminho dele na configuração. A variável de ambiente ainda é melhor que texto puro no banco, porque a chave continua fora dele. (análise)

**Como API e worker acessam a chave** (análise, com os fatos referenciados)

| Cenário | API | Worker |
| --- | --- | --- |
| Serviço de chaves | Credencial própria, só com `kms:Encrypt` | Credencial própria, só com `kms:Decrypt` |
| Chave local | Lê o arquivo na inicialização | Lê o mesmo arquivo na inicialização |

A permissão no KMS é por operação e pode exigir um contexto [R18, R19]. No ECS, a role da tarefa dá credenciais próprias a cada serviço e o CloudTrail registra o uso [R22]. Com chave local não há essa separação: AES é simétrico, e quem cifra também decifra. (análise)

**Mostrar a secret só uma vez ou permitir nova consulta.** Mostrar só na criação permite que a API nunca decifre nada, o que torna possível a separação da tabela acima. Permitir nova consulta é mais cômodo para o cliente, mas dá à API o poder de decifrar todas as secrets. Quem perder a secret pode usar a rotação, já prevista ([09:21] Sofia). (análise)

**O que evitar** (análise)

- Guardar a chave no mesmo backup do banco.
- Reaproveitar o `JWT_SECRET` como chave de criptografia. A OWASP orienta uma só finalidade por chave [R28].
- Usar o resultado de `decipher.update()` antes de `final()`.

## 8. Métricas e Critérios de Avaliação

**Custo do serviço de chaves.** O AWS KMS cobrava, em 22/12/2026, US$ 1 por mês por chave e US$ 0,03 por 10.000 chamadas no exemplo da página, com 20.000 chamadas grátis por mês. A primeira e a segunda rotação somam US$ 1 por mês cada [R20].

O volume de envios não foi informado. Os valores abaixo são simulações com uma chamada por envio, sem cache e com toda a cota grátis disponível (análise):

| Envios por mês | Chamadas | Chave | Total |
| --- | --- | --- | --- |
| 100.000 | US$ 0,24 | US$ 1,00 | US$ 1,24 |
| 10.000.000 | US$ 29,94 | US$ 1,00 | US$ 30,94 |

O custo não parece decidir a escolha. Pesam mais a dependência do serviço em cada envio e a latência, que não foi medida. (análise)

**Critérios para aceitar a implementação** (análise)

- Um dump do banco não contém nenhuma secret legível.
- Copiar o valor cifrado de um webhook para outro faz a decifragem falhar.
- Restaurar o banco e a chave, a partir de backups separados, permite assinar de novo.
- Com serviço de chaves, a credencial da API é recusada ao tentar decifrar.

## 9. Casos de Uso e Aplicações Reais

- **GitHub:** já cifra os dados em repouso e cifra colunas sensíveis como defesa adicional contra leitura ou alteração em acesso indevido ao banco e contra exposição acidental em logs. Usa AES256-GCM, com a chave primária vinda do HashiCorp Vault [R8].
- **Cash App:** cifra na aplicação, com chave de serviço protegida pelo KMS. Quem tem só o banco não decifra os dados [R9].
- **CircleCI:** em dezembro de 2022, os dados levados estavam cifrados em repouso, mas o invasor extraiu as chaves de um processo em execução. A empresa recomendou que os clientes trocassem seus segredos [R10]. É o melhor exemplo do limite de todas as opções deste documento. (análise)

O que provedores de webhook documentam sobre suas secrets é a pergunta 8 do briefing e não foi pesquisado.

## 10. Riscos, Desafios e Limitações

- **Perder a chave:** dados cifrados com chave perdida não voltam, então a chave precisa de backup [R28]. O mesmo vale para a chave mestra do InnoDB [R2]. Aqui, a perda obrigaria todos os clientes a trocar de secret. (análise)
- **Serviço de chaves fora do ar:** o worker não consegue assinar. Essa falha é da plataforma, e contá-la como tentativa gastaria as 5 do cliente ([09:17] Larissa). (análise)
- **Contêiner não é fronteira de segurança:** a AWS avisa que, em EC2, uma tarefa pode alcançar credenciais de outra [R22]. A separação entre API e worker perde força se dividirem a mesma máquina. (análise)
- **Troca de chave possível por registro:** em sistemas com múltiplos clientes e várias chaves por registro, um modo que não se compromete com a chave, caso do GCM, enfraquece o vínculo com o registro [R16]. O risco é baixo aqui, porque as chaves são todas da plataforma e nenhuma é escolhida por cliente. (análise)
- **Limites da pesquisa:** nem todas as páginas longas foram lidas por inteiro. Do manual do mysqldump e da documentação de crypto do Node.js, só as partes usadas aqui. O artigo da InfoQ sobre criptografia na aplicação não abriu e não foi usado.

## 11. Considerações de Segurança, Confiabilidade e Governança

**Contra o que cada opção protege** (análise, a partir dos fatos abaixo da tabela)

| Ameaça | Texto puro com controle de acesso | Disco ou tabela | Funções do MySQL | Aplicação, chave local | Serviço de chaves |
| --- | --- | --- | --- | --- | --- |
| Roubo do disco ou de snapshot | Não | Sim, se a chave não for junto | Sim | Sim | Sim |
| Vazamento de backup lógico (dump) | Não | Não | Sim | Sim, se a chave não for junto | Sim |
| Leitura por SQL injection | Não | Não | Em parte | Sim | Sim |
| Acesso interno, só consulta ao banco | Em parte | Não | Em parte | Sim | Sim |
| Administrador do servidor do banco | Não | Não | Não | Sim, se a chave estiver em outro servidor | Sim |
| Cópia do valor para outro webhook | Não | Não | Não | Sim, com AAD | Sim, com contexto |
| Invasão do worker | Não | Não | Não | Não | Não, mas dá para auditar e revogar |
| Invasão só da API | Não | Não | Não | Não | Em parte, se ela não puder decifrar |

Os fatos por trás da tabela:

- A escolha da camada depende do modelo de ameaças. A criptografia no hardware protege contra roubo físico do servidor, mas não contra um atacante que o comprometeu remotamente [R1].
- O `mysqldump` gera comandos SQL que recriam os objetos e os dados, e exige ao menos o privilégio `SELECT` nas tabelas [R5]. Como o banco decifra para quem consulta, o dump de uma tabela cifrada sai legível. (análise)
- A criptografia do binlog vem desligada por padrão. Mesmo com ela ligada, cópias feitas com `mysqlbinlog` ficam sem criptografia [R4].
- Valores e chaves passados às funções AES do MySQL vão em texto claro ao servidor se a conexão não usar SSL e aparecem nos logs em que forem gravados. O próprio manual sugere cifrar no cliente [R6]. Por isso o "em parte" da tabela. (análise)
- Guardar chaves separadas dos dados impede que quem obtém só um dos dois, por SQL injection por exemplo, decifre o conteúdo [R1].
- Quem explora o próprio serviço, com execução remota de código por exemplo, ainda pode fazê-lo decifrar [R9].

**O que continua aberto em todas as opções** (análise)

- Quem invade o worker assina o que quiser. Um serviço de chaves limita a invasão no tempo e deixa rastro, mas não a impede.
- Quem escreve no banco pode trocar a url do webhook e receber notificações com assinatura válida, sem conhecer a secret.
- O cliente pode vazar a secret do lado dele, como já aconteceu ([09:22] Diego). A resposta para isso é a rotação.

**SQL injection.** A OWASP recomenda consultas parametrizadas, privilégio mínimo por conta e views que limitem a leitura de campos [R11]. O Prisma alerta para o risco ao montar texto com entrada não confiável em `$queryRaw` e em `$queryRawUnsafe` [R12]. O código atual em `src/` não usa consultas cruas.

**Boa prática ou exigência de norma.** Cifrar a secret e separar a chave são boas práticas que valem sem norma nenhuma. Já o keyring em arquivo do MySQL só é um problema formal sob norma: o manual avisa que ele não é solução de conformidade, porque padrões como PCI e FIPS pedem gestão de chaves em cofre ou HSM [R3]. Nenhuma norma foi citada no material do projeto. (análise)

## 12. Tendências e Evolução Futura

A pesquisa não procurou tendências, por ser um documento curto. Os únicos fatos que apontam para frente são os fins de vida do MySQL 8.0 e do Node.js 20, na seção 6.

## 13. Impactos e Relações com o Ecossistema

Impactos no projeto (análise):

- **`src/config/env.ts`:** passa a validar o caminho do arquivo da chave ou o identificador da chave no serviço. A aplicação deve recusar a subir sem a chave.
- **`prisma/schema.prisma`:** a coluna da secret precisa caber o valor cifrado, que é maior que a secret. O resultado do KMS é binário e pode chegar a 6144 bytes [R18], então a coluna depende da opção escolhida.
- **API e worker:** usam o mesmo módulo de criptografia. O worker será outro processo ([09:11] Diego) e precisa receber a chave por conta própria.
- **`DATABASE_URL`:** o worker usará a mesma da API ([09:30] Bruno). Com isso, o banco não distingue os dois processos, e a separação de quem decifra só pode vir da permissão sobre a chave.
- **Operação:** o backup da chave vira uma tarefa nova, separada do backup do banco.

## 14. Decisões e Oportunidades Técnicas (ADRs Candidatos)

Já estão decididos e não são reabertos aqui: HMAC-SHA256, secret por endpoint e rotação com 24 horas ([09:22] Sofia), secret gerada pela plataforma e devolvida na criação ([09:31] Marcos) e guarda na tabela de configuração ([09:21] Bruno). A pesquisa não contraria nenhum deles.

### DR-DEC-01: Como proteger a secret na tabela de configuração?
- **Situação:** só da pesquisa
- **Alternativas:** texto puro com controle de acesso (nenhum trabalho, mas qualquer cópia do banco expõe tudo); criptografia de disco ou tabela (transparente, mas não cobre dump nem consulta); funções do MySQL (sem biblioteca, mas sem autenticação e com a chave passando pelo banco); criptografia na aplicação (o banco nunca vê a secret, mas o time cuida da chave); cofre externo no lugar da tabela (contraria o que foi decidido em [09:21] Bruno)
- **Critérios de escolha:** ameaças que o time quer cobrir, custo de operação e reuso do que já existe ([09:30] Larissa)
- **O que a pesquisa indica:** cifrar na aplicação. O manual do MySQL sugere cifrar no cliente [R6], e GitHub e Cash App cifram na aplicação [R8, R9]. Criptografia de disco entra como camada adicional. (análise)

### DR-DEC-02: Onde fica a chave e qual processo pode decifrar?
- **Situação:** só da pesquisa
- **Alternativas:** serviço gerenciado (auditoria e permissão por processo, com dependência externa e custo); arquivo restrito (sem serviço novo, mas API e worker têm a mesma chave); variável de ambiente (igual ao que o projeto faz hoje, porém mais exposta); Vault próprio (parecido com o serviço gerenciado, com mais infraestrutura para operar)
- **Critérios de escolha:** hospedagem de produção, que ainda não foi definida, e se o time aceita um serviço externo no caminho de cada envio
- **O que a pesquisa indica:** serviço gerenciado se a hospedagem oferecer, com `kms:Encrypt` só para a API e `kms:Decrypt` só para o worker. Sem ele, arquivo entregue pelo systemd [R24] ou pelo Docker Compose [R25]. A OWASP desaconselha variável de ambiente [R1, R23], e o Twelve-Factor a recomenda [R26]. (análise)

### DR-DEC-03: Qual o formato do valor cifrado e a que ele fica preso?
- **Situação:** só da pesquisa
- **Alternativas:** AES-256-GCM sem AAD (mais simples, mas aceita cópia entre registros); AES-256-GCM com AAD (recusa a cópia, mas exige o mesmo contexto na leitura); contexto de criptografia do KMS (mesmo efeito, só na opção com serviço de chaves)
- **Critérios de escolha:** resistência a quem escreve no banco e facilidade de trocar a chave depois
- **O que a pesquisa indica:** prender ao id do webhook e ao customer_id [R16, R19] e gravar versão do formato e identificador da chave junto do valor. Mudar isso com secrets já gravadas obriga a cifrar tudo de novo. (análise)

### DR-DEC-04: A secret pode ser consultada depois da criação?
- **Situação:** só da pesquisa
- **Alternativas:** mostrar só na criação e na rotação (a API não precisa decifrar, mas quem perder a secret tem que rotacionar); permitir nova consulta (mais cômodo, mas a API passa a decifrar qualquer secret)
- **Critérios de escolha:** quanto a API deve poder ler se for invadida e o atrito aceitável para o cliente
- **O que a pesquisa indica:** mostrar só uma vez, porque isso viabiliza a separação de permissões da DR-DEC-02. A prática de outros provedores não foi pesquisada. (análise)

## 15. Próximos Passos e Aplicação Prática

Ordem sugerida (análise):

1. Descobrir a hospedagem de produção. É o que mais muda a DR-DEC-02.
2. Levar as quatro decisões para a Sofia, que pediu para revisar a geração de secret ([09:46] Sofia).
3. Registrar as decisões aprovadas em um ADR.
4. Planejar a saída do MySQL 8.0 e do Node.js 20, que não são mais mantidos.

Perguntas do briefing que ficaram fora:

- 3: derivar as secrets de uma chave mestra em vez de guardá-las.
- 6: trocar a chave de criptografia sem parar os envios.
- 7: modelar a secret atual e a anterior e apagar a anterior de fato.
- 8: o que os provedores de webhook documentam.
- 9: latência, cache e custo de cifrar com Prisma 5.22 e Node.js 20.
- 10: evitar vazamento por logs, erros e respostas.

A 6 e a 7 são as que mais fazem falta antes da implementação, porque afetam o formato gravado e o modelo de dados. (análise)

## 16. Referências e Leituras Recomendadas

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

### Fontes do projeto

- `TRANSCRICAO.md`
- `src/config/env.ts`
- `src/modules/users/user.service.ts`
- `prisma/schema.prisma`
- `package.json`
- `docker-compose.yml`
