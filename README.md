# Da Reunião ao Documento: design docs dos webhooks de pedidos

Entrega do desafio "Design Docs com IA", do MBA da Full Cycle. O enunciado está em [DESAFIO.md](DESAFIO.md), uma cópia sem alterações do README do repositório base.

## Sobre o desafio

Uma empresa tem um sistema de gestão de pedidos (OMS) em produção e decidiu, em uma reunião, avisar os clientes por webhook sempre que o status de um pedido mudar. A reunião definiu a arquitetura, mas só sobrou a transcrição. A tarefa é transformar essa conversa e o código existente em um pacote de documentos que permita à equipe começar a construir: PRD, RFC, FDD, ADRs e um Tracker que mostra de onde veio cada item.

A dificuldade não está em gerar texto, e sim em não inventar. A transcrição tem ideias descartadas, falas corrigidas logo depois e números que não fecham entre si, e algumas afirmações sobre o código não se confirmam quando ele é lido. O código da aplicação e a transcrição não foram alterados.

## Ferramentas de IA utilizadas

| Ferramenta | Papel |
| --- | --- |
| **Claude Code** (modelo Claude Opus 5.6) | Ferramenta principal. Leu o código e a transcrição, escreveu os documentos e os verificadores, e abriu os PRs depois da minha aprovação |
| **Skills próprias** (`create-prd`, `create-adr`, `create-fdd`, `create-rfc` e `deep-research`) | Instruções reutilizáveis para gerar cada documento, em `.claude/skills/`. Quatro nasceram de materiais do curso. Para o RFC não havia prompt, e a skill parte das seções do enunciado, com ideias de modelos públicos. Cada uma traz um script que confere o resultado |
| **Subagentes do Claude Code** | Revisores independentes, que recebem as fontes e os critérios, mas não a conversa em que o documento foi escrito. Também rodaram os testes das skills |
| **`skill-creator`** (Anthropic) | Criação e teste das skills, comparando o resultado com e sem cada uma |
| **`grill-with-docs`** (Matt Pocock) | Entrevista para resolver as ambiguidades da reunião e montar o glossário. Está instalada na minha máquina, não neste repositório |

## Workflow adotado

Meu papel foi definir as etapas e as regras de trabalho, questionar o resultado e aprovar cada entrega. O da IA foi ler, propor, escrever e conferir.

1. **Preparar as skills.** Passei à IA os materiais do curso, e ela os transformou em skills e testou cada uma, em cenários com e sem a skill. Foi uma execução por cenário em cada rodada de testes, com notas dadas pela própria IA. Dos testes da `deep-research` saíram três pesquisas técnicas, aproveitadas em [docs/research/](docs/research/).
2. **Entender o problema.** Li a transcrição em blocos, com a IA explicando cada um, antes de gerar os documentos da entrega.
3. **Levantar o código atual.** Um [levantamento](docs/research/estado-atual-do-codigo/deep-research.md) comparou as falas da reunião com o que o código faz.
4. **Resolver ambiguidades.** Em uma [entrevista](docs/research/entrevista-de-ambiguidades.md) de quatro rodadas, a IA fez 33 perguntas, cada uma com uma recomendação. O registro separa o que a equipe decidiu, o que é interpretação e o que é proposta. Dela saiu também o [glossário](GLOSSARY.md).
5. **Escrever.** ADRs, RFC, FDD e PRD, na ordem sugerida pelo enunciado. O Tracker cresceu junto com cada documento e foi conferido inteiro no fim.
6. **Documentar o processo.** Este README.
7. **Revisar tudo no fim.** Pedi uma revisão final com cinco subagentes ao mesmo tempo, cada um com um foco: critérios do enunciado, transcrição, código, coerência entre os documentos e desenho técnico.

O ciclo de cada documento ficou assim, já com a revisão independente que entrou durante os ADRs. O Tracker não teve skill própria.

