# View analytics.emprestimo_completo

Visão analítica pronta: um empréstimo por linha, já com titular, região e comportamento da conta nos 90 dias antes da concessão.
É a melhor fonte para perguntas que cruzam empréstimo com idade, sexo, região, desemprego, saldo, renda, comprometimento ou cartão.
Grão: uma linha por empréstimo (682 linhas). Tem todas as colunas de credito.emprestimo mais:

| coluna | tipo | significado |
|---|---|---|
| safra_trimestre | date | primeiro dia do trimestre da concessão (safra trimestral) |
| cliente_id | integer | titular da conta |
| sexo | char(1) | 'M' masculino ou 'F' feminino, do titular |
| idade_na_concessao | integer | idade do titular, em anos, na data da concessão |
| regiao | text | região do distrito da conta: Prague, central Bohemia, south Bohemia, west Bohemia, north Bohemia, east Bohemia, south Moravia, north Moravia |
| salario_medio_distrito | integer | salário médio do distrito da conta, em Kč |
| desemprego_distrito | numeric | taxa de desemprego do distrito em 1996, em % |
| data_abertura | date | data de abertura da conta |
| dias_conta_antes_emprestimo | integer | dias entre a abertura da conta e a concessão (tempo de relacionamento) |
| saldo_minimo_90d | numeric | menor saldo da conta nos 90 dias antes da concessão |
| saldo_medio_90d | numeric | saldo médio nos 90 dias antes da concessão |
| entradas_mes_90d | numeric | média mensal de entradas (créditos) nos 90 dias antes: aproxima a renda |
| transacoes_90d | bigint | quantidade de transações nos 90 dias antes |
| comprometimento_renda | numeric | parcela ÷ entradas_mes_90d (fração; 0.20 = 20% da renda) |
| tem_cartao | boolean | true se a conta tinha cartão emitido antes da concessão |

Todas as medidas de comportamento usam só dados de antes da concessão, para não haver vazamento de informação.
