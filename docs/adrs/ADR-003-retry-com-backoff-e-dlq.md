# ADR-003: Retry com backoff e DLQ em tabela separada

- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Diego propôs, Larissa fechou, com aceite de Marcos para a janela de quase 15 horas. Sofia definiu quem pode reprocessar
- **ADRs relacionados:** [ADR-002](./ADR-002-worker-separado-com-polling.md) (o worker que faz as retentativas), [ADR-004](./ADR-004-entrega-at-least-once-com-x-event-id.md) (retentativas podem duplicar entregas), [ADR-007](./ADR-007-payload-gravado-pronto-na-outbox.md) (o que é enviado em cada tentativa)

## Status

Aceito

## Contexto

Os clientes ficam fora do ar às vezes. Um deles já parou por duas horas em manutenção planejada. A entrega precisa sobreviver a isso sem que eventos fiquem pendurados para sempre quando o cliente some.

Era preciso definir quantas vezes tentar, com que intervalo, e o que fazer com o que falha em definitivo.

## Decisão

Uma tentativa que falha é repetida com intervalos crescentes: 1 minuto, 5 minutos, 30 minutos, 2 horas e 12 horas. Uma chamada sem resposta em 10 segundos conta como falha.

Diego sugeriu 5 tentativas, estimando "uma janela de até 12 ou 24 horas", e Larissa fechou esse número com cinco intervalos. Lemos isso como 1 tentativa inicial e até 5 retentativas, o que soma 14h36 entre a primeira falha e a última tentativa. É a leitura que usa os cinco intervalos e bate com as "quase 15 horas" que Diego citou. Ela não é a única possível, como mostram os pontos em aberto.

Esgotadas as retentativas, a entrega vai para a DLQ, em uma tabela própria com o payload, o motivo da falha e o horário. Um administrador pode reprocessá-la por um endpoint que a devolve à outbox como pendente. Esse endpoint exige o papel `ADMIN` e registra quem fez o reprocessamento.

## Alternativas Consideradas

### ADR-003-ALT-01: Três retentativas
- **Prós:** desiste mais rápido de um cliente fora do ar
- **Contras:** as três se esgotariam em cerca de 30 minutos, menos que as duas horas de uma parada que já aconteceu
- **Por que não:** mataria entregas de clientes que voltariam no mesmo dia

### ADR-003-ALT-02: Retentar sem limite
- **Prós:** nunca desiste de uma entrega (inferido)
- **Contras:** eventos ficam pendurados para sempre se o cliente sumiu
- **Por que não:** é preciso um ponto em que a falha seja definitiva

### ADR-003-ALT-03: Marcar a falha na própria outbox
- **Prós:** uma tabela a menos (inferido)
- **Contras:** mistura entregas mortas com as pendentes que o worker lê
- **Por que não:** a tabela separada deixa a leitura da outbox mais limpa e guarda evidência para depuração e reprocessamento. O FDD propõe manter também a linha na outbox, marcada como falha, só para o histórico (FDD-PREM-21)

## Consequências

### Positivas
- **ADR-003-CONS-01:** Uma parada de algumas horas não perde entrega.
- **ADR-003-CONS-02:** Toda entrega tem um fim: sucesso ou DLQ. A reunião não tratou do webhook desativado ou removido no meio do caminho, e o FDD propõe cancelar as entregas dele (FDD-PREM-03).
- **ADR-003-CONS-03:** As falhas definitivas ficam guardadas com o motivo.

### Negativas
- **ADR-003-CONS-04:** Uma entrega que já falhou pode esperar até 12 horas pela próxima retentativa, mesmo que o cliente tenha voltado antes (inferido).
- **ADR-003-CONS-05:** Depois da última retentativa, a entrega só sai com ação manual.
- **ADR-003-CONS-06:** Em uma parada mais longa que 14h36, como a de um fim de semana, as primeiras entregas a falhar vão para a DLQ antes de o cliente voltar (inferido). Marcos considerou aceitável não cobrir uma queda de 15 horas.
- **ADR-003-CONS-07:** O cliente não é avisado de que o webhook dele está falhando. O aviso por e-mail ficou fora desta fase.

**Trade-off:** (ADR-003-TRADE-01) aceitamos trabalho manual nas falhas longas, em troca de um limite claro e de uma leitura mais limpa da outbox.

## Pontos em aberto

- **ADR-003-ABERTO-01: Total de tentativas.** No resumo final, Larissa disse "total 5 tentativas, depois DLQ", e ninguém corrigiu. Ao pé da letra, seriam 5 chamadas: a janela cairia para 2h36, e o intervalo de 12 horas não seria usado. Um sinal a favor da nossa leitura: Diego disse que, com três, "a gente retentaria três vezes em 30 minutos". Três esperas, de 1, 5 e 30 minutos, dão perto disso (inferido). Larissa e Diego precisam confirmar a leitura adotada aqui, de até 6 chamadas.
- **ADR-003-ABERTO-02: Ordem durante as retentativas.** Com uma entrega aguardando, os eventos seguintes do mesmo pedido chegariam antes dela, mesmo com um único worker. Isso contraria a ordem por pedido do ADR-002. Proposta a confirmar: entregar os seguintes assim mesmo e avisar o cliente de que a ordem só vale enquanto não há falha.
- **ADR-003-ABERTO-03: Proteção do reprocessamento.** O papel `ADMIN` não protege de fato hoje: `src/modules/auth/auth.schemas.ts` aceita `role: "ADMIN"` no cadastro público. Além de corrigir isso, é preciso revisar quem já se cadastrou assim.
- **ADR-003-ABERTO-04: Consulta à DLQ.** O endpoint de reprocessamento pede o identificador do item, e a reunião não disse como o administrador o descobre.
- **ADR-003-ABERTO-05: Critério de falha.** Só o prazo de 10 segundos foi definido. Proposta a confirmar: qualquer resposta fora de 2xx conta como falha.

## Referências

- [09:15] Diego: backoff, sugestão de 5 tentativas, janela estimada e o problema de retentar sem fim
- [09:16] Bruno: sugestão de três, no lugar de cinco
- [09:16] Diego: por que três é pouco
- [09:17] Diego: os cinco intervalos e as "quase 15 horas"
- [09:17] Marcos: aceite da janela de quase 15 horas
- [09:17] Larissa: decisão fechada
- [09:18] Diego: DLQ em tabela separada e reprocessamento manual
- [09:36] Sofia: papel `ADMIN` e registro de quem reprocessou
- [09:36] Larissa: reaproveitar o `requireRole`
- [09:37] Larissa: aviso por e-mail fora desta fase
- [09:42] Diego: prazo de 10 segundos por chamada
- [09:48] Larissa: "total 5 tentativas" no resumo final
- `src/middlewares/auth.middleware.ts`: o `requireRole` existente
- `src/modules/auth/auth.schemas.ts`: cadastro público que aceita `ADMIN`
