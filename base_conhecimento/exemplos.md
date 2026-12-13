# Exemplos de consultas validadas

Consultas escritas e revisadas por um analista. Servem de modelo de estilo e de lógica para o agente.

## Panorama da carteira
Pergunta: quantos empréstimos, quanto dinheiro e quanto está inadimplente?

```sql
SELECT
    status,
    inadimplente,
    COUNT(*)                                                    AS emprestimos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)          AS pct_emprestimos,
    ROUND(SUM(valor))                                           AS valor_total,
    ROUND(100.0 * SUM(valor) / SUM(SUM(valor)) OVER (), 1)      AS pct_valor,
    ROUND(AVG(valor))                                           AS ticket_medio
FROM credito.emprestimo
GROUP BY status, inadimplente
ORDER BY inadimplente, emprestimos DESC;
```

## Inadimplência por safra (ano de concessão)
Pergunta: as safras mais novas são realmente melhores?

```sql
SELECT
    EXTRACT(YEAR FROM data_concessao)::INT                       AS safra,
    COUNT(*)                                                      AS concedidos,
    SUM(inadimplente::INT)                                        AS inadimplentes,
    ROUND(100.0 * AVG(inadimplente::INT), 1)                      AS taxa_inadimplencia,
    ROUND(AVG(DATE '1998-12-31' - data_concessao) / 30.0)::INT    AS meses_de_maturacao_medio
FROM credito.emprestimo
GROUP BY 1
ORDER BY 1;
```

## Saldo mínimo nos 90 dias antes do empréstimo
Pergunta: o comportamento da conta antes da concessão avisa o risco?

```sql
WITH quartis AS (
    SELECT *, NTILE(4) OVER (ORDER BY saldo_minimo_90d) AS quartil
    FROM analytics.emprestimo_completo
)
SELECT
    quartil,
    ROUND(MIN(saldo_minimo_90d))                AS saldo_min_de,
    ROUND(MAX(saldo_minimo_90d))                AS saldo_min_ate,
    COUNT(*)                                    AS emprestimos,
    ROUND(100.0 * AVG(inadimplente::INT), 1)    AS taxa_inadimplencia
FROM quartis
GROUP BY quartil
ORDER BY quartil;
```

## Comprometimento de renda
Pergunta: quanto da entrada mensal a parcela consome, e isso pesa?

```sql
WITH quartis AS (
    SELECT *, NTILE(4) OVER (ORDER BY comprometimento_renda) AS quartil
    FROM analytics.emprestimo_completo
    WHERE comprometimento_renda IS NOT NULL
)
SELECT
    quartil,
    ROUND(100 * MIN(comprometimento_renda))      AS comprometimento_de_pct,
    ROUND(100 * MAX(comprometimento_renda))      AS comprometimento_ate_pct,
    COUNT(*)                                     AS emprestimos,
    ROUND(100.0 * AVG(inadimplente::INT), 1)     AS taxa_inadimplencia
FROM quartis
GROUP BY quartil
ORDER BY quartil;
```

## Região e desemprego
Pergunta: clientes de regiões com mais desemprego atrasam mais?

```sql
WITH por_regiao AS (
    SELECT
        regiao,
        COUNT(*)                                   AS emprestimos,
        ROUND(100.0 * AVG(inadimplente::INT), 1)   AS taxa_inadimplencia,
        ROUND(AVG(desemprego_distrito), 2)         AS desemprego_medio
    FROM analytics.emprestimo_completo
    GROUP BY regiao
)
SELECT
    p.*,
    (SELECT ROUND(CORR(desemprego_distrito, inadimplente::INT)::NUMERIC, 3)
       FROM analytics.emprestimo_completo)          AS correlacao_geral
FROM por_regiao p
ORDER BY taxa_inadimplencia DESC;
```

## Perfil do titular: idade e sexo
Pergunta: o perfil demográfico separa bons e maus pagadores?

