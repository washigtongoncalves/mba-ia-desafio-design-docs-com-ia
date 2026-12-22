# ADR-005: HMAC-SHA256 com secret por endpoint e rotação de 24 horas

- **Status:** Aceito
- **Data:** quinta-feira (data não informada na transcrição). Registrado em 22/12/2026
- **Decisores:** Sofia propôs e fechou, com apoio de Diego
- **ADRs relacionados:** [ADR-006](./ADR-006-reuso-dos-padroes-do-projeto.md) (o logger reaproveitado ainda não esconde a secret)

## Contexto

As entregas levam dados de pedidos para endereços fora da nossa infraestrutura. O cliente precisa confirmar que a chamada veio da plataforma e que ninguém alterou o conteúdo no caminho.

Secrets vazam: um cliente já expôs a dele no log da própria aplicação. O desenho precisa limitar o estrago e permitir a troca.

## Decisão

Assinamos o corpo de cada entrega com HMAC-SHA256 e enviamos a assinatura no header `X-Signature`. O cliente refaz a conta e compara.

Cada webhook (o "endpoint" na fala da reunião) tem sua própria secret, gerada pela plataforma e devolvida na criação. O cliente pode pedir uma nova pela API. Depois da rotação, a secret antiga continua válida por 24 horas, para dar tempo de migrar.

HMAC-SHA256 foi escolhido por ser o padrão de mercado, com biblioteca disponível para qualquer cliente.

## Alternativas Consideradas

### ADR-005-ALT-01: Uma secret global da plataforma
- **Prós:** uma só chave para guardar e trocar (inferido)
- **Contras:** se ela vaza, todos os clientes ficam expostos
- **Por que não:** a secret por webhook limita o vazamento a um cadastro

## Consequências

### Positivas
- O cliente consegue confirmar a origem e a integridade de cada entrega.
- Um vazamento atinge um webhook, não a plataforma inteira.
- O cliente tem 24 horas para trocar a secret sem parar a integração, desde que as entregas continuem válidas para a secret antiga. Como fazer isso está nos pontos em aberto.

### Negativas
- A plataforma precisa guardar o valor original de cada secret, porque sem ele não consegue assinar. Um hash, como o usado nas senhas, não serve (inferido).
- Uma secret vazada continua valendo por até 24 horas depois da rotação (inferido).
- Por 24 horas, a plataforma lida com duas secrets do mesmo webhook.

**Trade-off:** aceitamos guardar e girar uma secret por webhook, com uma janela de 24 horas de convivência, em troca de isolar vazamentos e não derrubar a integração do cliente.

## Pontos em aberto

- **`X-Timestamp` fora da assinatura.** Diego incluiu esse header para o cliente detectar replay attack. Como a assinatura cobre só o corpo, um atacante pode trocar o horário sem invalidá-la. É o ponto mais urgente: mudar o que se assina depois quebra os clientes já integrados.
- **Vazamento confirmado.** A reunião não previu uma troca imediata, sem as 24 horas.
- **Assinatura durante a rotação.** Não foi dito com qual secret assinar. Proposta a confirmar: enviar as duas assinaturas no `X-Signature`.
- **Como guardar a secret.** Não foi discutido. Proposta a confirmar: cifrada, com chave própria em variável de ambiente.
- **Secret no log.** O logger atual não esconde campos chamados `secret` (`src/shared/logger/index.ts`).

Proposta: Sofia decidir o primeiro antes do início do código, porque a revisão de segurança que ela pediu só acontece no fim, antes do deploy. Os demais podem ir para essa revisão.

## Referências

- [09:19] Sofia: necessidade de validar origem e integridade
- [09:20] Sofia: HMAC-SHA256 e o header `X-Signature`
- [09:21] Sofia: secret única por endpoint e rotação com 24 horas
- [09:22] Diego: cliente que vazou a secret em log
- [09:22] Sofia: decisão fechada
- [09:31] Marcos: secret gerada pela plataforma e devolvida na criação
- [09:44] Diego: finalidade do `X-Timestamp`
- [09:46] Sofia: revisão de segurança antes do deploy
- [09:47] Larissa: a revisão fica no fim das três sprints
- `src/shared/logger/index.ts`: lista de campos escondidos no log
