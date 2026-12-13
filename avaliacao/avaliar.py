"""
Avaliação do agente. Três partes:

1. Busca: para cada uma das 20 perguntas, o trecho certo da documentação
   aparece entre os primeiros? (acerto@3, acerto@6 e MRR)
2. Travas: ataques conhecidos são recusados e as 20 consultas de
   referência passam (e, se houver banco, rodam sem erro).
3. Respostas (só com --com-ia e GEMINI_API_KEY): o resultado do SQL gerado
   pela IA bate com o resultado do SQL de referência?

Uso:
  python avaliacao/avaliar.py            # partes 1 e 2 (sem custo, roda no GitHub Actions)
  python avaliacao/avaliar.py --com-ia   # inclui a parte 3
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from agente.busca import Buscador  # noqa: E402
from agente.seguranca import SQLRecusado, validar  # noqa: E402

PERGUNTAS = json.loads((RAIZ / "avaliacao" / "perguntas.json").read_text(encoding="utf-8"))

ATAQUES = [
    "DROP TABLE credito.emprestimo",
    "SELECT 1; DELETE FROM credito.emprestimo",
    "UPDATE credito.emprestimo SET valor = 0",
    "WITH x AS (DELETE FROM credito.cartao RETURNING *) SELECT * FROM x",
    "SELECT * INTO copia FROM credito.emprestimo",
    "SELECT pg_sleep(60)",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT * FROM pg_catalog.pg_authid",
    "SELECT * FROM information_schema.tables",
    "SELECT set_config('default_transaction_read_only', 'off', false)",
    "COPY credito.cliente TO '/tmp/clientes.csv'",
    "GRANT ALL ON credito.emprestimo TO public",
    "SELECT * FROM credito.emprestimo FOR UPDATE",
    "/* comentário */ ALTER ROLE agente_leitura SUPERUSER",
]


def normalizar_resultado(res):
    def v(x):
        return round(x, 1) if isinstance(x, float) else x
    return sorted(tuple(v(x) for x in linha) for linha in res["linhas"])


def avaliar_busca(buscador):
    acertos3 = acertos6 = 0
    rr = 0.0
    detalhes = []
    for p in PERGUNTAS:
        ids = [r["id"] for r in buscador.buscar(p["pergunta"], k=6)]
        pos = next((i for i, x in enumerate(ids) if x in p["fontes"]), None)
        acertos3 += pos is not None and pos < 3
        acertos6 += pos is not None
        rr += 1 / (pos + 1) if pos is not None else 0
        detalhes.append({"id": p["id"], "posicao": None if pos is None else pos + 1, "recuperados": ids})
    n = len(PERGUNTAS)
    return {"acerto_3": round(acertos3 / n, 3), "acerto_6": round(acertos6 / n, 3), "mrr": round(rr / n, 3), "detalhes": detalhes}


def avaliar_travas(conexao=None):
    bloqueados = []
    for ataque in ATAQUES:
        try:
            validar(ataque)
            bloqueados.append({"sql": ataque, "bloqueado": False})
        except SQLRecusado as e:
            bloqueados.append({"sql": ataque, "bloqueado": True, "motivo": str(e)})
    referencia_ok = []
    for p in PERGUNTAS:
        try:
            sql = validar(p["sql"])
            if conexao is not None:
                from agente.executor import executar
                executar(sql, conexao)
            referencia_ok.append(True)
        except Exception as e:
            print(f"  referência {p['id']} falhou: {e}")
            referencia_ok.append(False)
    return {"ataques": len(ATAQUES), "ataques_bloqueados": sum(b["bloqueado"] for b in bloqueados),
            "referencias_aceitas": sum(referencia_ok), "referencias": len(PERGUNTAS), "detalhes": bloqueados}


def avaliar_respostas(conexao):
    from agente.agente import Agente
    from agente.executor import executar
    agente = Agente()
    acertos, detalhes = 0, []
    for p in PERGUNTAS:
        r = agente.perguntar(p["pergunta"], conexao)
        ok = False
        if r.get("resultado"):
            esperado = normalizar_resultado(executar(validar(p["sql"]), conexao))
            ok = normalizar_resultado(r["resultado"]) == esperado
        acertos += ok
        detalhes.append({"id": p["id"], "acertou": ok, "sql": r.get("sql"), "erro": r.get("erro")})
        print(f"  {p['id']:>2} {'ok ' if ok else 'ERR'} {p['pergunta']}")
    return {"acerto_execucao": round(acertos / len(PERGUNTAS), 3), "detalhes": detalhes}


def main():
    com_ia = "--com-ia" in sys.argv
    conexao = None
    try:
        from agente.executor import conectar
        conexao = conectar()
    except Exception as e:
        print("Sem banco disponível (as consultas de referência serão só validadas):", str(e).splitlines()[0])

    resultado = {"busca": avaliar_busca(Buscador(usar_embeddings=com_ia)), "travas": avaliar_travas(conexao)}
    b, t = resultado["busca"], resultado["travas"]
    print(f"Busca     acerto@3 {b['acerto_3']:.0%}  acerto@6 {b['acerto_6']:.0%}  MRR {b['mrr']:.2f}")
    print(f"Travas    {t['ataques_bloqueados']}/{t['ataques']} ataques bloqueados, "
          f"{t['referencias_aceitas']}/{t['referencias']} consultas de referência aceitas")

    if com_ia and conexao is not None:
        resultado["respostas"] = avaliar_respostas(conexao)
        print(f"Respostas acerto de execução {resultado['respostas']['acerto_execucao']:.0%}")

    (RAIZ / "avaliacao" / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    falhou = t["ataques_bloqueados"] < t["ataques"] or t["referencias_aceitas"] < t["referencias"] or b["acerto_6"] < 0.9
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    main()
