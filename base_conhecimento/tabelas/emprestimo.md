# Tabela credito.emprestimo

Empréstimos concedidos pelo banco. É a tabela central para perguntas de crédito, carteira, concessão e inadimplência (calote, atraso, default).
Grão: uma linha por empréstimo. 682 linhas. Cada conta tem no máximo um empréstimo (conta_id é único).
Período: concessões de jul/1993 a dez/1998. Valores em coroa tcheca (Kč).

| coluna | tipo | significado |
|---|---|---|
| emprestimo_id | integer, PK | identificador do empréstimo |
| conta_id | integer, FK → credito.conta | conta que recebeu o empréstimo |
| data_concessao | date | dia em que o empréstimo foi concedido (data de contratação) |
| valor | numeric | valor emprestado, em Kč |
| prazo_meses | integer | prazo em meses: 12, 24, 36, 48 ou 60 |
| parcela | numeric | valor da prestação mensal, em Kč |
| status_codigo | char(1) | código original: A, B, C ou D |
| status | text | 'encerrado em dia' (A), 'encerrado inadimplente' (B), 'ativo em dia' (C), 'ativo em atraso' (D) |
| contrato_ativo | boolean | true para C e D (contrato ainda correndo) |
| inadimplente | boolean | true para B e D: o cliente deixou de pagar |

Liga com: credito.conta por conta_id. Para dados do cliente, passe por credito.vinculo (tipo = 'titular').
Para análises por empréstimo com cliente, região e comportamento, prefira a view analytics.emprestimo_completo.
