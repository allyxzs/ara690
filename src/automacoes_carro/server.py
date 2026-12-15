"""Servidor local do ARA 690 — só 127.0.0.1:6900, sem rede externa."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .web import PAGINA

LIMITE_CORPO = 1024 * 1024


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'unsafe-inline'; "
                "script-src 'unsafe-inline'; img-src 'self' data:; "
                "connect-src 'self'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, valor):
            self._enviar(codigo, json.dumps(valor, ensure_ascii=False))

        def do_GET(self):
            if self.path == "/":
                self._enviar(200, PAGINA, "text/html; charset=utf-8")
            elif self.path == "/api/health":
                self._json(200, {"ok": True, "agente": "ara690",
                                 "porta": core.PORTA})
            elif self.path == "/api/demo":
                self._json(200, {"entrada": core.entrada_demo(),
                                 "relatorio": core.demo()})
            elif self.path == "/api/relatorio":
                self._json(405, {"erro": "use POST nesta rota"})
            else:
                self._json(404, {"erro": "rota não encontrada neste painel"})

        def do_POST(self):
            if self.path != "/api/relatorio":
                self._json(404, {"erro": "rota não encontrada neste painel"})
                return
            try:
                tamanho = int(self.headers.get("Content-Length", 0))
                if tamanho > LIMITE_CORPO:
                    raise core.ErroCarro("corpo maior que 1 MiB")
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                self._json(200, core.relatorio(corpo))
            except (ValueError, core.ErroCarro) as e:
                self._json(400, {"erro": str(e)})

    return Handler


def servir(porta=core.PORTA):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 690 — painel do carro antigo em http://127.0.0.1:{porta} "
          f"(só nesta máquina; Ctrl+C desliga o motor)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
