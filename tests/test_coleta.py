import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from notebooks.coleta import executar, janela, validar


class Coleta(unittest.TestCase):
    def test_contrato_sgs(self):
        for item in (None, {}, {"data": "01/01/2025"}, {"valor": "5.1"}):
            with self.subTest(item=item), self.assertRaises(ValueError):
                validar("sgs1", json.dumps([item]), *janela(2025, 1))

    def test_cotacoes_invalidas(self):
        for valor in ("NaN", "Infinity", "-1", "0", None):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                validar(
                    "sgs1",
                    json.dumps([{"data": "02/01/2025", "valor": valor}]),
                    *janela(2025, 1),
                )

    def test_calendario(self):
        self.assertEqual(janela(2024, 2)[1].day, 29)
        self.assertEqual(str(janela(2025, 12)[1]), "2025-12-31")

    def test_dia_duplicado_e_fora(self):
        item = {"data": "01/01/2025", "valor": "6.10"}
        for rows, mes in [([item, item], 1), ([item], 2), ([], 1)]:
            with self.assertRaises(ValueError):
                validar("sgs1", json.dumps(rows), *janela(2025, mes))

    @patch("notebooks.coleta.obter")
    def test_replay_e_corrupcao(self, obter):
        def responder(http, url, p):
            return json.dumps([{"data": p["dataInicial"], "valor": "5.80"}]).encode()

        obter.side_effect = responder
        with tempfile.TemporaryDirectory() as d:
            a = executar(d, "sgs1", 2025, True)
            self.assertEqual(len(a), 12)
            self.assertEqual(a, executar(d, "sgs1", 2025, True))
            arq = Path(next(iter(a)))
            arq.write_bytes(arq.read_bytes().replace(b"5.80", b"5.81"))
            with self.assertRaises(ValueError):
                executar(d, "sgs1", 2025, False)
