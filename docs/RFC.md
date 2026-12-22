# RFC: Webhooks de notificação de pedidos

## Metadados

| Campo | Valor |
| --- | --- |
| **Autor** | Washigton Gonçalves |
| **Status** | Em revisão |
| **Data** | 22/12/2026 |
| **Revisores** | Larissa (Tech Lead), Marcos (Product Manager), Bruno (Engenheiro Pleno, Pedidos), Diego (Engenheiro Sênior, Plataforma), Sofia (Engenheira de Segurança) |

## Resumo executivo (TL;DR)

Três clientes querem saber em menos de 10 segundos que o status de um pedido mudou. Propomos gravar cada evento em uma tabela de outbox no MySQL, na mesma transação que muda o status. Um worker separado da API lê essa tabela e chama o cliente por HTTPS, com assinatura, retentativas e uma DLQ para as falhas definitivas. Em troca, o cliente pode receber um evento repetido e precisa descartá-lo.

**O que pedimos na revisão:**

- **Sofia:** quem cadastra para qual cliente, com Marcos (RFC-QA-01), e o que a assinatura cobre (RFC-QA-02).
- **Bruno:** mudanças simultâneas do mesmo pedido (RFC-QA-03).
- **Diego:** ordem nas retentativas (RFC-QA-04), limite por minuto, com Marcos (RFC-QA-05), e cliente que não responde (RFC-RISCO-01).
- **Larissa e Diego:** confirmar o total de tentativas (RFC-PROP-03).

## Contexto e problema

Atlas Comercial, MaxDistribuição e Nova Cargo consultam `GET /orders` de tempos em tempos, o que deixa a integração lenta e cara. A Atlas disse que pode ir para um concorrente se nada sair até o fim do trimestre.

A mudança de status acontece em uma transação que já atualiza o pedido, o histórico e, em alguns casos, o estoque (`src/modules/orders/order.service.ts`). A solução não pode prender essa transação à resposta de um cliente, deixar um status mudar sem registrar o evento nem exigir infraestrutura nova, porque o time é pequeno.

## Proposta técnica

Quando o status muda, o service de pedidos grava o evento na outbox, se algum webhook do cliente pediu aquele status.

```mermaid
flowchart LR
    API[API de pedidos] -->|mesma transação| DB[(MySQL: pedido e outbox)]
    W[Worker] -->|consulta a cada 2 s| DB
    W -->|HTTPS assinado| C[Cliente]
    W -->|falha definitiva| D[(MySQL: DLQ)]
    D -->|ADMIN reprocessa| DB
```

| ID | O que propomos | Por quê |
| --- | --- | --- |
| RFC-PROP-01 | Outbox no MySQL, gravada na transação do pedido | Status e evento são confirmados ou desfeitos juntos |
| RFC-PROP-02 | Um único worker, em processo próprio, com consulta a cada 2 segundos | Um reinício da API não para as entregas, e o intervalo cabe nos 10 segundos |
| RFC-PROP-03 | 1 tentativa e até 5 retentativas, com intervalos de 1 minuto a 12 horas, em quase 15 horas (leitura a confirmar). Depois, DLQ com reprocessamento por `ADMIN` | Cobre paradas de algumas horas sem deixar entregas pendentes para sempre |
| RFC-PROP-04 | Entrega at-least-once, com um identificador único por evento | Na dúvida, tentamos de novo. O cliente descarta a repetição |
| RFC-PROP-05 | Assinatura HMAC-SHA256 do corpo, com uma secret por webhook e 24 horas de convivência na rotação | O cliente confirma a origem, e um vazamento atinge um só webhook |
| RFC-PROP-06 | Webhooks como mais um módulo, com os padrões de erro, log, validação e acesso do projeto | Quem conhece um módulo entende este |
| RFC-PROP-07 | Conteúdo do evento montado e gravado na hora da mudança | O evento mostra o pedido como estava, mesmo se a entrega atrasar |

**Limites conhecidos:** a ordem vale por pedido, e só com um único worker e sem falha na entrega (RFC-QA-04).

**Fora desta proposta:** aviso por e-mail ao cliente, painel visual, arquivamento das linhas já entregues e webhooks recebidos dos clientes.

## Alternativas consideradas

| ID | Alternativa | O que ganharíamos | Por que descartamos |
| --- | --- | --- | --- |
| RFC-ALT-01 | Chamar o cliente de forma síncrona, na mudança de status | Aviso imediato, sem tabela nem worker (inferido) | Um cliente lento travaria outros pedidos, e um fora do ar obrigaria a desfazer a mudança ([09:04] Bruno) |
| RFC-ALT-02 | Redis Streams | Ferramenta própria para filas, sem consultas repetidas ao banco (inferido) | Mais infraestrutura para um time pequeno, e o MySQL resolve ([09:07] Larissa, [09:07] Diego) |
| RFC-ALT-03 | Trigger do banco para acordar o worker | Reação mais rápida que a consulta periódica ([09:09] Bruno) | O MySQL não avisa processos externos, e 2 segundos já atendem ([09:09] Diego) |
| RFC-ALT-04 | Garantia exactly-once | O cliente não precisaria tratar repetição (inferido) | Exige coordenação dos dois lados e fica muito mais complexa ([09:25] Diego) |

## Questões em aberto

