"""Chamada ao Gemini (camada gratuita do Google AI Studio), só com a biblioteca padrão."""
import json
import os
import urllib.request


def disponivel():
    return bool(os.environ.get("GEMINI_API_KEY"))


def gerar(prompt, json_saida=False, temperatura=0.1):
    modelo = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    config = {"temperature": temperatura}
    if json_saida:
        config["responseMimeType"] = "application/json"
    corpo = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=90) as r:
        resp = json.load(r)
    texto = resp["candidates"][0]["content"]["parts"][0]["text"].strip()
    return json.loads(texto) if json_saida else texto
