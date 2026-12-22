# PRD: OMS, webhooks de notificação de pedidos

Versão: 1.0
Data: 2026-12-22
Status: Em revisão
Responsável: Washigton Gonçalves
Revisores: Larissa (Tech Lead), Marcos (Product Manager), Bruno (Engenheiro Pleno, Pedidos), Diego (Engenheiro Sênior, Plataforma), Sofia (Engenheira de Segurança)

"(inferido)" indica dedução a partir das fontes. "(proposta)" indica escolha dos documentos que o time ainda não confirmou. Os termos seguem o [glossário](../GLOSSARY.md). Aqui, **aviso** é o evento como o cliente o recebe.

---

## Resumo e contexto da feature

A plataforma de gestão de pedidos (OMS) vai avisar as empresas clientes quando o status de um pedido delas mudar. O cliente cadastra um webhook, com um endereço e os status que interessam, e recebe um aviso a cada mudança, em vez de consultar a API repetidas vezes.

O pedido veio de três clientes B2B: Atlas Comercial, MaxDistribuição e Nova Cargo. A feature entra na API existente e só envia avisos. Receber avisos dos clientes não faz parte dela.

---

## Problema e motivação

- **PRD-PROB-01:** os clientes consultam `GET /orders` de tempos em tempos para descobrir se algo mudou. Isso deixa a integração lenta e cara para eles. Prioridade alta (inferido).
- **PRD-PROB-02:** a Atlas disse que pode migrar para um concorrente se nada for entregue até o fim do trimestre. Prioridade alta (inferido).

---

## Público-alvo e cenários de uso

**Público-alvo**
- Clientes B2B que integram os próprios sistemas à plataforma, a começar pelos três que pediram.
- Usuários da API, que cadastram e mantêm os webhooks.
- Administradores da plataforma, que tratam as entregas que falharam.

**Cenários de uso**
- Um cliente quer saber só quando o pedido sai e quando chega. Cadastra um webhook para `SHIPPED` e `DELIVERED` e recebe apenas esses avisos.
- O sistema do cliente fica fora do ar por duas horas, em manutenção. Quando volta, recebe os avisos pendentes nas retentativas seguintes.
- O cliente desconfia que um aviso não chegou. Consulta o histórico de entregas e vê o que foi enviado e o que o sistema dele respondeu.
- A secret de um cliente vaza em um log dele. Ele pede uma nova e tem 24 horas para trocar.
- Uma entrega falhou em definitivo. Um administrador pede o reprocessamento depois que o cliente corrige o problema.

---

## Objetivos e métricas de sucesso

| ID | Objetivo | Métrica | Meta |
| --- | --- | --- | --- |
| PRD-OBJ-01 | Avisar rápido | Tempo entre a mudança de status e a primeira tentativa | Menos de 10 segundos |
| PRD-OBJ-02 | Não perder evento | Mudanças de status sem o evento que um webhook ativo pediu | 0 |
| PRD-OBJ-03 | Atender quem pediu | Clientes, entre os três que pediram, com webhook ativo no lugar das consultas repetidas | 3 (inferido) |

A reunião não definiu tolerância para o primeiro objetivo, por exemplo quantos avisos podem passar de 10 segundos. Falta acertar isso com Marcos.

---

## Escopo

### Incluso
- Cadastro, listagem, edição e remoção de webhooks, com escolha dos status.
- Aviso assinado a cada mudança de status pedida.
- Troca da secret com 24 horas de convivência.
- Retentativas automáticas e guarda das falhas definitivas na DLQ.
- Reprocessamento de falhas por um administrador.
- Histórico das entregas de cada webhook.

### Fora de escopo
- **PRD-OUT-01:** e-mail ao cliente quando o webhook dele falha. Adiado, talvez para a próxima fase, depois de medir o impacto.
- **PRD-OUT-02:** painel visual para o cliente. É projeto separado, do time de frontend. Nesta fase, só API.
- **PRD-OUT-03:** limite de chamadas por minuto para cada cliente. Adiado: a equipe vai observar e decidir depois.
- **PRD-OUT-04:** receber webhooks dos clientes. Eles querem receber, não enviar.
- **PRD-OUT-05:** arquivamento das entregas antigas. A ideia de arquivar depois de uns 30 dias ficou para fora desta feature.
- **PRD-OUT-06:** ordem garantida entre pedidos diferentes. Os clientes nunca pediram.

