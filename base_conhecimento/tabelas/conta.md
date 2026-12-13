# Tabela credito.conta

Contas correntes do banco. Grão: uma linha por conta. 4.500 linhas.

| coluna | tipo | significado |
|---|---|---|
| conta_id | integer, PK | identificador da conta |
| distrito_id | integer, FK → credito.distrito | distrito da agência da conta |
| frequencia_extrato | text | 'mensal', 'semanal' ou 'após transação' |
| data_abertura | date | data de abertura da conta |

Liga com: credito.emprestimo, credito.transacao, credito.ordem_pagamento e credito.vinculo por conta_id; credito.distrito por distrito_id.
