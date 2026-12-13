# Métricas oficiais

Definições únicas das métricas de crédito. O agente deve usar exatamente estas fórmulas.

## Taxa de inadimplência
Percentual de empréstimos inadimplentes (status B ou D) sobre o total concedido no recorte.
Fórmula: ROUND(100.0 * AVG(inadimplente::INT), 1). Nunca compare só a quantidade de inadimplentes entre grupos de tamanhos diferentes.
Fonte: credito.emprestimo ou analytics.emprestimo_completo.

## Carteira (valor concedido)
Soma do valor emprestado: SUM(valor), em coroas tchecas (Kč). Para mostrar em milhões: ROUND(SUM(valor) / 1e6, 1).

## Ticket médio
Valor médio por empréstimo: ROUND(AVG(valor), 0), em Kč.

## Quantidade de empréstimos (concessões)
COUNT(*) em credito.emprestimo. Contratos ativos: WHERE contrato_ativo. Encerrados: WHERE NOT contrato_ativo.

## Comprometimento de renda
Parcela dividida pela renda mensal estimada (entradas médias por mês nos 90 dias antes da concessão).
Coluna pronta: analytics.emprestimo_completo.comprometimento_renda (fração: 0.20 = 20%). Pode ser NULL quando não houve entradas.

## Saldo mínimo antes da concessão
Menor saldo da conta nos 90 dias anteriores ao empréstimo: analytics.emprestimo_completo.saldo_minimo_90d. Saldo negativo indica cheque especial.

## Safra
Período de concessão do empréstimo. Safra anual: EXTRACT(YEAR FROM data_concessao). Safra trimestral: coluna safra_trimestre da view.
Safras recentes tiveram menos tempo para atrasar (base termina em 31/12/1998): compare com cuidado.

## Faixas (quartis)
Para dividir uma medida contínua em 4 grupos de mesmo tamanho use NTILE(4) OVER (ORDER BY medida). Quartil 1 = menores valores.

## Idade do cliente
Idade na concessão: analytics.emprestimo_completo.idade_na_concessao. Faixas sugeridas: até 30, 31 a 45, 46 a 60, acima de 60.
