# Tabela credito.cliente

Clientes (pessoas). Grão: uma linha por cliente. 5.369 linhas.

| coluna | tipo | significado |
|---|---|---|
| cliente_id | integer, PK | identificador do cliente |
| sexo | char(1) | 'M' masculino ou 'F' feminino |
| data_nascimento | date | data de nascimento |
| distrito_id | integer, FK → credito.distrito | distrito onde o cliente mora |

O cliente não liga direto na conta: o caminho é credito.vinculo (cliente_id, conta_id). Para idade numa data, use AGE(data, data_nascimento).