```sql
SELECT
    CASE WHEN GROUPING(faixa_idade) = 0 THEN 'idade' ELSE 'sexo' END   AS corte,
    COALESCE(faixa_idade, sexo)                                         AS grupo,
    COUNT(*)                                                            AS emprestimos,
    ROUND(100.0 * AVG(inadimplente::INT), 1)                            AS taxa_inadimplencia
FROM (
    SELECT *,
           CASE
               WHEN idade_na_concessao < 25 THEN '1. até 24'
               WHEN idade_na_concessao < 35 THEN '2. 25 a 34'
               WHEN idade_na_concessao < 45 THEN '3. 35 a 44'
               WHEN idade_na_concessao < 55 THEN '4. 45 a 54'
               ELSE                              '5. 55 ou mais'
           END AS faixa_idade
    FROM analytics.emprestimo_completo
) base
GROUP BY GROUPING SETS ((faixa_idade), (sexo))
ORDER BY corte, grupo;
```

## Ter cartão protege contra inadimplência?
Pergunta: clientes com cartão atrasam menos?

```sql
WITH cartao_qualquer_data AS (
    SELECT DISTINCT v.conta_id
    FROM credito.cartao ca JOIN credito.vinculo v USING (vinculo_id)
)
SELECT 'qualquer data (errado)'                          AS versao,
       (q.conta_id IS NOT NULL)                          AS tem_cartao,
       COUNT(*)                                          AS emprestimos,
       ROUND(100.0 * AVG(e.inadimplente::INT), 1)        AS taxa_inadimplencia
FROM credito.emprestimo e
LEFT JOIN cartao_qualquer_data q USING (conta_id)
GROUP BY 2
UNION ALL
SELECT 'antes do empréstimo (certo)', tem_cartao, COUNT(*), ROUND(100.0 * AVG(inadimplente::INT), 1)
FROM analytics.emprestimo_completo
GROUP BY tem_cartao
ORDER BY versao DESC, tem_cartao;
```

## Movimento mensal das contas
Pergunta: como evoluíram as entradas e saídas do banco ao longo do tempo?

```sql
WITH mensal AS (
    SELECT
        DATE_TRUNC('month', data)::DATE                         AS mes,
        SUM(valor) FILTER (WHERE sentido = 'entrada')           AS entradas,
        SUM(valor) FILTER (WHERE sentido = 'saída')             AS saidas,
        COUNT(DISTINCT conta_id)                                AS contas_ativas
    FROM credito.transacao
    GROUP BY 1
)
SELECT
    mes,
    ROUND(entradas)                                                                  AS entradas,
    ROUND(saidas)                                                                    AS saidas,
    contas_ativas,
    ROUND(100.0 * (entradas / LAG(entradas) OVER (ORDER BY mes) - 1), 1)            AS var_entradas_pct,
    ROUND(AVG(entradas) OVER (ORDER BY mes ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)) AS media_movel_3m
FROM mensal
ORDER BY mes;
```

## Simulação de política de crédito
Pergunta: se o banco usasse duas regras simples na aprovação, quantos

```sql
WITH decisao AS (
    SELECT *,
           CASE
               WHEN saldo_minimo_90d < 10000 OR comprometimento_renda > 0.20 THEN 'reprovaria'
               ELSE 'aprovaria'
           END AS decisao
    FROM analytics.emprestimo_completo
)
SELECT
    decisao,
    COUNT(*)                                          AS emprestimos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_carteira,
    SUM(inadimplente::INT)                            AS inadimplentes,
    ROUND(100.0 * SUM(inadimplente::INT)
          / SUM(SUM(inadimplente::INT)) OVER (), 1)   AS pct_dos_inadimplentes,
    ROUND(100.0 * AVG(inadimplente::INT), 1)          AS taxa_inadimplencia
FROM decisao
GROUP BY decisao
ORDER BY decisao;
```
