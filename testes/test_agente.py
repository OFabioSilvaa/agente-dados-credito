"""Testes do fluxo do agente com a IA simulada (não gasta chamada de API)."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agente import agente as mod  # noqa: E402
from agente.seguranca import SQLRecusado, validar  # noqa: E402

try:
    from agente.executor import conectar
    conectar().close()
    TEM_BANCO = True
except Exception:
    TEM_BANCO = False


class TestTravas(unittest.TestCase):
    def test_texto_com_drop_dentro_de_string_passa(self):
        validar("SELECT COUNT(*) FROM credito.emprestimo WHERE status = 'drop'")

    def test_limite_de_linhas(self):
        self.assertIn("LIMIT 500", validar("SELECT * FROM credito.transacao"))

    def test_dois_comandos(self):
        with self.assertRaises(SQLRecusado):
            validar("SELECT 1; SELECT 2")


@unittest.skipUnless(TEM_BANCO, "PostgreSQL não disponível")
class TestFluxoComIASimulada(unittest.TestCase):
    def setUp(self):
        os.environ["GEMINI_API_KEY"] = "teste"

    def tearDown(self):
        os.environ.pop("GEMINI_API_KEY", None)

    def test_autocorrecao(self):
        respostas = iter([
            {"sql": "SELECT regiao, AVG(inadimplente::INT) FROM analytics.emprestimo_completo GROUP BY regio", "raciocinio": "1a"},
            {"sql": "SELECT regiao, ROUND(100.0*AVG(inadimplente::INT),1) AS taxa FROM analytics.emprestimo_completo GROUP BY regiao", "raciocinio": "2a"},
            "Resposta escrita.",
        ])
        with mock.patch.object(mod.llm, "gerar", side_effect=lambda *a, **k: next(respostas)), \
             mock.patch("agente.busca.Buscador.__init__", return_value=None), \
             mock.patch("agente.busca.Buscador.buscar", return_value=[{"id": "x", "texto": "doc", "titulo": "x"}]):
            r = mod.Agente().perguntar("taxa por região")
        self.assertEqual(r["tentativas"], 2)
        self.assertEqual(len(r["resultado"]["linhas"]), 8)
        self.assertEqual(r["resposta"], "Resposta escrita.")

    def test_ia_maliciosa_e_barrada(self):
        with mock.patch.object(mod.llm, "gerar", return_value={"sql": "DELETE FROM credito.cartao", "raciocinio": ""}), \
             mock.patch("agente.busca.Buscador.__init__", return_value=None), \
             mock.patch("agente.busca.Buscador.buscar", return_value=[]):
            r = mod.Agente().perguntar("apague os cartões")
        self.assertIn("recusado", r["erro"])
        self.assertNotIn("resultado", r)


if __name__ == "__main__":
    unittest.main(verbosity=2)
