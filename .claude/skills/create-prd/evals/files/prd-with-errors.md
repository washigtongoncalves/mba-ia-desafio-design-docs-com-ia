# PRD: OMS Webhooks de Notificação de Pedidos

Versão: 0.1
Data: 2026-12-20
Responsável: Marcos

---

## Resumo e contexto da feature

O OMS passará a notificar sistemas de clientes B2B, por webhook, quando o status de um pedido mudar. A feature será implantada no sistema existente e atende a um pedido formal de Atlas Comercial, MaxDistribuição e Nova Cargo.

---

## Problema e motivação

- **PRD-PROB-01:** Clientes consultam `GET /orders` repetidamente para descobrir mudanças de status, o que deixa a integração lenta e cara. Prioridade alta.
- **PRD-PROB-02:** A Atlas Comercial pode migrar para um concorrente se a entrega não ocorrer até o fim do trimestre. Prioridade alta.

---

## Público-alvo e cenários de uso

**Público-alvo**
- Clientes B2B com integração própria
- Administradores do OMS

**Cenários de uso**
- O cliente recebe um aviso quando o pedido vira SHIPPED ou DELIVERED
- Um administrador reprocessa uma entrega que falhou definitivamente

---

## Objetivos e métricas de sucesso

| ID | Objetivo | Métrica | Meta |
| --- | --- | --- | --- |
| PRD-OBJ-01 | Avisar mudanças de status em tempo percebido como real | Tempo entre a mudança e o envio | menor que 10 segundos |

---

## Escopo

### Incluso
- Cadastro, edição, remoção e listagem de webhooks
- Envio com novas tentativas e replay manual
- Histórico de entregas
- Alerta por e-mail

### Fora de escopo
- **PRD-OUT-01:** Dashboard visual para o cliente. Descartado, é projeto separado do time de frontend.
- **PRD-OUT-02:** Recebimento de webhooks enviados pelos clientes. A feature é somente de saída.

---

## Requisitos funcionais

### PRD-FR-01: Cadastrar webhook
O sistema deve permitir cadastrar uma URL e a lista de status desejados.

**Fluxo principal**
- O usuário autenticado envia a URL e os status
- O sistema identifica o cliente pelo `customer_id` contido no JWT
- O sistema gera a secret e a devolve na criação

**Fluxos alternativos e exceções**
- Não definido na reunião

**Erros previstos**
- URL sem https é recusada

**Prioridade:** alta (inferido)

---

### PRD-FR-02: Editar, remover e listar webhooks
O sistema deve permitir editar, remover e listar os webhooks de um cliente.

**Fluxo principal**
- O usuário autenticado consulta ou altera um cadastro

**Fluxos alternativos e exceções**
- Não definido na reunião

**Erros previstos**
- Webhook inexistente

**Prioridade:** alta (inferido)

---

### PRD-FR-03: Filtrar eventos por status
O sistema deve enviar somente os status escolhidos em cada webhook.

**Fluxo principal**
- O pedido muda de status
- O sistema registra o evento apenas se algum webhook do cliente quiser aquele status

**Fluxos alternativos e exceções**
- Se nenhum webhook quiser o status, nada é registrado

**Erros previstos**
- Não definido na reunião

**Prioridade:** alta (inferido)

---

### PRD-FR-04: Alertar o cliente por e-mail
O sistema deve enviar um e-mail ao cliente quando o webhook falhar 3 vezes seguidas.

**Fluxo principal**
- O sistema detecta 3 falhas seguidas
- O sistema envia o e-mail

**Fluxos alternativos e exceções**
- Não definido na reunião

**Erros previstos**
- Falha no envio do e-mail

**Prioridade:** média (inferido)

---

### PRD-FR-05: Rotacionar a secret
O cliente deve conseguir pedir uma nova secret pela API.

**Fluxo principal**
- O cliente solicita a rotação
- A secret antiga continua válida por 12 horas em paralelo

**Fluxos alternativos e exceções**
- Depois do prazo, a secret antiga deixa de valer

**Erros previstos**
- Não definido na reunião

**Prioridade:** alta (inferido)

---

### PRD-FR-06: Consultar o histórico de entregas
O cliente deve conseguir ver as últimas 100 entregas, com resultado, payload, resposta e tempo de resposta.

**Fluxo principal**
- O cliente consulta as entregas de um webhook

**Fluxos alternativos e exceções**
- Não definido na reunião

**Erros previstos**
- Webhook inexistente

**Prioridade:** média (inferido)

---

### PRD-FR-07: Tentar novamente em caso de falha
O sistema deve repetir envios que falharam e, esgotadas as tentativas, guardar o evento para análise.

**Fluxo principal**
- O envio falha
- O sistema faz até 3 tentativas com intervalos crescentes
- Esgotadas as tentativas, o evento vai para a fila de falhas definitivas

**Fluxos alternativos e exceções**
- Cliente que não responde em 10 segundos conta como falha

**Erros previstos**
- Não definido na reunião

**Prioridade:** alta (inferido)

---

### PRD-FR-08: Reprocessar falhas definitivas
Um usuário ADMIN deve conseguir recolocar um evento na fila de envio.

**Fluxo principal**
- O ADMIN solicita o replay
- O sistema registra quem solicitou e recoloca o evento como pendente

**Fluxos alternativos e exceções**
- Não definido na reunião

**Erros previstos**
- Usuário sem papel ADMIN é recusado

**Prioridade:** média (inferido)

---

## Requisitos não funcionais

**Performance**
- **PRD-NFR-01:** Consulta de eventos pendentes a cada 2 segundos.

**Disponibilidade**
- **PRD-NFR-02:** 99,9% de disponibilidade mensal.

**Segurança e autorização**
- **PRD-NFR-03:** Cada envio é assinado com HMAC-SHA256, com secret única por webhook.

**Confiabilidade e integridade de dados**
- **PRD-NFR-04:** O conteúdo do aviso é congelado no momento da mudança de status.

---

## Arquitetura e abordagem

A mudança de status registra o evento na mesma transação, e um processo separado (`src/worker.ts`) faz os envios.

---

## Decisões e trade-offs principais

### PRD-DEC-01: Entrega at-least-once com identificador de evento
- **Justificativa:** garantir entrega exatamente uma vez exigiria coordenação dos dois lados.
- **Trade-off:** o cliente precisa descartar duplicados.

---

## Dependências

- **PRD-DEP-01 (organizacional):** Sofia precisa de pelo menos dois dias úteis para revisar o código de segurança antes do deploy.

---

## Riscos e mitigação

### PRD-RISK-01: Cliente fica fora do ar por muito tempo
- **Probabilidade:** média (inferido)
- **Impacto:** alto, porque avisos deixam de chegar
- **Mitigação:**
  - Novas tentativas e replay manual
- **Plano de contingência:** Não definido na reunião

### PRD-RISK-02: Excesso de chamadas a um mesmo cliente
- **Probabilidade:** média (inferido)
- **Impacto:** médio, por sobrecarga do sistema do cliente
- **Mitigação:**
  - Observar o volume e decidir depois se haverá limite
- **Plano de contingência:** Não definido na reunião

---

## Critérios de aceitação

- [ ] **PRD-AC-01:** Cadastro com URL http é recusado (cobre PRD-FR-01)
- [ ] **PRD-AC-02:** Replay por usuário que não é ADMIN é recusado (cobre PRD-FR-08)

---

## Estratégia de testes e validação

**Tipos de teste obrigatórios**
- **PRD-TEST-01:** Testes ponta a ponta da mudança de status até o envio.

**Estratégia de validação**
- Revisão de segurança antes do deploy
