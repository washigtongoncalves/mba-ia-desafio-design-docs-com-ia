# Briefing: estado atual do código

```text
Resumo Preparatório para Deep Research

Tema técnico: Estado atual do código da API de gestão de pedidos (OMS)
Motivação / Problema a resolver: os documentos da feature de webhooks precisam se apoiar no que o código faz hoje, e não no que se supõe que ele faça
Foco principal: arquitetura, padrões e pontos de integração com webhooks
Contexto de aplicação: base para a entrevista de ambiguidades e para ADRs, RFC, FDD e PRD
Nível de profundidade desejado: prática
Tecnologias ou stacks relevantes: Node.js 20 ou superior, TypeScript 5.6.3, Express 4.21.1, Prisma 5.22.0, MySQL 8.0, Zod 3.23.8, Pino 9.5.0, Vitest 2.1.4
Desejo de incluir casos reais ou exemplos: sim, os fluxos que já existem na aplicação
Resultado esperado: mapa do código, com o comportamento observado e a distância até o que a reunião decidiu
O que já está decidido: as decisões da reunião, em TRANSCRICAO.md
O que ainda não se sabe: volume de pedidos, ambiente de produção e forma de deploy. Nada disso está no repositório
Perguntas que a pesquisa precisa responder:
  1. Como o código está organizado e que convenções segue?
  2. O que acontece, passo a passo, quando um pedido muda de status?
  3. Quem pode fazer o quê na API?
  4. O que a feature pode reaproveitar sem mudança e o que não pode?
  5. Onde o código contradiz o que foi dito na reunião?
  6. O que os testes garantem e o que deixam de fora?
```

Não houve entrevista: o pedido, o código e a transcrição respondem os campos. A pesquisa tem uma diferença em relação às outras desta pasta: a fonte principal é o código do repositório, e a web entra só para confirmar o comportamento das bibliotecas.