```text
issue com critérios
  -> geração com a skill
  -> verificador automático
  -> revisão por um subagente que não participou da escrita
  -> correções e segunda rodada com o mesmo revisor
  -> minha aprovação
  -> pull request e merge
```

Uma regra valeu para todos: o que não foi dito na reunião nem está no código aparece marcado como "(inferido)", "(proposta)" ou "a confirmar", nunca como decisão da equipe.

## Prompts customizados

Os três primeiros foram escritos pela IA. Os dois primeiros partem do material do curso, e o terceiro, do meu pedido de uma revisão fora da conversa. As skills têm as instruções em inglês e geram os documentos em português. As duas primeiras citações são trechos literais delas. O terceiro é um resumo do pedido usado na revisão do FDD. O quarto traz pedidos meus, como os escrevi.

### 1. Separar o que entra do que não entra

Trecho de [`create-prd`](.claude/skills/create-prd/SKILL.md), adaptado do prompt de PRD do curso. O original é uma entrevista. A adaptação trata a transcrição como fonte e classifica cada fala antes de escrever.

> Go through the transcript in order and classify each point, noting `[hh:mm] Name`:
>
> | Class | What to do |
> | --- | --- |
> | Decided | Becomes a requirement, decision or constraint |
> | Rejected or postponed | Goes under "Fora de escopo", with the reason |
> | Open | Does not become a requirement. Mention it as undecided if it matters to the product |
> | Suggestion nobody answered | Treat as open |
>
> Watch for these, which cause the most common mistakes:
>
> - **The last word wins.** Someone proposes something and another person corrects it right after. Record the final version, and use the statement that settled it as the origin.
> - **The closing recap is not complete.** Requirements stated midway and details agreed after the goodbyes also count.
> - **Check the numbers.** If two values given in the meeting don't add up, point out the ambiguity to the user.
> - **Claims about the code can be wrong.** If the code contradicts what was said, record what the code shows and tell the user.

### 2. Mostrar de onde vem cada coisa

Trecho de [`create-fdd`](.claude/skills/create-fdd/SKILL.md). Uma reunião nunca define tudo o que a implementação precisa, e esta regra impede que uma escolha da IA pareça decisão da equipe.

> A meeting never settles everything an implementation needs. Status codes, metric names and column types will be missing, and a document without them can't be built from. But if your choice looks like a team decision, nobody reviews it. So every item is one of these:
>
> | Origin | How to write it |
> | --- | --- |
> | Said in the meeting | Plain text. The tracker points to the statement that settled it |
> | Found in the code | Plain text. Cite the file |
> | Your deduction about facts (a risk, a consequence) | Mark "(inferido)" |
> | Your design choice, filling a gap | Mark "(proposta)" |
> | A gap you shouldn't fill | A question under "Pontos em aberto", with your recommendation |

### 3. Revisar sem confirmar o próprio texto

```text
Você é um revisor independente. Revise um documento técnico que não foi escrito
por você. É uma tarefa SÓ DE LEITURA: não edite nada no repositório.

Fontes da verdade, em ordem: TRANSCRICAO.md (leia inteira, inclusive as falas
depois do resumo final) e o código em src/, prisma/, tests/ e package.json.

Confira, abrindo a fonte em cada caso:
1. Fidelidade: algo contradiz a transcrição ou o código? Algo é apresentado como
   decisão da equipe sem ter sido dito?
2. Afirmações sobre o código: são verdadeiras? Os arquivos existem?
3. Técnica: siga cada fluxo passo a passo procurando furos, corridas, estados sem
   saída e contradições. Faça as contas (tempos, lotes, vagas, tentativas).
4. Tracker: em cada linha, a fala ou o arquivo citado sustenta mesmo o item?
   Faça todas, não por amostra.

Não confie no que o documento diz sobre si mesmo. Relate só o que você confirmou,
com a evidência (fala com horário e nome, ou arquivo e linha) e a correção
sugerida. O que for dúvida, diga que é dúvida.
```

