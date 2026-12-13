"""Uso: python -m agente "qual a taxa de inadimplência por região?" """
import json
import sys

from .agente import Agente


def main():
    pergunta = " ".join(sys.argv[1:]) or input("Pergunta: ")
    r = Agente().perguntar(pergunta)
    print(f"\nModo: {r['modo']}  |  {r.get('segundos', 0)}s")
    print("Fontes consultadas:", ", ".join(r["fontes"]))
    if r.get("raciocinio"):
        print("\nRaciocínio:", r["raciocinio"])
    if r.get("sql"):
        print("\nSQL:\n" + r["sql"])
    if r.get("erro"):
        print("\nErro:", r["erro"])
    if r.get("resultado"):
        res = r["resultado"]
        print("\n" + " | ".join(res["colunas"]))
        for linha in res["linhas"][:20]:
            print(" | ".join(str(v) for v in linha))
    if r.get("resposta"):
        print("\nResposta:", r["resposta"])


if __name__ == "__main__":
    main()
