# Phase 1: briefing

The briefing decides what gets researched. Ten minutes here save a long document about the wrong thing.

## Before asking

Read what already exists: the user's message, the transcript (`TRANSCRICAO.md` by default), the ADRs and the code related to the topic. Fill in the fields below with what you find. Asking something the material already answers tells the user you didn't read it.

## The interview

- One question at a time, in a natural conversation between engineers. No multiple choice.
- After each answer, say in one or two sentences what you understood, and let it guide the next question.
- **At most 6 questions.** Start with the one whose answer changes the research most. Usually that is what the user needs to decide with the result.
- Skip the interview when the request and the material already answer everything that would change the direction. If only a minor field is missing, choose, mark it "(suposição)" and move on.
- **Preferences can be assumed, facts can't.** Depth and format are safe to choose. Volume, hosting, budget or compliance rules are not: a guessed number steers the research as if it were true. Write them as unknown and ask for the answer to cover each scenario.
- If the user doesn't know, suggest an answer and say why.

If there is nothing to go on, open with: "Qual é o tema técnico ou tecnologia que você deseja investigar?"

## The result

Plain text, all the fields, in this order:

```text
Resumo Preparatório para Deep Research

Tema técnico: ...
Motivação / Problema a resolver: ...
Foco principal: (ex.: performance, segurança, escalabilidade, governança, custo)
Contexto de aplicação: (onde e como será usado)
Nível de profundidade desejado: (conceitual / prática / equilibrada)
Tecnologias ou stacks relevantes: (com as versões do projeto)
Desejo de incluir casos reais ou exemplos: (sim / não)
Resultado esperado: (ex.: base conceitual, comparativo técnico, diretrizes de arquitetura)
O que já está decidido: (para a pesquisa não reabrir; "nada" se for o caso)
O que ainda não se sabe: (e como a resposta deve tratar isso; "nada" se for o caso)
Perguntas que a pesquisa precisa responder: ...
```

The last three fields are an addition to the course format. They keep the research from spending its effort on what is already settled, or resting on something nobody confirmed.

Save it as `briefing.md`. Then:

- **The user asked for the research:** show the briefing and go on to Phase 2. Stop for confirmation only if a "(suposição)" could send the research the wrong way.
- **The user asked only for the briefing:** show it, say which fields most need a look, and finish with: "Deseja que eu faça a Deep Research agora?". On a yes, go on to Phase 2 from the saved file, with any change the user made.
