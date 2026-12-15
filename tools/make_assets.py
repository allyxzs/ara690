#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif com PIL.

Cena: o painel do carro antigo da UI — velocímetro do consumo,
medidor de combustível, odômetro de tambores e luzes de alerta.
No GIF a agulha do consumo sobe até 13,86 km/L e as luzes acendem.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(__file__), "..")
L, A = 960, 540


def fonte(tamanho, negrito=False):
    nome = "DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf"
    caminho = "/usr/share/fonts/truetype/dejavu/" + nome
    if os.path.exists(caminho):
        return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def mostrador(dr, cx, cy, r, fracao, leitura):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(244, 234, 210),
               outline=(23, 20, 16), width=12)
    for v in range(0, 21, 2):
        a = math.radians(-120 + v / 20 * 240 - 90)
        x1, y1 = cx + (r - 34) * math.cos(a), cy + (r - 34) * math.sin(a)
        x2, y2 = cx + (r - 20) * math.cos(a), cy + (r - 20) * math.sin(a)
        tx, ty = cx + (r - 56) * math.cos(a), cy + (r - 56) * math.sin(a)
        dr.line([(x1, y1), (x2, y2)], fill=(58, 52, 44), width=3)
        dr.text((tx, ty), str(v), font=fonte(16), fill=(58, 52, 44),
                anchor="mm")
    a = math.radians(-120 + fracao * 240 - 90)
    dr.line([(cx, cy), (cx + (r - 40) * math.cos(a),
                        cy + (r - 40) * math.sin(a))],
            fill=(179, 84, 46), width=6)
    dr.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(23, 20, 16))
    dr.text((cx, cy + r * 0.52), leitura, font=fonte(22, True),
            fill=(58, 52, 44), anchor="mm")


def cena(quadro=11):
    img = Image.new("RGB", (L, A), (23, 20, 16))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([18, 18, L - 18, A - 18], 28, fill=(58, 52, 44),
                         outline=(200, 178, 138), width=3)
    dr.text((480, 56), "ARA 690 · Automações do Carro", font=fonte(29, True),
            fill=(242, 231, 201), anchor="mm")
    dr.text((480, 88), "Fusca 1978 “Benedito” · painel do carro antigo",
            font=fonte(17), fill=(184, 171, 144), anchor="mm")

    # velocímetro do consumo: agulha sobe até 13,86/20
    fracao = (13.86 / 20) * min(quadro / 8, 1)
    mostrador(dr, 268, 272, 148, fracao, "13,86 km/L")
    dr.text((268, 452), "CONSUMO MÉDIO", font=fonte(14, True),
            fill=(184, 171, 144), anchor="mm")

    # odômetro de tambores
    x = 540
    for d in "084230":
        dr.rounded_rectangle([x, 128, x + 34, 176], 5, fill=(23, 20, 16),
                             outline=(200, 178, 138), width=2)
        dr.text((x + 17, 152), d, font=fonte(26, True),
                fill=(242, 231, 201), anchor="mm")
        x += 38
    dr.text((654, 116), "ODÔMETRO (km)", font=fonte(13, True),
            fill=(184, 171, 144), anchor="mm")

    # medidor de combustível = autonomia
    cx, cy, r = 654, 322, 104
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(244, 234, 210),
               outline=(23, 20, 16), width=12)
    dr.text((cx - 70, cy + 44), "E", font=fonte(21, True), fill=(179, 84, 46),
            anchor="mm")
    dr.text((cx + 70, cy + 44), "F", font=fonte(21, True), fill=(62, 122, 58),
            anchor="mm")
    a = math.radians(-120 + (568 / 700) * min(quadro / 8, 1) * 240 - 90)
    dr.line([(cx, cy), (cx + 78 * math.cos(a), cy + 78 * math.sin(a))],
            fill=(179, 84, 46), width=6)
    dr.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(23, 20, 16))
    dr.text((cx, cy + 52), "≈ 568 km", font=fonte(20, True),
            fill=(58, 52, 44), anchor="mm")
    dr.text((cx, 452), "AUTONOMIA DO TANQUE", font=fonte(14, True),
            fill=(184, 171, 144), anchor="mm")

    # luzes de alerta acendem no fim
    alertas = [((232, 161, 58), "revisão perto: faltam 770 km", 9),
               ((214, 69, 65), "revisão vencida por data há 5 dias", 10)]
    y = 486
    for cor, texto, acende in alertas:
        aceso = quadro >= acende
        dr.ellipse([52, y - 9, 70, y + 9],
                   fill=cor if aceso else (70, 62, 52),
                   outline=cor, width=2)
        dr.text((84, y), texto, font=fonte(16),
                fill=(242, 231, 201) if aceso else (120, 110, 92),
                anchor="lm")
        y += 28
    return img


def main():
    assets = os.path.join(RAIZ, "assets")
    os.makedirs(assets, exist_ok=True)
    cena(11).save(os.path.join(assets, "print.png"))
    quadros = [cena(i).resize((720, 405)) for i in range(12)]
    quadros[0].save(os.path.join(assets, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=150, loop=0)
    print("assets gerados: print.png, demo.gif")


if __name__ == "__main__":
    main()
