# Tabela credito.cartao

Cartões emitidos. Grão: uma linha por cartão. 892 linhas.

| coluna | tipo | significado |
|---|---|---|
| cartao_id | integer, PK | identificador do cartão |
| vinculo_id | integer, FK → credito.vinculo | vínculo (cliente × conta) dono do cartão |
| tipo | text | 'junior', 'classic' ou 'gold' |
| data_emissao | date | data de emissão do cartão |

Para chegar na conta: cartao → vinculo (vinculo_id) → conta_id.
