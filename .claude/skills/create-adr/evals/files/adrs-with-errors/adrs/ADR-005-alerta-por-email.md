# ADR-005: Alerta por e-mail após falhas seguidas

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Marcos

## Contexto

O cliente pode não perceber que o endpoint dele está com problema.

## Decisão

O sistema envia um e-mail ao cliente quando o webhook dele falha 3 vezes seguidas.

## Alternativas Consideradas

### ADR-005-ALT-01: Não avisar o cliente
- **Prós:** nenhum desenvolvimento adicional.
- **Contras:** o cliente demora a descobrir o problema.
- **Por que não:** o cliente precisa saber que algo está errado.

## Consequências

### Positivas
- O cliente corrige o problema mais cedo.

### Negativas
- Exige um serviço de envio de e-mail (inferido).

**Trade-off:** aceitamos mais uma integração em troca de avisar o cliente.

## Referências

- [09:37] Marcos: alerta por e-mail após 3 falhas