### RFC-QA-01: Quem pode cadastrar webhook para qual cliente?
A reunião liberou o cadastro para qualquer usuário autenticado, "por enquanto", contando com usuários que representam o cliente ([09:32] Marcos). O código não faz essa ligação (`prisma/schema.prisma`). Um usuário poderia receber os pedidos de outra empresa.
- **Recomendação:** ligar usuário a cliente antes de abrir o cadastro aos clientes. Até lá, só a equipe interna cadastra, o que exige antes corrigir o RFC-RISCO-03 (proposta)
- **Quem responde:** Sofia e Marcos. **Origem:** restrição adiada na reunião ([09:37] Sofia). A falta de ligação surgiu na análise

### RFC-QA-02: O que ajustar na assinatura antes de o primeiro cliente integrar?
A assinatura cobre só o corpo. Quem interceptar uma entrega pode trocar os headers de horário e de identificador do evento e reenviá-la como nova. Uma secret vazada ainda vale por 24 horas após a rotação. Mudar a assinatura depois quebra quem já integrou.
- **Recomendação:** assinar também esses dois headers, com o cliente recusando horários antigos. Em vazamento, os dois lados abandonam a secret antiga na hora (proposta)
- **Quem responde:** Sofia. **Origem:** surgiu na análise ([09:22] Sofia, [09:44] Diego)

### RFC-QA-03: Como evitar eventos duplicados quando o mesmo pedido muda duas vezes ao mesmo tempo?
O código lê o pedido sem trava. Em [teste](./research/estado-atual-do-codigo/deep-research.md), três mudanças iguais e simultâneas foram aceitas. Cada uma geraria um evento com identificador próprio, que o cliente não saberia descartar.
- **Recomendação:** aceitar a mudança só se o status ainda for o que foi lido, corrigindo isso antes do lançamento (proposta)
- **Quem responde:** Bruno. **Origem:** surgiu na análise (`src/modules/orders/order.service.ts`)

### RFC-QA-04: Os eventos seguintes de um pedido esperam enquanto um anterior aguarda retentativa?
Se `PAID` falha e aguarda, `SHIPPED` pode chegar antes. Esperar mantém a ordem, mas pode atrasar os avisos seguintes em quase 15 horas.
- **Recomendação:** não esperar, e documentar que a ordem só vale enquanto não há falha (proposta)
- **Quem responde:** Diego. **Origem:** surgiu na análise ([09:12] Diego, [09:13] Larissa)

### RFC-QA-05: Vamos limitar quantas chamadas um cliente recebe por minuto?
Se 50 pedidos de um cliente mudam em um minuto, ele recebe 50 chamadas.
- **Recomendação:** lançar sem limite por minuto, medir as chamadas por webhook e definir o número que reabre a discussão (proposta)
- **Quem responde:** Diego e Marcos. **Origem:** adiada na reunião ([09:39] Larissa)

**A confirmar por Larissa e Diego:** a reunião fechou "total 5 tentativas" ([09:48] Larissa), mas os cinco intervalos e as quase 15 horas ([09:17] Diego) só cabem em 1 tentativa e 5 retentativas. Com 5 ao todo, seriam 2h36. As demais dúvidas estão nos ADRs.

## Impacto e riscos

| ID | O que muda | Para quem |
| --- | --- | --- |
| RFC-IMP-01 | A transação que muda o status passa a gravar o evento. Se a gravação falhar, o status não muda | Time de Pedidos |
| RFC-IMP-02 | Mais um processo para implantar e monitorar (inferido) | Quem opera a plataforma |
| RFC-IMP-03 | Precisam expor um endereço https, conferir a assinatura e descartar repetições | Clientes |

| ID | Risco | Probabilidade | Impacto | Mitigação |
| --- | --- | --- | --- | --- |
| RFC-RISCO-01 | Um cliente que não responde segura o worker por até 10 segundos por chamada, e os demais podem perder a meta (inferido) | Alta | Alto | Algumas entregas simultâneas, com limite por webhook e nunca duas do mesmo pedido para o mesmo webhook (proposta) |
| RFC-RISCO-02 | Um webhook aponta para a rede interna, já que só exigimos https (inferido) | Média | Alto | Recusar endereços internos em cada entrega e não seguir redirecionamentos (proposta) |
| RFC-RISCO-03 | Proteções reaproveitadas falham: o log não esconde a secret (`src/shared/logger/index.ts`), e o cadastro público aceita `ADMIN` (`src/modules/auth/auth.schemas.ts`) | Alta | Alto | Corrigir as duas antes do lançamento (proposta) |
| RFC-RISCO-04 | As três sprints podem não caber até o fim de novembro, prazo da Atlas. A estimativa não inclui as recomendações deste RFC (inferido) | Média | Alto | Responder RFC-QA-01 e RFC-QA-02 antes de codar, refazer a estimativa e reservar a revisão da Sofia (proposta) |

## Decisões relacionadas

Cada ADR registra a RFC-PROP de mesmo número:

- [ADR-001: Outbox no MySQL](./adrs/ADR-001-outbox-no-mysql.md)
- [ADR-002: Worker separado com polling](./adrs/ADR-002-worker-separado-com-polling.md)
- [ADR-003: Retry com backoff e DLQ](./adrs/ADR-003-retry-com-backoff-e-dlq.md)
- [ADR-004: Entrega at-least-once com X-Event-Id](./adrs/ADR-004-entrega-at-least-once-com-x-event-id.md)
- [ADR-005: HMAC-SHA256 com secret por endpoint](./adrs/ADR-005-hmac-sha256-com-secret-por-endpoint.md)
- [ADR-006: Reuso dos padrões do projeto](./adrs/ADR-006-reuso-dos-padroes-do-projeto.md)
- [ADR-007: Payload gravado pronto na outbox](./adrs/ADR-007-payload-gravado-pronto-na-outbox.md)
