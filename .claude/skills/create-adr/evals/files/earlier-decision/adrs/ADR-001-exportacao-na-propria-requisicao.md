# ADR-001: Exportação de pedidos na própria requisição

- **Status:** Aceito
- **Data:** março (dia não registrado)
- **Decisores:** Rafael

## Contexto

O time previu que alguém pediria a exportação de pedidos. A API responde a todas as operações na própria requisição e não tem processamento em segundo plano (`src/server.ts`).

## Decisão

A exportação é gerada e devolvida na própria requisição, como as demais operações da API.

## Alternativas Consideradas

### ADR-001-ALT-01: Geração em segundo plano
- **Prós:** não prende a requisição enquanto o arquivo é gerado.
- **Contras:** exige um mecanismo que o projeto não tem.
- **Por que não:** o volume esperado era pequeno, e a requisição simples bastava.

## Consequências

### Positivas
- Nenhum mecanismo novo para construir.

### Negativas
- Arquivos grandes podem estourar o tempo limite.

**Trade-off:** aceitamos um limite prático de tamanho em troca de simplicidade.

## Referências

- `src/server.ts`: a API roda em um único processo, sem tarefas em segundo plano
- `src/modules/orders/order.routes.ts`: rotas atuais de pedidos
