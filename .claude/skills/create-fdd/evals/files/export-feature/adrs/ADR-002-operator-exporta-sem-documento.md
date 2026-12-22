# ADR-002: OPERATOR exporta sem o documento do cliente

- **Status:** Aceito
- **Data:** terça-feira (data não informada na transcrição)
- **Decisores:** Carla propôs, Paula aceitou
- **ADRs relacionados:** [ADR-001](./ADR-001-exportacao-assincrona.md) (como o arquivo é gerado)

## Contexto

A exportação tira dados de clientes do sistema. A pessoa do financeiro que vai usá-la tem o papel OPERATOR e não precisa do documento do cliente.

## Decisão

ADMIN e OPERATOR podem exportar. O documento do cliente só entra no arquivo de quem é ADMIN.

## Alternativas Consideradas

### ADR-002-ALT-01: Só ADMIN exporta
- **Prós:** menos pessoas tiram dados do sistema (inferido).
- **Contras:** a pessoa do financeiro ficaria sem acesso.
- **Por que não:** deixaria de fora quem pediu a exportação.

## Consequências

### Positivas
- O financeiro usa a exportação sem ganhar mais acesso.

### Negativas
- O conteúdo do arquivo depende do papel de quem exporta (inferido).

**Trade-off:** aceitamos dois conteúdos de arquivo em troca de atender o financeiro sem expor o documento.

## Referências

- [14:08] Paula: a pessoa do financeiro é OPERATOR
- [14:09] Carla: OPERATOR sem o documento, ADMIN com ele
