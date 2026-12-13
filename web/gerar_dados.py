"""Gera web/dados.js para a página de demonstração (busca ao vivo e avaliação)."""
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from agente import busca  # noqa: E402
from agente.executor import conectar, executar  # noqa: E402
from agente.seguranca import validar  # noqa: E402

trechos = busca.carregar_trechos()
b = busca.Buscador(usar_embeddings=False)
perguntas = json.loads((RAIZ / "avaliacao" / "perguntas.json").read_text(encoding="utf-8"))
avaliacao = json.loads((RAIZ / "avaliacao" / "resultado.json").read_text(encoding="utf-8"))

con = conectar()
for p in perguntas:
    p["resultado"] = executar(validar(p["sql"]), con)
    det = next(d for d in avaliacao["busca"]["detalhes"] if d["id"] == p["id"])
    p["recuperados"], p["posicao"] = det["recuperados"], det["posicao"]

dados = {
    "trechos": [{"id": t["id"], "titulo": t["titulo"], "texto": t["texto"],
                 "tf": dict(Counter(busca.tokens(t["texto"])))} for t in trechos],
    "idf": b.bm25.idf, "media": b.bm25.media,
    "stopwords": sorted(busca.STOPWORDS), "sinonimos": busca.SINONIMOS,
    "perguntas": perguntas,
    "metricas": {k: avaliacao["busca"][k] for k in ("acerto_3", "acerto_6", "mrr")},
    "travas": avaliacao["travas"],
}
(RAIZ / "web" / "dados.js").write_text("window.AGENTE = " + json.dumps(dados, ensure_ascii=False) + ";\n", encoding="utf-8")
print("trechos:", len(trechos), "| perguntas:", len(perguntas))
