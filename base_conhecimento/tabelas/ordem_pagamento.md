# Tabela credito.ordem_pagamento

Ordens de pagamento permanentes (débito automático). Grão: uma linha por ordem. 6.471 linhas.

| coluna | tipo | significado |
|---|---|---|
| ordem_id | integer, PK | identificador |
| conta_id | integer, FK → credito.conta | conta que paga |
| valor | numeric | valor debitado, em Kč |
| finalidade | text | 'contas da casa', 'parcela de empréstimo', 'seguro', 'leasing' ou 'outros' |
