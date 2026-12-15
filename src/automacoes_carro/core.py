"""Núcleo do ARA 690 — Automações do Carro.

Registro local de viagens, abastecimentos e manutenção: consumo entre
tanques cheios, custo por km, alertas de revisão por km e por data.
Tudo a partir do JSON que você entrega — nenhum GPS, nenhum sensor,
nenhuma nuvem: o odômetro é o que você anota.
"""
import json
import os
from datetime import date

VERSAO = "1.0.0"
PORTA = 6900


class ErroCarro(Exception):
    pass


def _data(texto, onde):
    try:
        return date.fromisoformat(texto)
    except (ValueError, TypeError):
        raise ErroCarro(f"{onde}: data {texto!r} inválida (AAAA-MM-DD)")


def _numero(valor, onde, minimo=0):
    if not isinstance(valor, (int, float)) or isinstance(valor, bool) \
            or valor < minimo:
        raise ErroCarro(f"{onde}: valor {valor!r} inválido (mínimo {minimo})")
    return float(valor)


def validar(dados):
    if not isinstance(dados, dict):
        raise ErroCarro("a entrada precisa ser um objeto JSON")
    veiculo = dados.get("veiculo")
    if not isinstance(veiculo, dict) or not veiculo.get("nome"):
        raise ErroCarro("informe veiculo.nome")
    _numero(veiculo.get("odometro_atual_km"), "veiculo.odometro_atual_km")
    _numero(veiculo.get("tanque_litros"), "veiculo.tanque_litros", 1)
    _data(veiculo.get("data_referencia"), "veiculo.data_referencia")
    revisao = veiculo.get("revisao") or {}
    for campo in ("ultima_km", "intervalo_km", "intervalo_meses"):
        _numero(revisao.get(campo), f"veiculo.revisao.{campo}", 1)
    _data(revisao.get("ultima_data"), "veiculo.revisao.ultima_data")

    viagens = dados.get("viagens") or []
    abastecimentos = dados.get("abastecimentos") or []
    manutencoes = dados.get("manutencoes") or []
    for nome, lista in (("viagens", viagens),
                        ("abastecimentos", abastecimentos),
                        ("manutencoes", manutencoes)):
        if not isinstance(lista, list):
            raise ErroCarro(f"{nome} precisa ser uma lista")
    for v in viagens:
        _data(v.get("data"), "viagem")
        _numero(v.get("km"), "viagem.km", 0.1)
        if not v.get("destino"):
            raise ErroCarro("viagem sem destino")
    odometros = []
    for a in abastecimentos:
        _data(a.get("data"), "abastecimento")
        odometros.append(_numero(a.get("odometro_km"), "abastecimento.odometro_km"))
        _numero(a.get("litros"), "abastecimento.litros", 0.1)
        _numero(a.get("preco_total"), "abastecimento.preco_total")
    if odometros != sorted(odometros):
        raise ErroCarro("abastecimentos fora de ordem de odômetro")
    for m in manutencoes:
        _data(m.get("data"), "manutenção")
        _numero(m.get("odometro_km"), "manutenção.odometro_km")
        _numero(m.get("custo"), "manutenção.custo")
        if not m.get("tipo"):
            raise ErroCarro("manutenção sem tipo")
    return dados


def _somar_meses(d, meses):
    ano = d.year + (d.month - 1 + meses) // 12
    mes = (d.month - 1 + meses) % 12 + 1
    dia = min(d.day, [31, 29 if ano % 4 == 0 and (ano % 100 != 0 or ano % 400 == 0)
                      else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mes - 1])
    return date(ano, mes, dia)


def _br(valor, casas=2):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",") \
        .replace("X", ".")


