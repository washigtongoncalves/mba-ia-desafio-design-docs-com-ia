# ADR-003: Assinatura HMAC-SHA256 com secret por endpoint

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Sofia

## Contexto

Os eventos levam dados de pedidos para fora da infraestrutura da empresa. O cliente precisa confirmar que a mensagem veio da plataforma e que ninguém a alterou no caminho.

## Decisão

Cada envio é assinado com HMAC-SHA256 sobre o corpo da requisição. Cada endpoint de webhook tem uma secret própria, que pode ser trocada pela API. Depois da troca, a secret antiga continua válida por 12 horas.

## Alternativas Consideradas

### ADR-003-ALT-01: Secret global da plataforma
- **Prós:** há uma única secret para administrar (inferido).
- **Contras:** se ela vazar, todos os clientes ficam expostos.
- **Por que não:** o vazamento de uma secret não pode comprometer os outros clientes.

## Consequências

### Positivas
- O vazamento de uma secret afeta só um endpoint.
- HMAC-SHA256 tem biblioteca pronta para os clientes.

### Negativas
- Cada cliente precisa implementar a verificação da assinatura.
- Uma secret vazada ainda vale por até 12 horas depois da troca (inferido).

**Trade-off:** aceitamos administrar várias secrets em troca de limitar o alcance de um vazamento.

## Referências

- [09:20] Sofia: HMAC-SHA256 como padrão
- [09:21] Sofia: secret única por endpoint e rotação com 12 horas
- [09:22] Sofia: decisão fechada
