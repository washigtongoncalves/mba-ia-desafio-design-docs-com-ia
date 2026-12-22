# ADR-004: Retry com backoff exponencial, limite de tentativas e DLQ em tabela separada

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego (propôs), Larissa (fechou), Marcos, Sofia
- **ADRs relacionados:** [ADR-002](./ADR-002-worker-separado-com-polling.md) (o retry afeta a ordem de entrega), [ADR-005](./ADR-005-entrega-at-least-once-com-x-event-id.md) (retry e replay causam repetição), [ADR-007](./ADR-007-reuso-dos-padroes-do-projeto.md) (controle de acesso do replay)

## Contexto

O sistema do cliente pode estar lento ou fora do ar na hora do envio. Um cliente já ficou duas horas indisponível em uma manutenção planejada. Desistir cedo perde eventos em situações normais, mas insistir para sempre acumula eventos de clientes que sumiram.

## Decisão

Um envio sem resposta em 10 segundos conta como falha. O evento é tentado de novo com intervalos crescentes: 1 minuto, 5 minutos, 30 minutos, 2 horas e 12 horas. O limite é de 5 tentativas.

Esgotado o limite, o evento vai para uma tabela própria de falhas permanentes (`webhook_dead_letter`), com payload, motivo e momento da falha. De lá só sai por replay manual: um endpoint administrativo, restrito ao papel `ADMIN`, devolve o evento à outbox como pendente e registra em log quem fez a operação.

O motivo principal é cobrir indisponibilidades reais dos clientes sem deixar eventos pendurados indefinidamente.

## Alternativas Consideradas

### ADR-004-ALT-01: Limite de 3 tentativas
- **Prós:** desiste mais rápido e libera a fila antes (inferido).
- **Contras:** as três tentativas caberiam em cerca de 30 minutos.
- **Por que não:** não cobre uma manutenção de duas horas, que já aconteceu.

### ADR-004-ALT-02: Retry sem limite, com backoff
- **Prós:** nunca desiste de um evento (inferido).
- **Contras:** o evento fica pendurado para sempre se o cliente sumir.
- **Por que não:** o time quer um ponto claro em que a falha passa a ser permanente.

### ADR-004-ALT-03: Marcar a falha permanente na própria outbox
- **Prós:** uma tabela a menos, e o replay só trocaria o status da linha (inferido).
- **Contras:** mistura falhas permanentes com eventos em andamento.
- **Por que não:** a tabela separada deixa a leitura da outbox mais limpa e guarda evidência para depuração e reprocessamento.

## Consequências

### Positivas
- Indisponibilidades de algumas horas são absorvidas sem ação de ninguém.
- Nenhum evento é descartado em silêncio: ou é entregue, ou fica na DLQ com o motivo.
- A falha permanente pode ser investigada e reprocessada depois.

### Negativas
- O evento na DLQ fica parado até alguém agir. O aviso por email ao cliente ficou para outra fase, e a reunião não definiu alerta interno.
- Uma entrega pode chegar muitas horas depois da mudança de status.
- Cada cliente com falhas ocupa o worker por até 10 segundos a cada tentativa (inferido).
- A outbox precisa guardar quantas tentativas houve e quando será a próxima (inferido).

**Trade-off:** Aceitamos entregas muito atrasadas e um reprocessamento manual em troca de tolerar quedas longas sem acumular eventos para sempre.

## Pontos em aberto

- **O número de tentativas e os intervalos não fecham.** Cinco intervalos só cabem em um envio inicial mais cinco retries, ou seja, seis envios em 14h36. É a leitura que bate com as "quase 15 horas" citadas por Diego. Se forem cinco envios no total, o intervalo de 12 horas nunca é usado e a janela cai para 2h36. O registro mantém o que foi decidido. Falta o time dizer se o primeiro envio conta entre os cinco.
- Só o timeout foi definido como falha. Falta decidir como tratar cada resposta HTTP, por exemplo se um erro 4xx também gera cinco novas tentativas.
- O replay só é tão restrito quanto o papel `ADMIN`, que hoje qualquer pessoa consegue pelo cadastro público. Ver [ADR-007](./ADR-007-reuso-dos-padroes-do-projeto.md).

## Referências

- [09:15] Diego: backoff exponencial, limite de cinco e problema do retry sem fim.
- [09:16] Bruno: sugestão de três tentativas.
- [09:16] Diego: três é pouco, caso da manutenção de duas horas.
- [09:17] Diego: intervalos e total de quase 15 horas.
- [09:17] Larissa: "Decidido: 5 tentativas, backoff 1m/5m/30m/2h/12h."
- [09:18] Diego: tabela separada e replay manual.
- [09:36] Sofia: replay só para `ADMIN`, com registro de quem fez.
- [09:37] Larissa: email fora desta fase.
- [09:42] Diego: timeout de 10 segundos conta como falha.