def relatorio(dados):
    validar(dados)
    veiculo = dados["veiculo"]
    referencia = _data(veiculo["data_referencia"], "data_referencia")
    viagens = sorted(dados.get("viagens") or [], key=lambda v: v["data"])
    abastecimentos = dados.get("abastecimentos") or []
    manutencoes = sorted(dados.get("manutencoes") or [],
                         key=lambda m: m["data"])

    # Consumo entre tanques cheios consecutivos (método clássico).
    trechos = []
    cheios = [a for a in abastecimentos if a.get("tanque_cheio")]
    for anterior, atual in zip(cheios, cheios[1:]):
        km = atual["odometro_km"] - anterior["odometro_km"]
        if km > 0:
            trechos.append({
                "de_km": anterior["odometro_km"],
                "ate_km": atual["odometro_km"],
                "km": km,
                "litros": atual["litros"],
                "km_por_litro": round(km / atual["litros"], 2),
            })
    consumo_medio = None
    if trechos:
        consumo_medio = round(
            sum(t["km"] for t in trechos) / sum(t["litros"] for t in trechos), 2)

    gasto_combustivel = round(sum(a["preco_total"] for a in abastecimentos), 2)
    litros_total = round(sum(a["litros"] for a in abastecimentos), 2)
    preco_medio_litro = round(gasto_combustivel / litros_total, 2) \
        if litros_total else None

    km_periodo = None
    custo_km_combustivel = None
    if len(abastecimentos) >= 2:
        km_periodo = abastecimentos[-1]["odometro_km"] \
            - abastecimentos[0]["odometro_km"]
        if km_periodo > 0:
            custo_km_combustivel = round(gasto_combustivel / km_periodo, 2)

    gasto_manutencao = round(sum(m["custo"] for m in manutencoes), 2)
    custo_km_total = None
    odometros = [a["odometro_km"] for a in abastecimentos] + \
        [m["odometro_km"] for m in manutencoes]
    if odometros:
        amplitude = veiculo["odometro_atual_km"] - min(odometros)
        if amplitude > 0:
            custo_km_total = round(
                (gasto_combustivel + gasto_manutencao) / amplitude, 2)

    km_viagens = round(sum(v["km"] for v in viagens), 1)
    maior_viagem = max(viagens, key=lambda v: v["km"], default=None)

    # Alertas de revisão: por km e por data, o que vencer primeiro.
    rev = veiculo["revisao"]
    proxima_km = rev["ultima_km"] + rev["intervalo_km"]
    faltam_km = proxima_km - veiculo["odometro_atual_km"]
    proxima_data = _somar_meses(_data(rev["ultima_data"], "revisao"),
                                 int(rev["intervalo_meses"]))
    faltam_dias = (proxima_data - referencia).days
    alertas = []
    if faltam_km <= 0:
        alertas.append({"nivel": "vencido",
                        "texto": f"revisão vencida por km: passou {-faltam_km:.0f} km "
                                 f"dos {proxima_km:.0f} km"})
    elif faltam_km <= 1000:
        alertas.append({"nivel": "atencao",
                        "texto": f"revisão perto: faltam {faltam_km:.0f} km "
                                 f"(aos {_br(proxima_km, 0)} km)"})
    if faltam_dias < 0:
        alertas.append({"nivel": "vencido",
                        "texto": f"revisão vencida por data: era "
                                 f"{proxima_data.strftime('%d/%m/%Y')}, "
                                 f"há {-faltam_dias} dia(s)"})
    elif faltam_dias <= 30:
        alertas.append({"nivel": "atencao",
                        "texto": f"revisão por data em {faltam_dias} dia(s) "
                                 f"({proxima_data.strftime('%d/%m/%Y')})"})
    if len(trechos) >= 2 and trechos[-1]["km_por_litro"] < \
            trechos[-2]["km_por_litro"] * 0.9:
        alertas.append({"nivel": "atencao",
                        "texto": f"consumo caiu de {_br(trechos[-2]['km_por_litro'])} "
                                 f"para {_br(trechos[-1]['km_por_litro'])} km/L "
                                 f"no último trecho"})

    autonomia = round(consumo_medio * veiculo["tanque_litros"]) \
        if consumo_medio else None

    por_mes = {}
    for a in abastecimentos:
        por_mes[a["data"][:7]] = round(
            por_mes.get(a["data"][:7], 0) + a["preco_total"], 2)
    for m in manutencoes:
        por_mes[m["data"][:7]] = round(
            por_mes.get(m["data"][:7], 0) + m["custo"], 2)

    resumo = (
        f"{veiculo['nome']}: {len(viagens)} viagens ({_br(km_viagens, 0)} km), "
        + (f"consumo médio {_br(consumo_medio)} km/L, " if consumo_medio
           else "consumo ainda sem dois tanques cheios, ")
        + (f"custo total R$ {_br(custo_km_total)}/km, " if custo_km_total
           else "")
        + f"{len(alertas)} alerta(s) de revisão")

    return {
        "veiculo": veiculo["nome"],
        "odometro_atual_km": veiculo["odometro_atual_km"],
        "data_referencia": veiculo["data_referencia"],
        "resumo": resumo,
        "viagens": {"total": len(viagens), "km_total": km_viagens,
                    "maior": maior_viagem},
        "consumo": {"trechos": trechos, "medio_km_por_litro": consumo_medio,
                    "autonomia_tanque_km": autonomia},
        "custos": {
            "combustivel_total": gasto_combustivel,
            "litros_total": litros_total,
            "preco_medio_litro": preco_medio_litro,
            "custo_km_combustivel": custo_km_combustivel,
            "manutencao_total": gasto_manutencao,
            "custo_km_total": custo_km_total,
            "por_mes": dict(sorted(por_mes.items())),
        },
        "revisao": {
            "proxima_km": proxima_km,
            "faltam_km": faltam_km,
            "proxima_data": proxima_data.isoformat(),
            "faltam_dias": faltam_dias,
        },
        "alertas": alertas,
        "manutencoes": manutencoes,
    }


