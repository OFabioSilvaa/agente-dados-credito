# Agente de Dados de Crédito

**Pergunta em português → SQL seguro → resposta com fonte.** Um agente de IA generativa com RAG que lê a
documentação de dados, escreve a consulta com o Gemini, passa por três travas de segurança, consulta um
PostgreSQL só de leitura e explica o resultado citando os documentos usados.

**[Ver a demonstração](https://ofabiosilvaa.github.io/agente-dados-credito/)**: busca ao vivo, as 20 perguntas de avaliação e as travas.

![Busca do agente](docs/agente.png)

## Resultados da avaliação

| o que foi medido | resultado |
|---|---|
| Documento certo entre os 6 trechos recuperados (20 perguntas) | **100%** |
| Documento certo entre os 3 primeiros | **90%** (MRR 0,84) |
| Ataques de SQL bloqueados (DROP, DELETE em CTE, `pg_sleep`, `pg_catalog`, `SELECT INTO`…) | **14 de 14** |
| Consultas de referência aceitas pelas travas e executadas | **20 de 20** |

A avaliação roda sozinha no GitHub Actions a cada mudança (`.github/workflows/testes.yml`). Com a chave do
Gemini, `python avaliacao/avaliar.py --com-ia` mede também o **acerto de execução**: se o resultado do SQL
da IA é igual ao do SQL de referência.

## Como funciona

```
pergunta ─▶ busca (BM25 + embeddings) ─▶ Gemini escreve o SQL ─▶ travas ─▶ PostgreSQL (só leitura) ─▶ resposta + fontes
                 ▲                                                    │
       base_conhecimento/                              erro de banco volta 1 vez para a IA corrigir
  (9 tabelas, métricas, regras, exemplos)
```

| pasta / arquivo | papel |
|---|---|
| `base_conhecimento/` | dicionário das 9 tabelas, métricas oficiais, regras de negócio e 9 consultas validadas |
| `agente/busca.py` | o "R" do RAG: corta a documentação em trechos e busca com BM25; com chave, funde com embeddings (RRF) |
| `agente/seguranca.py` | trava 1: só um `SELECT`/`WITH`, schemas `credito` e `analytics`, sem funções perigosas, máximo de 500 linhas |
| `sql/usuario_leitura.sql` | trava 2: usuário do banco que só tem `SELECT` |
| `agente/executor.py` | trava 3: transação `READ ONLY` com tempo limite de 15 s |
| `agente/agente.py` | orquestra tudo, com autocorreção e modo sem IA |
| `app.py` | interface em Streamlit |
| `avaliacao/` | 20 perguntas com SQL de referência, 14 ataques e o script de avaliação |
| `testes/` | testes do fluxo com a IA simulada (autocorreção e IA "maliciosa" barrada) |

## Decisões e alternativas descartadas

- **Texto para SQL, não só RAG em documentos.** Pergunta de negócio pede número; o número precisa vir do
  banco, não da memória do modelo. O RAG serve para o modelo saber *quais* tabelas e fórmulas usar.
- **BM25 antes de embeddings.** Nomes de coluna e de métrica são palavras exatas, e BM25 acerta isso sem
  custo, sem internet e de forma explicável. Embeddings (gemini-embedding-001) entram quando há chave para
  pegar sinônimos, e as duas listas são fundidas por Reciprocal Rank Fusion. Descartei um banco vetorial
  (Chroma, pgvector): com 33 trechos, seria infraestrutura sem ganho.
- **Métricas oficiais documentadas.** "Taxa de inadimplência" tem uma fórmula só. O prompt manda copiar a
  fórmula da documentação, o que evita cada resposta calcular de um jeito.
- **Três travas independentes.** Validação de texto pode ter furo; usuário só de leitura e transação
  `READ ONLY` garantem que, mesmo assim, nada é alterado.
- **Autocorreção só para erro de banco, uma vez.** Coluna com nome errado volta para a IA corrigir. Recusa
  da trava não volta: a IA não deve ser ensinada a contorná-la.
- **Modo sem IA.** Sem chave, o agente devolve a consulta validada mais parecida da base de exemplos. O
  projeto roda inteiro de graça e nunca quebra por falta de API.

## Como rodar no seu computador (Windows + VS Code)

1. **Banco de dados.** Monte antes o projeto [analise-credito-sql](https://github.com/OFabioSilvaa/analise-credito-sql):
   ele instala o PostgreSQL, baixa os dados e cria o banco `credito`.
2. **Usuário só de leitura** (uma vez):
   ```bash
   psql -U postgres -d credito -f sql/usuario_leitura.sql
   ```
3. **Dependências:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Chave do Gemini (grátis):** crie em [aistudio.google.com/apikey](https://aistudio.google.com/apikey) e defina no terminal:
   ```powershell
   $env:GEMINI_API_KEY = "sua-chave"
   ```
   Sem a chave o agente funciona no modo sem IA.
5. **Use:**
   ```bash
   python -m agente "Qual região tem a maior taxa de calote?"
   streamlit run app.py
   python avaliacao/avaliar.py --com-ia
   ```

Variáveis opcionais: `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER_AGENTE`, `PGPASSWORD_AGENTE`, `GEMINI_MODEL` (padrão `gemini-2.5-flash`).

## Próximos passos

- Registrar cada pergunta, SQL e avaliação do usuário (útil/não útil) para ampliar o conjunto de testes.
- Medir o acerto de execução por tipo de pergunta (agregação, filtro, janela) para saber onde o agente erra.
- Levar a mesma arquitetura para o Power BI/Looker, como na fase de IA generativa da pós em Data Analytics.

---
Dados públicos do banco tcheco Berka (PKDD'99). Projeto de Fábio Silva · [portfólio](https://fabio-silva-portfolio.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/f%C3%A1bio-andre-silva/)
