# Tabela credito.transacao

Movimentação das contas (extrato). Grão: uma linha por transação. 1.056.320 linhas, de jan/1993 a dez/1998. Valores em Kč.

| coluna | tipo | significado |
|---|---|---|
| transacao_id | integer, PK | identificador |
| conta_id | integer, FK → credito.conta | conta movimentada |
| data | date | data da transação |
| sentido | text | 'entrada' (crédito) ou 'saída' (débito) |
| operacao | text | 'depósito em dinheiro', 'saque em dinheiro', 'saque com cartão', 'transferência enviada', 'transferência recebida'; NULL nos juros creditados |
| valor | numeric | valor da transação, sempre positivo; o sentido diz se entra ou sai |
| saldo | numeric | saldo da conta depois da transação (pode ser negativo) |
| categoria | text | 'aposentadoria', 'contas da casa', 'juros de saldo negativo', 'juros recebidos', 'parcela de empréstimo', 'seguro', 'tarifa' ou NULL |

Tabela grande: sempre filtre por conta_id e/ou data. Há índice em (conta_id, data).
Saldo de uma conta numa data = saldo da última transação até aquela data.