### Ainda sem decisão
Estes pontos podem mudar o produto. As recomendações estão no documento citado em cada um: [RFC](./RFC.md), [FDD](./FDD.md) ou ADR.
- Quem pode cadastrar webhook para qual cliente (RFC-QA-01).
- O que a assinatura cobre e como encerrar na hora uma secret vazada (RFC-QA-02).
- Como evitar avisos duplicados quando o mesmo pedido muda duas vezes ao mesmo tempo (RFC-QA-03).
- Se os avisos seguintes de um pedido esperam por um que falhou (RFC-QA-04).
- Se são 5 ou 6 tentativas ao todo. Com 5, o sistema desiste em 2h36, e não em quase 15 horas (ADR-003-ABERTO-01).
- O que fazer com um webhook que nunca responde (FDD-ABERTO-07).

---

## Requisitos funcionais

### PRD-FR-01: Cadastrar webhook
O usuário cadastra um webhook para um cliente, informando o endereço e os status desejados.

**Fluxo principal**
- O usuário informa o cliente, o endereço e a lista de status.
- O sistema gera a secret e a devolve na resposta do cadastro.

**Fluxos alternativos e exceções**
- Um cliente pode ter mais de um webhook.

**Erros previstos**
- O endereço não usa https: o cadastro é recusado.
- O cliente informado não existe (inferido).

**Prioridade:** alta (inferido)

### PRD-FR-02: Listar webhooks de um cliente
O usuário consulta os webhooks cadastrados para um cliente.

**Fluxo principal**
- O usuário informa o cliente e recebe a lista, sem as secrets (proposta).

**Prioridade:** média (inferido)

### PRD-FR-03: Editar webhook
O usuário altera um webhook existente.

**Fluxo principal**
- O usuário muda o endereço, a lista de status ou o estado ativo (inferido: a reunião citou a edição sem listar os campos).

**Fluxos alternativos e exceções**
- Não foi definido o que acontece com as entregas pendentes de um webhook desativado. O FDD propõe cancelar (FDD-PREM-03).

**Erros previstos**
- O webhook não existe, ou o novo endereço não usa https.

**Prioridade:** média (inferido)

### PRD-FR-04: Remover webhook
O usuário remove um webhook, que deixa de receber avisos.

**Fluxo principal**
- O usuário pede a remoção, e as mudanças futuras não geram mais avisos para ele.

**Fluxos alternativos e exceções**
- Não foi definido o que acontece com as entregas pendentes e com o histórico. O FDD propõe cancelar as pendentes e manter o histórico (FDD-PREM-03).

**Erros previstos**
- O webhook não existe.

**Prioridade:** média (inferido)

### PRD-FR-05: Escolher quais status geram aviso
Cada webhook recebe só as mudanças para os status da sua lista.

**Fluxo principal**
- O pedido muda para um status da lista, e o aviso é gerado.

**Fluxos alternativos e exceções**
- Nenhum webhook do cliente pediu o status: nada é gerado.
- A criação de um pedido não gera aviso, porque não é uma mudança de status (inferido).

**Prioridade:** alta (inferido)

### PRD-FR-06: Avisar a mudança de status
O sistema envia ao cliente os dados da mudança, sem que ele precise consultar.

**Fluxo principal**
- O aviso traz o pedido, o cliente, o status anterior, o novo, o horário e dados básicos, como o valor total.
- Os dados são os do momento da mudança, mesmo que o pedido mude depois.

**Fluxos alternativos e exceções**
- Os itens do pedido não vão no aviso. Quem precisa deles consulta o pedido na API.
- O cliente tem mais de um webhook: o aviso informa qual cadastro o recebeu.

**Prioridade:** alta (inferido)

### PRD-FR-07: Confirmar a origem do aviso
O cliente consegue verificar que o aviso veio da plataforma e que ninguém o alterou.

**Fluxo principal**
- Cada aviso leva uma assinatura feita com a secret do webhook.
- O cliente refaz a conta com a mesma secret e compara.

**Prioridade:** alta (inferido)

### PRD-FR-08: Trocar a secret
O usuário pede uma secret nova pela API, sem interromper a integração do cliente. É a rotação da secret.

**Fluxo principal**
- O sistema devolve a secret nova, e a antiga continua válida por 24 horas.
- Depois das 24 horas, só a nova vale.
- Se a antiga vazou, o cliente pode deixar de aceitá-la na hora, porque os avisos já saem assinados também com a nova (proposta).