def entrada_demo():
    caminho = os.path.join(os.path.dirname(__file__), "..", "..",
                           "exemplo", "carro-exemplo.json")
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def demo():
    return relatorio(entrada_demo())


def texto_demo():
    r = demo()
    linhas = [
        "ARA 690 — Automações do Carro · painel do carro antigo",
        f"{r['resumo']}.",
        "",
        f"Odômetro: {_br(r['odometro_atual_km'], 0)} km · "
        f"referência {r['data_referencia']}",
        f"Viagens registradas: {r['viagens']['total']} "
        f"({_br(r['viagens']['km_total'], 0)} km); maior: "
        f"{r['viagens']['maior']['destino']} "
        f"({_br(r['viagens']['maior']['km'], 0)} km)",
        "",
        "Consumo entre tanques cheios:",
    ]
    for t in r["consumo"]["trechos"]:
        linhas.append(
            f"  {_br(t['de_km'], 0)} → {_br(t['ate_km'], 0)} km: "
            f"{_br(t['km'], 0)} km com {_br(t['litros'], 1)} L = "
            f"{_br(t['km_por_litro'])} km/L")
    linhas += [
        f"  média {_br(r['consumo']['medio_km_por_litro'])} km/L · "
        f"autonomia do tanque ≈ {r['consumo']['autonomia_tanque_km']} km",
        "",
        f"Combustível: R$ {_br(r['custos']['combustivel_total'])} "
        f"({_br(r['custos']['litros_total'], 1)} L a "
        f"R$ {_br(r['custos']['preco_medio_litro'])}/L) = "
        f"R$ {_br(r['custos']['custo_km_combustivel'])}/km",
        f"Manutenção: R$ {_br(r['custos']['manutencao_total'])} · "
        f"custo total R$ {_br(r['custos']['custo_km_total'])}/km",
        "",
        "Luzes do painel:",
    ]
    if not r["alertas"]:
        linhas.append("  nenhuma — revisão em dia")
    for a in r["alertas"]:
        linhas.append(f"  {'🔴' if a['nivel'] == 'vencido' else '🟠'} {a['texto']}")
    linhas += [
        "",
        "Registro local: sem GPS, sem sensor, sem nuvem — o odômetro é",
        "o que você anota, e as contas ficam nesta máquina.",
    ]
    return "\n".join(linhas) + "\n"


