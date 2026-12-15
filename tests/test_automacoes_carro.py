import io
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from automacoes_carro import core
from automacoes_carro.cli import main as cli_main
from automacoes_carro.server import fazer_handler


class TestRelatorio(unittest.TestCase):
    def setUp(self):
        self.r = core.demo()

    def test_consumo_entre_tanques_cheios(self):
        trechos = self.r["consumo"]["trechos"]
        self.assertEqual(len(trechos), 2)
        self.assertEqual(trechos[0]["km_por_litro"], 14.0)   # 420 km / 30 L
        self.assertAlmostEqual(trechos[1]["km_por_litro"], 13.73, places=2)
        self.assertAlmostEqual(
            self.r["consumo"]["medio_km_por_litro"], 13.86, places=2)

    def test_autonomia_e_custos(self):
        self.assertEqual(self.r["consumo"]["autonomia_tanque_km"], 568)
        custos = self.r["custos"]
        self.assertAlmostEqual(custos["combustivel_total"], 644.10, places=2)
        self.assertAlmostEqual(custos["preco_medio_litro"], 5.83, places=2)
        # 644,10 / (84210-83100) km
        self.assertAlmostEqual(custos["custo_km_combustivel"], 0.58, places=2)
        self.assertAlmostEqual(custos["manutencao_total"], 1990.0, places=2)
        self.assertIsNotNone(custos["custo_km_total"])

    def test_viagens(self):
        self.assertEqual(self.r["viagens"]["total"], 6)
        self.assertEqual(self.r["viagens"]["km_total"], 665)
        self.assertEqual(self.r["viagens"]["maior"]["destino"],
                         "Praia do Farol")

    def test_alertas_de_revisao(self):
        niveis = [a["nivel"] for a in self.r["alertas"]]
        # faltam 770 km (atenção) e a data venceu há 5 dias (vencido)
        self.assertEqual(sorted(niveis), ["atencao", "vencido"])
        self.assertEqual(self.r["revisao"]["faltam_km"], 770)
        self.assertEqual(self.r["revisao"]["proxima_data"], "2026-12-10")
        self.assertEqual(self.r["revisao"]["faltam_dias"], -5)

    def test_por_mes(self):
        self.assertIn("2026-11", self.r["custos"]["por_mes"])
        self.assertIn("2026-06", self.r["custos"]["por_mes"])

    def test_sem_dois_tanques_cheios(self):
        dados = core.entrada_demo()
        dados["abastecimentos"] = dados["abastecimentos"][:1]
        r = core.relatorio(dados)
        self.assertIsNone(r["consumo"]["medio_km_por_litro"])
        self.assertIsNone(r["consumo"]["autonomia_tanque_km"])

    def test_validacao(self):
        with self.assertRaises(core.ErroCarro):
            core.relatorio({"veiculo": {"nome": "X"}})
        dados = core.entrada_demo()
        dados["abastecimentos"] = list(reversed(dados["abastecimentos"]))
        with self.assertRaises(core.ErroCarro):
            core.relatorio(dados)
        dados = core.entrada_demo()
        dados["viagens"][0]["data"] = "08/11/2026"
        with self.assertRaises(core.ErroCarro):
            core.relatorio(dados)

    def test_demo_e_grafico_deterministicos(self):
        self.assertEqual(core.texto_demo(), core.texto_demo())
        self.assertEqual(core.grafico_svg(), core.grafico_svg())
        self.assertIn("Benedito", core.texto_demo())
        self.assertIn("<svg", core.grafico_svg())


class TestCli(unittest.TestCase):
    def test_versao_e_demo(self):
        saida = io.StringIO()
        with redirect_stdout(saida):
            self.assertEqual(cli_main(["--version"]), 0)
        self.assertIn("ARA 690", saida.getvalue())
        saida = io.StringIO()
        with redirect_stdout(saida):
            self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(saida.getvalue(), core.texto_demo())

    def test_relatorio_no_exemplo(self):
        exemplo = Path(__file__).resolve().parents[1] / \
            "exemplo" / "carro-exemplo.json"
        saida = io.StringIO()
        with redirect_stdout(saida):
            self.assertEqual(cli_main(["relatorio", str(exemplo)]), 0)
        dados = json.loads(saida.getvalue())
        self.assertEqual(dados["viagens"]["total"], 6)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        cls.thread = threading.Thread(target=cls.servidor.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, rota):
        with urllib.request.urlopen(self.base + rota) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_health(self):
        codigo, corpo = self._get("/api/health")
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo),
                         {"ok": True, "agente": "ara690", "porta": 6900})

    def test_pagina_sem_rede_externa(self):
        codigo, corpo = self._get("/")
        self.assertEqual(codigo, 200)
        self.assertIn("painel do carro antigo", corpo)
        self.assertNotIn("https://", corpo)

    def test_demo_e_relatorio(self):
        codigo, corpo = self._get("/api/demo")
        self.assertEqual(codigo, 200)
        self.assertEqual(json.loads(corpo)["relatorio"]["viagens"]["total"], 6)

        pedido = urllib.request.Request(
            self.base + "/api/relatorio",
            data=json.dumps(core.entrada_demo()).encode("utf-8"),
            headers={"content-type": "application/json"}, method="POST")
        with urllib.request.urlopen(pedido) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        self.assertAlmostEqual(
            dados["consumo"]["medio_km_por_litro"], 13.86, places=2)

    def test_erros(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get("/nada")
        self.assertEqual(ctx.exception.code, 404)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get("/api/relatorio")
        self.assertEqual(ctx.exception.code, 405)
        pedido = urllib.request.Request(
            self.base + "/api/relatorio", data=b"{quebrado",
            headers={"content-type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(pedido)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