**Fluxos alternativos e exceções**
- Não foi definido o que acontece com um segundo pedido de troca dentro das 24 horas. O FDD propõe recusar (FDD-PREM-18).

**Prioridade:** alta (inferido)

### PRD-FR-09: Reconhecer avisos repetidos
O cliente consegue identificar que já recebeu um evento, porque o mesmo aviso pode chegar mais de uma vez.

**Fluxo principal**
- Cada evento tem um identificador único, igual em todas as tentativas.
- O cliente descarta o que já processou.

**Fluxos alternativos e exceções**
- Não foi definido como fica o identificador quando o cliente tem dois webhooks para o mesmo status. O FDD propõe usar o mesmo nos dois e descartar repetições por webhook (FDD-PREM-01).

**Prioridade:** alta (inferido)

### PRD-FR-10: Tentar de novo quando o cliente falha
O sistema repete a entrega automaticamente, com intervalos cada vez maiores.

**Fluxo principal**
- O cliente está fora do ar, não responde a tempo ou não responde com sucesso. A última condição é (proposta, FDD-PREM-05).
- O sistema tenta de novo depois de 1 minuto, 5 minutos, 30 minutos, 2 horas e 12 horas.

**Fluxos alternativos e exceções**
- A reunião fechou "5 tentativas". Os documentos leem isso como 1 tentativa e até 5 retentativas. Falta confirmar, e a conta está no [ADR-003](./adrs/ADR-003-retry-com-backoff-e-dlq.md).

**Prioridade:** alta (inferido)

### PRD-FR-11: Guardar as falhas definitivas
Esgotadas as tentativas, a entrega vai para a DLQ, com o conteúdo, o motivo e o horário.

**Fluxo principal**
- A última tentativa falha, e o sistema guarda a entrega para análise e reprocessamento.

**Prioridade:** alta (inferido)

### PRD-FR-12: Reprocessar uma falha definitiva
Um administrador pede que uma entrega da DLQ volte a ser tentada.

**Fluxo principal**
- O administrador escolhe a entrega, e ela volta a ficar pendente.
- O sistema registra quem pediu.

**Fluxos alternativos e exceções**
- A reunião não disse como o administrador encontra a entrega. O FDD propõe uma listagem da DLQ (FDD-PREM-09).

**Erros previstos**
- Quem pede não é administrador.

**Prioridade:** média (inferido)

### PRD-FR-13: Consultar o histórico de entregas
O usuário vê as últimas 100 entregas de um webhook.

**Fluxo principal**
- Cada entrega mostra sucesso ou falha, o conteúdo enviado, a resposta e o tempo de resposta do cliente.

**Erros previstos**
- O webhook não existe.

**Prioridade:** média (inferido)

---

## Requisitos não funcionais

**Performance**
- **PRD-NFR-01:** a primeira tentativa sai em menos de 10 segundos depois da mudança de status.
- **PRD-NFR-02:** o cliente tem 10 segundos para responder. Depois disso, a tentativa conta como falha.
- **PRD-NFR-03:** o conteúdo do aviso tem no máximo 64 KB. Acima disso, não é enviado e gera erro. Não foi definido se a mudança de status falha junto. O FDD propõe que não, com a entrega indo para a DLQ (FDD-PREM-08).

**Disponibilidade**
- **PRD-NFR-04:** reiniciar a API não interrompe as entregas.
- Percentual de disponibilidade: não definido na reunião.

**Segurança e autorização**
- **PRD-NFR-05:** só endereços https são aceitos.
- **PRD-NFR-06:** cada webhook tem a própria secret. Não existe secret única da plataforma.
- **PRD-NFR-07:** gerenciar webhooks exige usuário autenticado, de qualquer papel por enquanto. Reprocessar exige o papel `ADMIN`.

**Confiabilidade e integridade de dados**
- **PRD-NFR-08:** a mudança de status e o registro do evento acontecem juntos ou não acontecem. Um cliente lento ou fora do ar nunca impede a mudança.
- **PRD-NFR-09:** todo evento é entregue pelo menos uma vez ou termina na DLQ. A exceção é a entrega cancelada porque o webhook foi desativado ou removido (proposta, FDD-PREM-03). Pode haver repetição.
- **PRD-NFR-10:** os avisos de um mesmo pedido seguem a ordem das mudanças. Isso vale enquanto houver um só processo de entrega e nenhuma falha. A condição da falha é (proposta, RFC-QA-04).

