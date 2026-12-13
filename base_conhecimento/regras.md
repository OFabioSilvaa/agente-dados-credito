# Regras de negócio e de consulta

## Moeda e período
Todos os valores estão em coroa tcheca (Kč). A base cobre transações de 1993 a 1998; empréstimos concedidos entre jul/1993 e dez/1998.
Datas "de hoje" não existem nesta base: a data de referência do fim da base é 1998-12-31.

## Sem vazamento de informação
Em análises de risco, use apenas dados de antes da data de concessão. As colunas de comportamento da view analytics.emprestimo_completo já respeitam isso.
Ao calcular algo da tabela de transações para um empréstimo, filtre t.data < e.data_concessao.

## Titular da conta
Cada conta tem um titular e pode ter dependentes em credito.vinculo. Para características do cliente de um empréstimo, use o titular (tipo = 'titular'), como faz a view.

## Status do empréstimo
A = encerrado em dia, B = encerrado inadimplente, C = ativo em dia, D = ativo em atraso.
Inadimplente = B ou D (coluna inadimplente). Ativo = C ou D (coluna contrato_ativo).

## Região
A coluna regiao usa os nomes originais em inglês: Prague, central Bohemia, south Bohemia, west Bohemia, north Bohemia, east Bohemia, south Moravia, north Moravia.
Praga é 'Prague'. Morávia do Sul é 'south Moravia'.

## Boas práticas de SQL
Só consultas de leitura (SELECT ou WITH). Use os schemas credito e analytics.
Prefira a view analytics.emprestimo_completo para perguntas por empréstimo. Arredonde percentuais com ROUND(..., 1).
Dê nomes claros às colunas do resultado, em português e sem acento (ex.: taxa_inadimplencia).
