"""
O agente: pergunta em português -> busca na documentação -> SQL -> travas
-> PostgreSQL -> resposta explicada, com as fontes usadas.

Se o SQL der erro no banco, o agente recebe a mensagem de erro e tenta
corrigir uma vez (autocorreção). Sem GEMINI_API_KEY, entra o modo sem IA:
devolve a consulta validada mais parecida da base de exemplos.
"""
import re
import time

from . import llm
from .busca import Buscador
from .executor import executar
from .seguranca import SQLRecusado, validar

PROMPT_SQL = """Você é um analista de dados sênior de um banco. Escreva UMA consulta PostgreSQL
que responda à pergunta, usando SOMENTE as tabelas, colunas, métricas e regras da documentação abaixo.

Regras:
- Apenas leitura: um único SELECT ou WITH. Schemas permitidos: credito e analytics.
- Use as fórmulas da seção de métricas exatamente como estão.
- Nomes de colunas do resultado em português, sem acento e em snake_case.
- Se a documentação não permitir responder, devolva sql vazio e explique o que falta.

Documentação recuperada:
{contexto}
{erro}
Pergunta: {pergunta}

Responda em JSON: {{"sql": "...", "raciocinio": "uma ou duas frases sobre a lógica usada"}}"""

PROMPT_RESPOSTA = """Pergunta de negócio: {pergunta}
Consulta usada:
{sql}
Resultado (até 30 linhas, colunas {colunas}):
{linhas}

Responda em português, em até 3 frases, como um analista explicando para a gestora.
Cite os números do resultado; não invente nada que não esteja nele. Valores em coroas tchecas (Kč)."""


def _contexto(trechos):
    return "\n\n".join(f"[fonte: {t['id']}]\n{t['texto']}" for t in trechos)


def _sql_do_exemplo(trecho):
    m = re.search(r"```sql\n(.*?)```", trecho["texto"], re.S)
    return m.group(1).strip() if m else None


class Agente:
    def __init__(self, buscador=None, k=6):
        self.buscador = buscador or Buscador()
        self.k = k

    def perguntar(self, pergunta, conexao=None, executar_sql=True):
        inicio = time.time()
        trechos = self.buscador.buscar(pergunta, k=self.k)
        saida = {"pergunta": pergunta, "fontes": [t["id"] for t in trechos], "modo": "IA" if llm.disponivel() else "sem IA"}

        if not llm.disponivel():
            exemplo = next((t for t in trechos if t["id"].startswith("exemplos.md")), None)
            if not exemplo:
                saida.update(sql=None, resposta="Sem IA configurada e nenhum exemplo parecido na base.")
                return saida
            saida["sql"] = _sql_do_exemplo(exemplo)
            saida["raciocinio"] = f"Modo sem IA: usei a consulta validada mais parecida ({exemplo['titulo']})."
        else:
            erro_anterior = ""
            for tentativa in range(2):
                plano = llm.gerar(PROMPT_SQL.format(contexto=_contexto(trechos), pergunta=pergunta, erro=erro_anterior), json_saida=True)
                saida["sql"], saida["raciocinio"] = plano.get("sql", "").strip(), plano.get("raciocinio", "")
                if not saida["sql"] or not executar_sql:
                    break
                try:
                    saida["resultado"] = executar(validar(saida["sql"]), conexao)
                    break
                except SQLRecusado as e:
                    saida.update(erro=f"recusado pelas travas: {e}")
                    break  # não tenta contornar a trava
                except Exception as e:
                    erro_anterior = f"\nA tentativa anterior falhou no banco. SQL:\n{saida['sql']}\nErro: {e}\nCorrija.\n"
                    saida["erro"] = str(e).strip()
                    saida["tentativas"] = tentativa + 2

        if saida["modo"] == "sem IA" and executar_sql:
            try:
                saida["resultado"] = executar(validar(saida["sql"]), conexao)
            except Exception as e:
                saida["erro"] = str(e).strip()

        if "resultado" in saida:
            saida.pop("erro", None)
            r = saida["resultado"]
            if llm.disponivel():
                linhas = "\n".join(str(l) for l in r["linhas"][:30])
                saida["resposta"] = llm.gerar(PROMPT_RESPOSTA.format(pergunta=pergunta, sql=saida["sql"], colunas=r["colunas"], linhas=linhas), temperatura=0.2)
            else:
                saida["resposta"] = f"Consulta de exemplo executada: {len(r['linhas'])} linha(s). Configure a GEMINI_API_KEY para respostas escritas pela IA."
        saida["segundos"] = round(time.time() - inicio, 1)
        return saida
