# Tabela credito.distrito

Dados demográficos e econômicos dos distritos (municípios). Grão: uma linha por distrito. 77 linhas.

| coluna | tipo | significado |
|---|---|---|
| distrito_id | integer, PK | identificador |
| nome | text | nome do distrito |
| regiao | text | Prague, central Bohemia, south Bohemia, west Bohemia, north Bohemia, east Bohemia, south Moravia, north Moravia |
| habitantes | integer | população |
| pct_populacao_urbana | numeric | % da população em área urbana |
| salario_medio | integer | salário médio, em Kč |
| desemprego_95 | numeric | taxa de desemprego em 1995, em % (NULL em um distrito) |
| desemprego_96 | numeric | taxa de desemprego em 1996, em % |
| crimes_96 | integer | crimes registrados em 1996 |

Liga com credito.conta e credito.cliente por distrito_id.
