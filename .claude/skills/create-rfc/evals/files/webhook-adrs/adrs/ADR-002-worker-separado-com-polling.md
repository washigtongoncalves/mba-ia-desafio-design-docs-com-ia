# ADR-002: Worker único em processo separado, com polling de 2 segundos

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Diego (propôs), Larissa (fechou), Marcos, Bruno
- **ADRs relacionados:** [ADR-001](./ADR-001-outbox-no-mysql.md) (a tabela que o worker lê), [ADR-004](./ADR-004-retry-com-backoff-e-dlq.md) (o retry altera a ordem de entrega), [ADR-005](./ADR-005-entrega-at-least-once-com-x-event-id.md) (o que acontece se o worker cair no meio)

## Contexto

Com os eventos gravados na outbox, alguém precisa lê-los e chamar os clientes. O prazo é de 10 segundos. O MySQL não tem um aviso nativo para processos externos, como o NOTIFY/LISTEN do Postgres.

A aplicação tem hoje um único ponto de entrada, `src/server.ts`, que sobe a API. O time também quer que as mudanças de um mesmo pedido cheguem ao cliente na ordem em que aconteceram.

## Decisão

Um worker roda em processo próprio, com ponto de entrada e comando separados dos da API. Ele usa o mesmo banco e a mesma stack, com sua própria instância do `PrismaClient`. A cada 2 segundos, busca um lote pequeno dos eventos pendentes mais antigos, envia e marca o resultado.

O processo é separado para que reiniciar a API não derrube o envio. O polling é simples e atende ao prazo.

Roda um único worker, que segue a ordem de criação dos eventos. A ordem vale só por pedido e só enquanto houver um worker. Não há garantia de ordem global, e isso fica registrado como limitação conhecida.

## Alternativas Consideradas

### ADR-002-ALT-01: Trigger do banco para avisar o worker
- **Prós:** reagiria na hora, sem esperar o próximo ciclo.
- **Contras:** uma trigger do MySQL só executa SQL. Avisar outro processo exigiria improviso, como escrever em arquivo ou chamar um endpoint.
- **Por que não:** o polling de 2 segundos já cumpre o prazo sem improviso.

### ADR-002-ALT-02: Worker dentro do processo da API
- **Prós:** um processo a menos para implantar (inferido).
- **Contras:** se a API reinicia, o worker cai junto.
- **Por que não:** o envio não pode depender do ciclo de vida da API.

### ADR-002-ALT-03: Vários workers em paralelo
- **Prós:** mais vazão, e um cliente lento não seguraria todos os outros (inferido).
- **Contras:** perde a ordem por pedido, a menos que se particione por pedido ou se use lock pessimista.
- **Por que não:** foi adiado. O time considerou a escala um problema futuro.

## Consequências

### Positivas
- API e envio reiniciam e falham de forma independente.
- Não há disputa entre workers pela mesma linha (inferido).
- A espera na fila vazia fica em até 2 segundos, dentro dos 10 pedidos.

### Negativas
- Mais um processo para implantar e monitorar. Se ele parar, os pedidos continuam funcionando e ninguém percebe pela API (inferido).
- Toda a vazão depende de um processo, e a implantação precisa impedir que dois rodem ao mesmo tempo, inclusive na troca de versão (inferido).
- O worker consulta o banco a cada 2 segundos mesmo sem eventos (inferido).
- O worker que reutilizar `src/config/env.ts` só sobe com `JWT_SECRET` definido, embora não use JWT. Os logs dele saem com o nome de serviço da API, fixo em `src/shared/logger/index.ts`.

**Trade-off:** Aceitamos vazão limitada e até 2 segundos de espera em troca de um desenho simples, com ordem por pedido no caminho sem falhas.

## Pontos em aberto

- O prazo de 10 segundos pode não se sustentar com um cliente lento. O timeout de envio também é de 10 segundos. Se o worker enviar um evento por vez, um único cliente fora do ar já atrasa todos os outros além do prazo (inferido). É o mesmo efeito que levou o time a recusar a chamada síncrona. Falta decidir se há envio paralelo entre clientes e como preservar a ordem por pedido.
- A ordem por pedido não resiste ao retry. Se o envio de `PAID` falha e espera 1 minuto, o de `PROCESSING` pode sair antes, mesmo com um único worker (inferido). Falta decidir se o evento seguinte do pedido espera ou se a garantia é só de melhor esforço.
- O limite de envios por cliente ficou como "observar e decidir depois".

## Referências

- [09:09] Diego: polling de 2 segundos e a limitação da trigger.
- [09:10] Larissa: "Worker em polling, 2s."
- [09:11] Diego: processo separado, para não cair com a API.
- [09:12] Diego: ordem com um único worker.
- [09:13] Larissa: limitação conhecida, ordem só por pedido.
- [09:30] Bruno: instância própria do `PrismaClient`.
- [09:39] Larissa: limite de envios fica para observar.
- [09:42] Diego: timeout de 10 segundos.
- `src/server.ts`: único ponto de entrada atual.
- `src/config/env.ts`: variáveis obrigatórias para qualquer processo que o importe.
