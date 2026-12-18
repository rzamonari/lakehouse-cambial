import json
import unittest
from scripts.auditar import auditar
from scripts.painel import ARQ, montar
from scripts.relatorio import avaliar, render, PAGINA


class Publicacao(unittest.TestCase):
    def test_dashboard(self):
        d = json.loads(ARQ.read_text(encoding="utf8"))
        self.assertEqual(d, montar())
        self.assertEqual(len(d["pages"]), 3)
        datasets = {x["name"] for x in d["datasets"]}
        self.assertEqual(len(datasets), 5)
        for pagina in d["pages"]:
            for item in pagina["layout"][1:]:
                q = item["widget"]["queries"][0]["query"]
                self.assertIn(q["datasetName"], datasets)

    def test_html_atualizado(self):
        self.assertEqual(PAGINA.read_text(encoding="utf8"), render())

    def test_temporal(self):
        c = auditar()["cotacoes"].sort_values("dia")
        r = avaliar(c)
        self.assertEqual([x[1] for x in r], [64] * 3)
        self.assertAlmostEqual(r[0][2], 0.023634375)
        # Alterar apenas a última observação não pode alterar a previsão desse dia.
        c.loc[c.index[-1], "valor"] = c.iloc[-2].valor + 1
        antes = avaliar(c)
        c.loc[c.index[-1], "valor"] += 1
        depois = avaliar(c)
        for a, b in zip(antes, depois):
            self.assertAlmostEqual((b[2] - a[2]) * 64, 1)