**Observabilidade**
- **PRD-NFR-11:** todo reprocessamento registra quem o pediu, para auditoria.
- Métricas e alertas: não definidos na reunião. O FDD propõe como medir o PRD-OBJ-01 em produção. O PRD-OBJ-02 é conferido pelos testes (PRD-AC-14), e o PRD-OBJ-03, pela listagem de webhooks dos três clientes (proposta).

**Compatibilidade**
- **PRD-NFR-12:** a feature usa o banco de dados e os padrões que o projeto já tem, sem infraestrutura nova.

---

## Arquitetura e abordagem

Quando o status muda, a plataforma grava o evento no banco, junto com a mudança. Um processo separado da API lê as entregas pendentes, chama o endereço do cliente e cuida das novas tentativas. As falhas definitivas ficam guardadas para um administrador.

A proposta está no [RFC](./RFC.md), e o detalhe de construção, no [FDD](./FDD.md).

---

## Decisões e trade-offs principais

### PRD-DEC-01: Registrar o evento no banco atual, junto com a mudança de status
- **Justificativa:** nenhuma mudança fica sem evento, e um time pequeno não precisa operar outra ferramenta
- **Trade-off:** o aviso não sai na mesma hora, e a tabela de eventos cresce (inferido)
- **Registro:** [ADR-001](./adrs/ADR-001-outbox-no-mysql.md)

### PRD-DEC-02: Entregar por um processo separado, que verifica pendências a cada 2 segundos
- **Justificativa:** um reinício da API não para as entregas, e 2 segundos cabem na meta de 10
- **Trade-off:** mais um processo para operar (inferido), e a ordem dos avisos depende de haver só um
- **Registro:** [ADR-002](./adrs/ADR-002-worker-separado-com-polling.md)

### PRD-DEC-03: Desistir depois de quase 15 horas e guardar a falha
- **Justificativa:** o prazo segue a leitura de PRD-FR-10, a confirmar. Cobre paradas longas do cliente sem deixar entregas pendentes para sempre
- **Trade-off:** depois disso, só um administrador recupera a entrega
- **Registro:** [ADR-003](./adrs/ADR-003-retry-com-backoff-e-dlq.md)

### PRD-DEC-04: Aceitar avisos repetidos em vez de arriscar perder um
- **Justificativa:** garantir uma única entrega exigiria coordenação dos dois lados e seria muito mais complexo
- **Trade-off:** o cliente precisa descartar as repetições
- **Registro:** [ADR-004](./adrs/ADR-004-entrega-at-least-once-com-x-event-id.md)

### PRD-DEC-05: Assinar cada aviso com uma secret por webhook
- **Justificativa:** o cliente confirma a origem com um padrão de mercado, e um vazamento não atinge os outros
- **Trade-off:** depois da troca, uma secret vazada pode valer por mais 24 horas (inferido)
- **Registro:** [ADR-005](./adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md)

### PRD-DEC-06: Seguir os padrões que o projeto já usa
- **Justificativa:** a feature fica igual aos outros módulos, sem ferramenta nova
- **Trade-off:** herda também os defeitos atuais, tratados em PRD-DEP-06 (inferido)
- **Registro:** [ADR-006](./adrs/ADR-006-reuso-dos-padroes-do-projeto.md)

### PRD-DEC-07: Enviar os dados como estavam na hora da mudança
- **Justificativa:** o aviso continua correto mesmo se o pedido mudar antes da entrega
- **Trade-off:** um aviso atrasado pode não mostrar a situação atual do pedido (inferido)
- **Registro:** [ADR-007](./adrs/ADR-007-payload-gravado-pronto-na-outbox.md)

---

## Dependências

- **PRD-DEP-01 (organizacional):** Sofia revisa o código de segurança antes do lançamento, com pelo menos dois dias úteis reservados.
- **PRD-DEP-02 (organizacional):** Marcos documenta no portal do desenvolvedor como integrar pela API e como descartar repetições. Falta definir por quanto tempo o cliente guarda os identificadores recebidos (ADR-004-ABERTO-01).
- **PRD-DEP-03 (organizacional):** Larissa, Bruno e Diego revisam o desenho antes de começar a codar.
- **PRD-DEP-04 (externa):** cada cliente expõe um endereço https, confere a assinatura e descarta repetições.
- **PRD-DEP-05 (técnica):** a mudança de status dos pedidos passa a registrar o evento, em `src/modules/orders/order.service.ts`.
- **PRD-DEP-06 (técnica):** três defeitos do código atual derrubam garantias desta feature. Mudanças simultâneas do mesmo pedido são todas aceitas, o log não esconde a secret e qualquer pessoa consegue se cadastrar como `ADMIN`. Pode haver contas criadas assim, que também precisam de revisão. A reunião não tratou deles. Corrigir os três antes do lançamento é (proposta, FDD-DEP-05 a FDD-DEP-07).