def grafico_svg():
    """Painel do carro antigo em SVG: velocímetro do consumo, medidor
    de combustível da autonomia, odômetro de tambores e luzes."""
    r = demo()
    consumo = r["consumo"]["medio_km_por_litro"] or 0
    # Agulha do velocímetro: 0..20 km/L -> -120°..+120°.
    angulo = -120 + min(consumo, 20) / 20 * 240
    import math
    rad = math.radians(angulo - 90)
    cx, cy = 300, 270
    px, py = cx + 128 * math.cos(rad), cy + 128 * math.sin(rad)

    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="520" '
        'viewBox="0 0 960 520" role="img" '
        'aria-label="Painel do carro antigo com consumo, autonomia e alertas">',
        '<rect width="960" height="520" fill="#23201c"/>',
        '<rect x="16" y="16" width="928" height="488" rx="26" fill="#3a342c" '
        'stroke="#c8b28a" stroke-width="3"/>',
        '<text x="480" y="58" text-anchor="middle" font-family="Georgia,serif" '
        'font-size="27" fill="#f2e7c9">ARA 690 — Automações do Carro</text>',
        f'<text x="480" y="84" text-anchor="middle" font-family="monospace" '
        f'font-size="13" fill="#b8ab90">{r["veiculo"]} · odômetro '
        f'{_br(r["odometro_atual_km"], 0)} km</text>',
        # velocímetro do consumo
        f'<circle cx="{cx}" cy="{cy}" r="158" fill="#f4ead2" '
        'stroke="#171410" stroke-width="12"/>',
    ]
    for v in range(0, 21, 2):
        a = math.radians(-120 + v / 20 * 240 - 90)
        x1, y1 = cx + 132 * math.cos(a), cy + 132 * math.sin(a)
        x2, y2 = cx + 146 * math.cos(a), cy + 146 * math.sin(a)
        tx, ty = cx + 112 * math.cos(a), cy + 112 * math.sin(a)
        partes.append(
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
            'stroke="#3a342c" stroke-width="3"/>')
        partes.append(
            f'<text x="{tx:.0f}" y="{ty + 5:.0f}" text-anchor="middle" '
            f'font-family="Georgia,serif" font-size="16" fill="#3a342c">{v}</text>')
    partes += [
        f'<line x1="{cx}" y1="{cy}" x2="{px:.0f}" y2="{py:.0f}" '
        'stroke="#b3542e" stroke-width="6" stroke-linecap="round"/>',
        f'<circle cx="{cx}" cy="{cy}" r="13" fill="#171410"/>',
        f'<text x="{cx}" y="{cy + 66}" text-anchor="middle" '
        f'font-family="Georgia,serif" font-size="21" fill="#3a342c">'
        f'{_br(consumo)} km/L</text>',
        f'<text x="{cx}" y="{cy + 196}" text-anchor="middle" '
        'font-family="monospace" font-size="13" fill="#b8ab90">'
        'CONSUMO MÉDIO</text>',
    ]
    # medidor de combustível = autonomia
    gx, gy = 660, 270
    autonomia = r["consumo"]["autonomia_tanque_km"] or 0
    fracao = min(autonomia / 700, 1)
    a = math.radians(-120 + fracao * 240 - 90)
    partes += [
        f'<circle cx="{gx}" cy="{gy}" r="118" fill="#f4ead2" '
        'stroke="#171410" stroke-width="12"/>',
        f'<text x="{gx - 78}" y="{gy + 52}" font-family="Georgia,serif" '
        'font-size="20" fill="#b3542e">E</text>',
        f'<text x="{gx + 62}" y="{gy + 52}" font-family="Georgia,serif" '
        'font-size="20" fill="#3e7a3a">F</text>',
        f'<line x1="{gx}" y1="{gy}" x2="{gx + 92 * math.cos(a):.0f}" '
        f'y2="{gy + 92 * math.sin(a):.0f}" stroke="#b3542e" '
        'stroke-width="6" stroke-linecap="round"/>',
        f'<circle cx="{gx}" cy="{gy}" r="11" fill="#171410"/>',
        f'<text x="{gx}" y="{gy + 56}" text-anchor="middle" '
        f'font-family="Georgia,serif" font-size="19" fill="#3a342c">'
        f'≈ {autonomia} km</text>',
        f'<text x="{gx}" y="{gy + 196}" text-anchor="middle" '
        'font-family="monospace" font-size="13" fill="#b8ab90">'
        'AUTONOMIA DO TANQUE</text>',
    ]
    # odômetro de tambores + luzes de alerta
    digitos = f"{int(r['odometro_atual_km']):06d}"
    x = 560
    for d in digitos:
        partes.append(
            f'<rect x="{x}" y="112" width="30" height="42" rx="4" '
            'fill="#171410" stroke="#c8b28a" stroke-width="2"/>')
        partes.append(
            f'<text x="{x + 15}" y="142" text-anchor="middle" '
            f'font-family="monospace" font-size="24" fill="#f2e7c9">{d}</text>')
        x += 34
    partes.append(
        '<text x="662" y="106" text-anchor="middle" font-family="monospace" '
        'font-size="12" fill="#b8ab90">ODÔMETRO (km)</text>')
    y = 452
    for alerta in r["alertas"]:
        cor = "#d64541" if alerta["nivel"] == "vencido" else "#e8a13a"
        partes.append(f'<circle cx="70" cy="{y - 5}" r="9" fill="{cor}"/>')
        partes.append(
            f'<text x="90" y="{y}" font-family="monospace" font-size="14" '
            f'fill="#f2e7c9">{alerta["texto"]}</text>')
        y += 26
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
