"""CLI do ARA 690 — Automações do Carro."""
import json
import sys

from . import core
from .server import servir

AJUDA = """ARA 690 — Automações do Carro
Viagens, combustível e manutenção registrados sozinhos — no painel
do carro antigo, sem GPS, sem sensor e sem nuvem.

Uso:
  ara690 demo                        ensaio determinístico offline (carro fictício)
  ara690 relatorio <arquivo.json>    consumo, custo/km e alertas de revisão
  ara690 serve [porta]               painel web em http://127.0.0.1:6900
  ara690 grafico [arquivo]           painel SVG da demo (padrão: assets/grafico.svg)
  ara690 --version                   mostra a versão
  ara690 help                        esta ajuda

O odômetro é o que você anota no JSON; as contas ficam nesta máquina.
"""


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    comando = args[0] if args else "help"
    try:
        if comando in ("help", "-h", "--help", "ajuda"):
            sys.stdout.write(AJUDA)
        elif comando in ("--version", "versao", "-v"):
            print(f"ARA 690 Automações do Carro {core.VERSAO}")
        elif comando == "demo":
            sys.stdout.write(core.texto_demo())
        elif comando == "relatorio":
            if len(args) != 2:
                print("erro: informe o arquivo JSON "
                      "(ex.: exemplo/carro-exemplo.json)", file=sys.stderr)
                return 2
            with open(args[1], encoding="utf-8") as f:
                dados = json.load(f)
            print(json.dumps(core.relatorio(dados),
                             ensure_ascii=False, indent=2))
        elif comando == "grafico":
            destino = args[1] if len(args) > 1 else "assets/grafico.svg"
            with open(destino, "w", encoding="utf-8") as f:
                f.write(core.grafico_svg())
            print(f"gráfico gravado em {destino}")
        elif comando in ("serve", "servir"):
            porta = core.PORTA
            if len(args) > 1:
                try:
                    porta = int(args[1])
                    assert 1 <= porta <= 65535
                except (ValueError, AssertionError):
                    print(f"erro: porta inválida: {args[1]}", file=sys.stderr)
                    return 2
            servir(porta)
        else:
            print(f"comando desconhecido: {comando}\n\n{AJUDA}",
                  file=sys.stderr)
            return 2
    except core.ErroCarro as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