---

## Riscos e mitigação

Probabilidade e impacto são (inferido) em todos os itens, porque a reunião não os estimou.

### PRD-RISK-01: Um cliente recebe avisos dos pedidos de outra empresa
- **Probabilidade:** alta. O sistema não liga usuário a cliente (`prisma/schema.prisma`), e qualquer pessoa cria um usuário sem login (`src/modules/auth/auth.routes.ts`)
- **Impacto:** alto, por vazar dados comerciais
- **Mitigação:**
  - Decidir quem cadastra para qual cliente antes de abrir a API aos clientes (proposta, RFC-QA-01)
  - Até lá, só administradores gerenciam webhooks. Isso muda o que a reunião aceitou por enquanto, então Sofia precisa confirmar. Só funciona com o cadastro de `ADMIN` corrigido (proposta, PRD-DEP-06)
- **Plano de contingência:** desativar o webhook e usar o histórico para saber o que foi enviado (proposta)

### PRD-RISK-02: Clientes que não respondem atrasam os avisos dos outros
- **Probabilidade:** alta
- **Impacto:** alto, porque os demais clientes perdem a meta de 10 segundos
- **Mitigação:**
  - Desistir de cada tentativa depois de 10 segundos
  - Não deixar um cliente parado ocupar todas as entregas (proposta, FDD-RES-04)
- **Plano de contingência:** desativar o webhook parado (proposta)

### PRD-RISK-03: O prazo da Atlas não é cumprido
- **Probabilidade:** média. Marcos citou dois prazos da Atlas: o fim do trimestre e o fim de novembro. A transcrição não traz a data da reunião, então não dá para saber quanto tempo resta. Larissa disse "eu chuto três sprints", já com a revisão da Sofia. A conta não inclui as correções e propostas dos documentos
- **Impacto:** alto, porque a Atlas falou em migrar para um concorrente
- **Mitigação:**
  - Refazer a estimativa com o FDD em mãos (proposta)
  - Avisar Marcos de que a estimativa pode mudar, porque ele ficou de confirmar o prazo com a Atlas (proposta)
  - Agendar desde já a revisão da Sofia
- **Plano de contingência:** entregar primeiro o cadastro e os avisos assinados, e deixar o histórico para depois (proposta)

### PRD-RISK-04: Uma proteção existente falha e expõe a secret ou o reprocessamento
- **Probabilidade:** alta sem o PRD-DEP-06
- **Impacto:** alto, porque permite forjar avisos ou repetir entregas
- **Mitigação:**
  - Corrigir o log e o cadastro de usuário e revisar os administradores existentes antes do lançamento (proposta)
- **Plano de contingência:** trocar as secrets expostas e bloquear as rotas de administração. O cliente deixa de aceitar a secret exposta na hora, sem esperar as 24 horas (proposta)

### PRD-RISK-05: Mudanças simultâneas geram avisos que o cliente não reconhece como repetidos
- **Probabilidade:** média
- **Impacto:** alto, porque cada aviso teria um identificador diferente
- **Mitigação:**
  - Corrigir a mudança de status antes do lançamento (proposta, PRD-DEP-06)
- **Plano de contingência:** orientar o cliente a comparar pedido e status (proposta)

### PRD-RISK-06: O cliente não descarta repetições e processa a mesma mudança duas vezes
- **Probabilidade:** média
- **Impacto:** médio, com erro no sistema do cliente
- **Mitigação:**
  - Destacar esse ponto no portal do desenvolvedor
- **Plano de contingência:** não definido na reunião

### PRD-RISK-07: O webhook de um cliente para de funcionar e ele não fica sabendo
- **Probabilidade:** média, porque o e-mail ao cliente ficou de fora
- **Impacto:** médio. O cliente perde avisos até consultar o histórico
- **Mitigação:**
  - Explicar no portal como acompanhar o histórico (proposta)
- **Plano de contingência:** a equipe avisa o cliente ao ver itens dele na DLQ (proposta)

### PRD-RISK-08: Um webhook aponta para um endereço da rede interna
- **Probabilidade:** média, porque a única exigência é https
- **Impacto:** alto, porque a resposta de um sistema interno apareceria no histórico
- **Mitigação:**
  - Recusar endereços internos em cada entrega (proposta, FDD-PREM-15)
