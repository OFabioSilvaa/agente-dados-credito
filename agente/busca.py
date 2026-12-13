"""
Busca (o "R" do RAG): encontra os trechos da documentação que ajudam a
responder a pergunta.

Como funciona:
1. Cada arquivo de base_conhecimento/ é cortado em trechos pelos títulos "## ".
   Um arquivo sem "## " (as tabelas) vira um trecho inteiro.
2. Os trechos são indexados com BM25, o algoritmo clássico de busca por
   palavras (é o que motores como Elasticsearch usam por padrão).
3. Se houver GEMINI_API_KEY, a busca também usa embeddings (busca por
   significado) e junta as duas listas com Reciprocal Rank Fusion.

Por que BM25 primeiro: nomes de tabela, coluna e métrica são palavras
exatas ("comprometimento", "safra"). BM25 acerta isso sem custo, sem
internet e de forma explicável. Embeddings entram para pegar sinônimos
("calote" -> inadimplência), e a fusão aproveita o melhor dos dois.
"""
import json
import math
import os
import re
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "base_conhecimento"

STOPWORDS = set("""
a o as os um uma uns umas de do da dos das em no na nos nas por para com sem
e ou que qual quais quanto quantos quanta quantas como onde quando se ao aos
é foi ser sao são tem ter mais menos muito pelo pela pelos pelas entre sobre
isso este esta esse essa cada me meu minha sua seu the of
""".split())

# sinônimos do negócio: a pergunta usa a palavra do dia a dia, a documentação usa o termo técnico
SINONIMOS = {
    "calote": "inadimplencia inadimplente", "atraso": "inadimplencia inadimplente",
    "default": "inadimplencia inadimplente", "caloteiro": "inadimplente",
    "contratacao": "concessao", "contratado": "concessao", "credito": "emprestimo",
    "renda": "entradas comprometimento", "salario": "salario entradas",
    "praga": "prague", "idade": "idade_na_concessao", "estado": "regiao",
    "carteira": "carteira valor", "ticket": "ticket valor",
    "homem": "sexo", "homens": "sexo", "mulher": "sexo", "mulheres": "sexo", "genero": "sexo",
    "tempo": "relacionamento", "antiguidade": "relacionamento", "veterano": "relacionamento",
}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9_]+", texto)


def radical(palavra):
    # stemming bem simples para português: tira plural e terminações comuns
    for fim in ("mentos", "mento", "coes", "cao", "idades", "idade", "ais", "es", "s"):
        if len(palavra) > len(fim) + 3 and palavra.endswith(fim):
            return palavra[: -len(fim)]
    return palavra


def tokens(texto):
    saida = []
    for p in normalizar(texto):
        if p in STOPWORDS:
            continue
        extras = SINONIMOS.get(p, "")
        for q in [p] + extras.split():
            saida.append(radical(q))
            if "_" in q:  # nome de coluna: indexa as partes também
                saida += [radical(x) for x in q.split("_") if x]
    return saida


def carregar_trechos():
    trechos = []
    for arq in sorted(BASE.rglob("*.md")):
        texto = arq.read_text(encoding="utf-8")
        linhas = texto.splitlines()
        titulo = linhas[0].lstrip("# ").strip()
        partes = re.split(r"\n(?=## )", texto)
        rel = arq.relative_to(BASE).as_posix()
        if len(partes) == 1:
            trechos.append({"id": rel, "titulo": titulo, "texto": texto.strip()})
            continue
        for parte in partes[1:]:
            sub = parte.splitlines()[0].lstrip("# ").strip()
            ancora = "-".join(normalizar(sub))
            trechos.append({"id": f"{rel}#{ancora}", "titulo": f"{titulo} › {sub}",
                            "texto": f"{titulo}\n{parte.strip()}"})
    return trechos


class BM25:
    def __init__(self, docs, k1=1.4, b=0.75):
        self.docs = [Counter(tokens(d)) for d in docs]
        self.tam = [sum(c.values()) for c in self.docs]
        self.media = sum(self.tam) / len(self.tam)
        self.k1, self.b = k1, b
        n = len(docs)
        df = Counter(t for c in self.docs for t in c)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def pontuar(self, consulta):
        q = set(tokens(consulta))
        notas = []
        for c, tam in zip(self.docs, self.tam):
            s = 0.0
            for t in q:
                if t in c:
                    tf = c[t]
                    s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * tam / self.media))
            notas.append(s)
        return notas


def _embed(textos, chave, tarefa):
    modelo = os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-001")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:batchEmbedContents"
    corpo = {"requests": [{"model": f"models/{modelo}", "taskType": tarefa,
                           "content": {"parts": [{"text": t[:6000]}]}} for t in textos]}
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": chave})
    with urllib.request.urlopen(req, timeout=60) as r:
        return [e["values"] for e in json.load(r)["embeddings"]]


def _cosseno(a, b):
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


class Buscador:
    def __init__(self, usar_embeddings=None):
        self.trechos = carregar_trechos()
        self.bm25 = BM25([t["texto"] for t in self.trechos])
        chave = os.environ.get("GEMINI_API_KEY")
        self.usar_emb = bool(chave) if usar_embeddings is None else usar_embeddings and bool(chave)
        self.vetores = None
        if self.usar_emb:
            cache = RAIZ / ".cache_embeddings.json"
            textos = [t["texto"] for t in self.trechos]
            if cache.exists() and json.loads(cache.read_text())["textos"] == textos:
                self.vetores = json.loads(cache.read_text())["vetores"]
            else:
                try:
                    self.vetores = []
                    for i in range(0, len(textos), 50):
                        self.vetores += _embed(textos[i:i + 50], chave, "RETRIEVAL_DOCUMENT")
                    cache.write_text(json.dumps({"textos": textos, "vetores": self.vetores}))
                except Exception as erro:  # sem embeddings a busca continua com BM25
                    print("embeddings indisponíveis, seguindo só com BM25:", erro)
                    self.vetores, self.usar_emb = None, False

    def buscar(self, pergunta, k=5):
        notas = self.bm25.pontuar(pergunta)
        ordem_bm25 = sorted(range(len(notas)), key=lambda i: -notas[i])
        if not self.vetores:
            return [dict(self.trechos[i], nota=round(notas[i], 2)) for i in ordem_bm25[:k] if notas[i] > 0]
        q = _embed([pergunta], os.environ["GEMINI_API_KEY"], "RETRIEVAL_QUERY")[0]
        sims = [_cosseno(q, v) for v in self.vetores]
        ordem_emb = sorted(range(len(sims)), key=lambda i: -sims[i])
        # Reciprocal Rank Fusion: soma 1/(60 + posição) de cada lista
        rrf = Counter()
        for ordem in (ordem_bm25, ordem_emb):
            for pos, i in enumerate(ordem):
                rrf[i] += 1 / (60 + pos)
        return [dict(self.trechos[i], nota=round(s * 1000, 2)) for i, s in rrf.most_common(k)]


if __name__ == "__main__":
    import sys
    b = Buscador()
    for r in b.buscar(" ".join(sys.argv[1:]) or "taxa de inadimplência por região"):
        print(f"{r['nota']:>6}  {r['id']}")
