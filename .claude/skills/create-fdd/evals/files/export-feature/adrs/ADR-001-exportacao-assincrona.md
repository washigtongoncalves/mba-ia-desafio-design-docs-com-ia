# ADR-001: Exportação de pedidos assíncrona

- **Status:** Aceito
- **Data:** terça-feira (data não informada na transcrição)
- **Decisores:** Ivo propôs, Rafael fechou
- **ADRs relacionados:** [ADR-002](./ADR-002-operator-exporta-sem-documento.md) (o que entra no arquivo)

## Contexto

O financeiro precisa exportar os pedidos da semana. O arquivo pode chegar a 20 mil linhas, e a API não tem hoje nenhum processamento em segundo plano.

## Decisão

A exportação é gerada em segundo plano. Quem pede recebe um identificador e o usa para consultar se o arquivo ficou pronto. Acima de 20 mil linhas, o pedido é recusado.

## Alternativas Consideradas

### ADR-001-ALT-01: Gerar na própria requisição
- **Prós:** não exige mecanismo novo (inferido).
- **Contras:** arquivos grandes estouram o tempo limite.
- **Por que não:** não atende os arquivos grandes.

## Consequências

### Positivas
- A tela não fica travada durante a geração.

### Negativas
- É preciso construir e operar um mecanismo de segundo plano (inferido).

**Trade-off:** aceitamos um mecanismo novo em troca de gerar arquivos grandes sem estourar o tempo limite.

## Referências

- [14:05] Rafael: limite de 20 mil linhas
- [14:06] Ivo: geração em segundo plano
- [14:07] Rafael: exportação assíncrona