- **Plano de contingência:** desativar o webhook (proposta)

---

## Critérios de aceitação

- [ ] **PRD-AC-01:** cadastrar um webhook com endereço https devolve a secret, e com endereço http é recusado (cobre PRD-FR-01 e PRD-NFR-05).
- [ ] **PRD-AC-02:** a listagem mostra só os webhooks do cliente informado, sem nenhuma secret (cobre PRD-FR-02. Esconder a secret é proposta).
- [ ] **PRD-AC-03:** depois de editar o webhook, as mudanças seguintes respeitam a lista de status e o endereço novos. Com ele desativado, as mudanças seguintes não geram avisos. Um endereço novo sem https é recusado (cobre PRD-FR-03).
- [ ] **PRD-AC-04:** depois da remoção, uma mudança de status não gera aviso para aquele webhook (cobre PRD-FR-04).
- [ ] **PRD-AC-05:** um webhook para `SHIPPED` e `DELIVERED` não recebe aviso de `PAID` (cobre PRD-FR-05).
- [ ] **PRD-AC-06:** sem entregas acumuladas para aquele webhook, a primeira tentativa sai em menos de 10 segundos, mesmo com quatro outros webhooks que nunca respondem (cobre PRD-FR-06 e PRD-NFR-01. O número quatro é proposta e segue os limites do FDD).
- [ ] **PRD-AC-07:** o aviso mostra o status anterior, o novo e os dados do momento da mudança, mesmo se o pedido mudar antes da entrega. Informa qual cadastro o recebeu e não traz os itens (cobre PRD-FR-06).
- [ ] **PRD-AC-08:** a assinatura confere com a secret do webhook e deixa de conferir se o conteúdo for alterado (cobre PRD-FR-07).
- [ ] **PRD-AC-09:** nas 24 horas depois da troca, o cliente valida os avisos com a secret nova ou com a antiga. Depois, só com a nova (cobre PRD-FR-08).
- [ ] **PRD-AC-10:** duas tentativas do mesmo evento chegam com o mesmo identificador (cobre PRD-FR-09).
- [ ] **PRD-AC-11:** um cliente que sempre falha recebe as retentativas nos cinco intervalos definidos, e depois a entrega está na DLQ com conteúdo, motivo e horário (cobre PRD-FR-10 e PRD-FR-11).
- [ ] **PRD-AC-12:** um administrador reprocessa a entrega e fica registrado. Um usuário sem o papel `ADMIN` é recusado. Sem autenticação, nem o cadastro de webhook é aceito (cobre PRD-FR-12, PRD-NFR-07 e PRD-NFR-11).
- [ ] **PRD-AC-13:** o histórico mostra no máximo 100 entregas, com resultado, conteúdo, resposta e tempo de resposta (cobre PRD-FR-13).
- [ ] **PRD-AC-14:** se o registro do evento falhar, o status do pedido não muda. Se o cliente estiver fora do ar, o status muda normalmente (cobre PRD-NFR-08).
- [ ] **PRD-AC-15:** um cliente que não responde em 10 segundos gera uma tentativa com falha, e o sistema tenta de novo (cobre PRD-NFR-02).
- [ ] **PRD-AC-16:** um conteúdo acima de 64 KB não é enviado e fica registrado como erro (cobre PRD-NFR-03).
- [ ] **PRD-AC-17:** reiniciar a API durante uma entrega não a interrompe (cobre PRD-NFR-04).

---

## Estratégia de testes e validação

**Tipos de teste obrigatórios**
- **PRD-TEST-01:** testes de ponta a ponta, da mudança de status à chegada do aviso, previstos na estimativa.
- **PRD-TEST-02:** testes de integração da API com Vitest e Supertest, como em `tests/orders.test.ts` (inferido).
- **PRD-TEST-03:** testes de falha do cliente: fora do ar, com erro e sem resposta (inferido).
- **PRD-TEST-04:** testes de mudanças simultâneas do mesmo pedido (inferido).

**Estratégia de validação**
- **PRD-TEST-05:** Sofia revisa a assinatura e a geração da secret antes do lançamento.
- Os três clientes que pediram a feature integram e confirmam que recebem os avisos (proposta).
- Depois do lançamento, a equipe acompanha o PRD-OBJ-01, o PRD-OBJ-03 e o volume de chamadas por webhook, para decidir sobre o limite por minuto (proposta).