### 4. Conduzir e questionar

O primeiro abriu a entrevista de ambiguidades. Os outros três mudaram o resultado, como mostra a próxima seção.

```text
/grill-with-docs leia os arquivos @README.md , @TRANSCRICAO.md e
@docs/research/estado-atual-do-codigo/deep-research.md

A revisão deve ser feita por um sub-agente fora da conversa atual. Foi feita assim?

Todos os critérios da issue foram atendidos?

Quero sim a revisão final, mas feita por 5 subagentes para garantir melhor revisão.
```

## Iterações e ajustes

Cada documento passou por uma geração e pelo menos duas rodadas de revisão independente:

| Documento | Achados na 1ª rodada | Achados na 2ª rodada |
| --- | --- | --- |
| ADRs | 27 | 5 |
| RFC | 15 | 5 |
| FDD | 24, um deles grave | 8 |
| PRD | 15 | 5 |
| Tracker | 11 | 3 |
| README | 13, um deles grave | 3 |

Os ADRs tiveram ainda uma terceira revisão, com 6 achados, depois do ajuste descrito no item 3. Os momentos que mais mudaram o resultado:

1. **"5 tentativas" que não fechavam.** Larissa fala em "total 5 tentativas", mas os cinco intervalos citados pelo Diego só somam as "quase 15 horas" dele com 6 chamadas. Adotamos 1 tentativa e até 5 retentativas. O primeiro rascunho do ADR-003 escondia a fala contrária, e o revisor apontou. Hoje a dúvida está registrada no ADR-003, no RFC, no FDD, no PRD e no glossário, para a equipe confirmar.
2. **A IA revisando a si mesma.** Nos ADRs, a primeira revisão foi feita na mesma conversa que escreveu o texto. Perguntei se tinha sido assim e pedi um subagente de fora. Ele achou 27 pontos que tinham passado. Virou regra para todos os documentos.
3. **Critério não conferido.** Depois do merge dos ADRs, perguntei se todos os critérios da issue tinham sido atendidos. Um não tinha: o ADR-006 só trazia uma alternativa deduzida pela IA. A real estava na fala do Bruno às 09:41. Ela entrou em um novo PR, que também transformou o Status em seção nos sete ADRs, como o enunciado pede.
4. **Um erro grave no FDD.** No primeiro desenho do worker, o processo que envia os avisos aos clientes, duas entregas do mesmo pedido podiam sair juntas ou trocadas, o que quebra a ordem prometida na reunião. O revisor mostrou o problema com uma simulação, e a busca das entregas foi redesenhada.
5. **Correções que criaram defeitos.** As correções do FDD trouxeram dois problemas novos: dois pedidos de rotação ao mesmo tempo podiam derrubar a secret em uso, e cada cliente parado com muitas pendências somava 2 segundos de atraso aos demais. A segunda rodada achou os dois.
6. **Limite errado no RFC.** A primeira versão da skill supunha que 4 páginas eram cerca de 2.000 palavras. Os testes saíram com 6 páginas. O limite caiu para 1.300 palavras, medido em PDF, e passou a reprovar na verificação.
7. **O que o código mostrou.** Na reunião, Bruno disse que o middleware de erro serviria "sem precisar mudar nada". Ao rodar uma cópia da aplicação, um valor duplicado no banco respondeu 500 em vez de 409, o que só afeta os webhooks se as tabelas deles tiverem valor único. O mesmo levantamento mostrou que três mudanças simultâneas do mesmo pedido são todas aceitas. Os dois casos entraram nos documentos como riscos.
8. **O que a revisão final achou.** Os cinco revisores trouxeram 78 achados, com repetições entre eles. Os três graves tratavam de dois assuntos. O primeiro: qualquer pessoa cria um usuário sem login, e a regra provisória do RFC para o cadastro de webhooks não barrava isso. Três revisores chegaram a ele sem ver o trabalho dos outros. O segundo: vários contratos do FDD não mostravam um exemplo de requisição. A revisão também mudou o desenho: um worker que cai em ciclo não gasta mais as 6 tentativas em 3 minutos, e um endereço cujo DNS não responde não para as outras entregas. Dois revisores releram as correções e acharam mais 18 pontos, nenhum grave. Dois deles eram defeitos criados pelas próprias correções, no cancelamento e na recuperação das entregas.

