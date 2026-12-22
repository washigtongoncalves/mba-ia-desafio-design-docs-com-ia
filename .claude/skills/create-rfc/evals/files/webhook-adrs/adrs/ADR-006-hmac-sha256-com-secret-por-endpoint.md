# ADR-006: Assinatura HMAC-SHA256 com secret própria de cada endpoint

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição)
- **Decisores:** Sofia (propôs e fechou), Diego, Bruno
- **ADRs relacionados:** [ADR-007](./ADR-007-reuso-dos-padroes-do-projeto.md) (quem pode cadastrar webhooks e o que o logger esconde)

## Contexto

Os webhooks levam dados de pedidos para sistemas fora da nossa infraestrutura. O cliente precisa conseguir confirmar que a requisição veio de nós e que o conteúdo não foi alterado no caminho.

Vazamento de secret é um risco concreto: um cliente já expôs a dele em log da própria aplicação. O código atual autentica quem chama a nossa API, com JWT, mas não tem nada para assinar requisições que saem.

## Decisão

Assinamos o corpo de cada requisição com HMAC-SHA256 e enviamos a assinatura no header `X-Signature`. O cliente refaz o cálculo do lado dele e compara.

Cada endpoint de webhook tem a sua própria secret, gerada por nós e devolvida na criação do cadastro. O motivo é limitar o estrago: se uma vaza, as outras continuam seguras.

O cliente pode pedir uma secret nova pela API. A antiga continua válida por 24 horas em paralelo, para dar tempo de migrar, e depois deixa de valer.

## Alternativas Consideradas

### ADR-006-ALT-01: Uma secret global da plataforma
- **Prós:** uma única secret para guardar e trocar (inferido).
- **Contras:** um vazamento compromete todos os clientes de uma vez.
- **Por que não:** "se vaza uma, vaza tudo". O risco de um cliente não pode atingir os demais.

## Consequências

### Positivas
- O cliente valida origem e integridade com bibliotecas comuns, já que HMAC-SHA256 é padrão de mercado.
- Um vazamento fica restrito a um endpoint.
- A troca de secret não exige parar a integração.

### Negativas
- Precisamos guardar a secret de forma recuperável para assinar. Não dá para guardar só o hash, como `src/modules/users/user.service.ts` faz com senhas (inferido).
- Durante 24 horas existem duas secrets válidas para o mesmo endpoint. Numa troca por vazamento, a secret exposta continua aceita nesse período (inferido).
- A segurança também depende de o cliente conferir a assinatura (inferido).
- A lista de campos ocultos do logger, em `src/shared/logger/index.ts`, não inclui a secret. Sem ajuste, ela pode aparecer nos nossos logs.

**Trade-off:** Aceitamos guardar e trocar uma secret por endpoint em troca de limitar cada vazamento a um único cadastro.

## Pontos em aberto

- Quem assina durante as 24 horas? Se o envio passar a usar só a secret nova, o cliente que ainda não migrou rejeita as requisições e o prazo não serve para nada. Falta definir se vão duas assinaturas ou se a antiga continua assinando até o fim do prazo.
- O `X-Timestamp` foi proposto para o cliente detectar requisições repetidas por terceiros, mas a assinatura cobre só o corpo. Quem capturar uma requisição pode trocar o horário sem invalidar a assinatura (inferido). Falta Sofia decidir se o horário entra no cálculo.
- Não foi definido como a secret fica protegida no banco, nem se existe revogação imediata em caso de vazamento.
- O worker vai chamar URLs informadas por usuários, e só a exigência de HTTPS foi discutida. Falta decidir se endereços internos serão bloqueados (inferido).

## Referências

- [09:19] Sofia: cliente precisa validar origem e integridade.
- [09:20] Sofia: HMAC, header `X-Signature` e SHA-256.
- [09:21] Sofia: secret por endpoint, rotação e 24 horas em paralelo.
- [09:22] Diego: cliente que já vazou secret em log.
- [09:22] Sofia: "Decidido: HMAC-SHA256 sobre o corpo do request, secret por endpoint, suporte a rotação com grace period de 24h."
- [09:31] Marcos: secret gerada por nós e devolvida na criação.
- [09:44] Diego: `X-Timestamp` para detectar repetição.
- `src/shared/logger/index.ts`: campos que o logger esconde hoje.
- `src/modules/users/user.service.ts`: senhas guardadas só como hash.
