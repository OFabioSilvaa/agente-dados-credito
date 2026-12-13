# Tabela credito.vinculo

Relação entre cliente e conta (disposição). Grão: uma linha por par cliente × conta. 5.369 linhas.

| coluna | tipo | significado |
|---|---|---|
| vinculo_id | integer, PK | identificador do vínculo |
| cliente_id | integer, FK → credito.cliente | cliente |
| conta_id | integer, FK → credito.conta | conta |
| tipo | text | 'titular' (dono da conta) ou 'dependente' |

Toda conta tem exatamente um titular. Para não duplicar contas ao juntar com cliente, filtre tipo = 'titular'.
Cartões são emitidos para um vínculo (credito.cartao.vinculo_id).