### Limites

- As propostas foram escritas pela IA. A equipe da reunião não as confirmou.
- Os ajustes feitos depois da releitura final não passaram por outro revisor. São curtos, e a busca do worker foi a única parte simulada.
- Nenhum código dos webhooks foi escrito. Só dois trechos do desenho foram testados com MySQL, isolados: a rotação simultânea da secret e o cancelamento de muitas entregas.
- Este README também foi escrito com a IA, a partir do histórico da conversa e dos PRs.

## Como navegar a entrega

Ordem sugerida de leitura:

| # | Arquivo | O que responde |
| --- | --- | --- |
| 1 | [docs/PRD.md](docs/PRD.md) | Por que a feature existe e o que ela precisa fazer |
| 2 | [docs/RFC.md](docs/RFC.md) | Como pretendemos resolver e o que ainda está em aberto |
| 3 | [docs/adrs/](docs/adrs/) | Por que cada decisão foi tomada assim |
| 4 | [docs/FDD.md](docs/FDD.md) | Como construir, com fluxos, contratos e erros |
| 5 | [docs/TRACKER.md](docs/TRACKER.md) | De onde veio cada item |

Os sete ADRs:

1. [ADR-001](docs/adrs/ADR-001-outbox-no-mysql.md): outbox no MySQL, a tabela que guarda os eventos a entregar
2. [ADR-002](docs/adrs/ADR-002-worker-separado-com-polling.md): worker separado, o processo que busca e entrega os eventos
3. [ADR-003](docs/adrs/ADR-003-retry-com-backoff-e-dlq.md): retry com backoff e DLQ
4. [ADR-004](docs/adrs/ADR-004-entrega-at-least-once-com-x-event-id.md): entrega at-least-once, em que um evento pode chegar repetido, com `X-Event-Id`
5. [ADR-005](docs/adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md): HMAC-SHA256 com secret por endpoint
6. [ADR-006](docs/adrs/ADR-006-reuso-dos-padroes-do-projeto.md): reuso dos padrões do projeto
7. [ADR-007](docs/adrs/ADR-007-payload-gravado-pronto-na-outbox.md): payload gravado pronto na outbox

Material de apoio:

- [DESAFIO.md](DESAFIO.md): o enunciado do desafio
- [TRANSCRICAO.md](TRANSCRICAO.md): a reunião, fonte principal de tudo
- [GLOSSARY.md](GLOSSARY.md): os termos usados nos documentos
- [docs/research/](docs/research/): as pesquisas e a entrevista de ambiguidades
- [.claude/skills/](.claude/skills/): as skills, com seus modelos e verificadores

Ficam no repositório, mas não fazem parte da entrega: os casos de teste das skills (`evals/`), `CLAUDE.md`, `docs/agents/`, `.agents/` e `skills-lock.json`, que configuram o ambiente de trabalho.

Para conferir formato, links e origens, rode na raiz do repositório:

```bash
for s in create-adr/scripts/verify_adrs create-rfc/scripts/verify_rfc create-fdd/scripts/verify_fdd create-prd/scripts/verify_prd; do python3 .claude/skills/$s.py; done
```

Os scripts conferem a forma e se as falas e os arquivos citados existem. Ficam de fora 75 das 362 linhas do Tracker, as de consequências, trade-offs e pontos em aberto dos ADRs, que foram conferidas à parte. Se a fala sustenta mesmo o item, só a leitura mostra.
