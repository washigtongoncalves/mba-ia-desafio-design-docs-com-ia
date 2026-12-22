# Notificação de Pedidos

Contexto que avisa as empresas clientes quando o status de um pedido delas muda na plataforma.

## Language

### Pessoas e empresas

**Cliente**:
A empresa que faz pedidos na plataforma e recebe as notificações.
_Avoid_: customer (em texto corrido), usuário, comprador

**Usuário**:
A pessoa ou sistema que acessa a API com credenciais próprias.
_Avoid_: cliente, operador (é só um dos papéis)

### Notificação

**Webhook**:
O cadastro que um cliente mantém para ser notificado: o endereço, a secret e os status que ele quer receber.
_Avoid_: endpoint, assinatura, inscrição, notificação

**Evento**:
O fato de um pedido ter mudado de um status para outro. A criação do pedido não é um evento.
_Avoid_: mensagem, notificação, webhook

**Entrega**:
O envio de um evento a um webhook, desde a primeira tentativa até o sucesso ou a falha definitiva. Se o webhook é desativado ou removido, a entrega é cancelada (proposta).
_Avoid_: envio, disparo, chamada

**Tentativa**:
Cada chamada feita ao endereço do webhook dentro de uma entrega.
_Avoid_: envio, entrega

**Retentativa**:
Uma tentativa feita depois que a primeira falhou. Uma entrega tem no máximo 5 retentativas, ou seja, 6 tentativas ao todo (leitura a confirmar pela equipe). O reprocessamento recomeça a contagem (proposta).
_Avoid_: retry (em texto corrido), reenvio

**DLQ** (dead letter queue):
O conjunto das entregas que falharam em definitivo e aguardam a decisão de um administrador.
_Avoid_: fila de erros, dead letter (em texto corrido)

**Reprocessamento**:
O pedido de um administrador para que uma entrega da DLQ volte a ser tentada. O evento é o mesmo.
_Avoid_: replay (em texto corrido), retentativa

### Segurança

**Secret**:
A chave que só a plataforma e o cliente conhecem, única por webhook, usada para provar a origem de cada entrega.
_Avoid_: senha, token, chave de API

**Rotação**:
A troca da secret de um webhook por outra, com um período de 24 horas em que as duas valem.
_Avoid_: renovação, reset
