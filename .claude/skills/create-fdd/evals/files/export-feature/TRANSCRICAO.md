# Reunião: Exportação de pedidos

**Data:** terça-feira, 14:00
**Participantes:** Paula (Product Manager), Rafael (Tech Lead), Ivo (Engenheiro), Carla (Segurança)

---

[14:00] Paula: Oi, gente. O financeiro pediu uma forma de exportar pedidos. Hoje a Denise copia pedido por pedido da tela pra uma planilha, leva umas três horas toda sexta.

[14:01] Rafael: Três horas? E o que resolveria pra ela?

[14:01] Paula: Ela me disse que se conseguir gerar o arquivo da semana em menos de 10 minutos já muda a vida dela. Ela queria em Excel e em PDF.

[14:02] Rafael: PDF não faz sentido pra dado tabular, corta. Excel dá mais trabalho. Eu iria de CSV agora, que abre no Excel de qualquer jeito.

[14:02] Paula: CSV resolve. O Excel nativo deixa pra uma próxima fase.

[14:03] Ivo: Os filtros eu reaproveito da listagem de pedidos. Ela já filtra por status, cliente, período e valor mínimo.

[14:03] Rafael: Perfeito, mesmos filtros da listagem então.

[14:04] Ivo: Limite de linhas? Senão alguém exporta a base inteira.

[14:04] Rafael: Põe 50 mil.

[14:05] Ivo: 50 mil com os itens junto vai pesar na memória da API. Eu ficaria em 20 mil.

[14:05] Rafael: Tá, 20 mil. Passou disso, recusa e pede pra restringir o período.

[14:06] Paula: E se demorar, a tela fica travada?

[14:06] Ivo: Não, a gente gera em segundo plano. A pessoa pede a exportação, recebe um identificador e consulta se já ficou pronta.

[14:07] Rafael: Isso. Exportação assíncrona. Gerar na própria requisição ia estourar timeout nos arquivos grandes.

[14:08] Carla: Quem vai poder exportar? Isso é dado de cliente saindo do sistema. Por mim, só ADMIN.

[14:08] Paula: A Denise é OPERATOR. Se for só ADMIN ela não consegue usar.

[14:09] Carla: Então OPERATOR exporta, mas sem o documento do cliente. Só ADMIN recebe o arquivo com o documento.

[14:09] Paula: Ela não usa o documento, tá ótimo.

[14:10] Carla: E quero registro de quem exportou, quando e com quais filtros.

[14:10] Rafael: Fechado. O arquivo a gente guarda por 24 horas e depois apaga.

[14:11] Carla: Bom. E o link de download?

[14:11] Ivo: Link temporário, com validade de 48 horas.

[14:12] Carla: Ok, desde que precise estar autenticado pra baixar.

[14:12] Paula: Dava pra agendar? Tipo toda sexta de manhã o arquivo já estar pronto.

[14:13] Rafael: Não sei, precisa pensar. Vamos ver o uso primeiro e depois a gente decide.

[14:13] Paula: Tá. E tem que ser rápido, viu.

[14:14] Rafael: Ivo, consegue em uma sprint?

[14:14] Ivo: Consigo, contando os testes de integração junto dos que já existem de pedidos.

[14:15] Rafael: Fechado então. Resumo: CSV, assíncrono, limite de 20 mil linhas, OPERATOR sem documento, auditoria. Valeu.

[14:15] *Carla saiu.*

[14:16] Paula: Ah, Ivo, uma coisa: a Denise pediu ponto e vírgula como separador, porque o Excel dela é em português.

[14:16] Ivo: Tranquilo, ponto e vírgula.

[14:16] *Fim da call.*
