# ARA 690 · Automações do Carro

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="120" alt="Logo do ARA 690 — velocímetro antigo">

> **Viagens, combustível e manutenção registrados sozinhos** — no
> painel do carro antigo, sem GPS, sem sensor e sem nuvem.

Família **ARA 6xx · Automação & Integrações**. O 690 é o painel de
um carro antigo: velocímetro de agulha, medidor de combustível,
odômetro de tambores e luzinhas de alerta. Você anota viagens,
abastecimentos e manutenção num JSON (o odômetro é o que você lê no
painel de verdade) e ele faz as contas que ninguém faz na mão:
**consumo entre tanques cheios**, **custo por km** de combustível e
geral, **autonomia do tanque** e **alertas de revisão** por km e por
data — as luzes do painel acendendo antes do problema.

![O painel do carro antigo](assets/print.png)

## O que ele faz

- **Consumo honesto**: método clássico dos tanques cheios
  consecutivos — km rodados ÷ litros para encher de novo — com média
  ponderada, autonomia estimada e alerta se o consumo cair mais de
  10% num trecho (sinal clássico de algo pedindo atenção).
- **Custo por km de verdade**: combustível (total, litros, preço
  médio do litro), manutenção (total e por mês) e o custo geral por
  km no período registrado.
- **Alertas de revisão**: próxima revisão por km **e** por data, o
  que vencer primeiro, com nível atenção (≤ 1.000 km ou ≤ 30 dias) e
  vencido — quantos km ou dias já passaram.
- **Viagens**: total, km somados e a maior viagem do período.
- **Validação**: datas fora do formato, abastecimentos fora de ordem
  de odômetro e valores negativos viram erro claro, não conta errada.

## Demo (saída real, determinística e offline)

```console
$ ./bin/ara690 demo
ARA 690 — Automações do Carro · painel do carro antigo
Fusca 1978 “Benedito”: 6 viagens (665 km), consumo médio 13,86 km/L, custo total R$ 0,62/km, 2 alerta(s) de revisão.

Odômetro: 84.230 km · referência 2026-12-15
Viagens registradas: 6 (665 km); maior: Praia do Farol (218 km)

Consumo entre tanques cheios:
  83.100 → 83.520 km: 420 km com 30,0 L = 14,00 km/L
  83.520 → 83.980 km: 460 km com 33,5 L = 13,73 km/L
  média 13,86 km/L · autonomia do tanque ≈ 568 km

Combustível: R$ 644,10 (110,5 L a R$ 5,83/L) = R$ 0,58/km
Manutenção: R$ 1.990,00 · custo total R$ 0,62/km

Luzes do painel:
  🟠 revisão perto: faltam 770 km (aos 85.000 km)
  🔴 revisão vencida por data: era 10/12/2026, há 5 dia(s)

Registro local: sem GPS, sem sensor, sem nuvem — o odômetro é
o que você anota, e as contas ficam nesta máquina.
```

![O painel em SVG: consumo, autonomia, odômetro e luzes](assets/grafico.svg)

## Como rodar

Requer Python 3.12+ (só biblioteca padrão, zero dependências):

```sh
./bin/ara690 demo                                # ensaio offline
./bin/ara690 relatorio exemplo/carro-exemplo.json # relatório completo (JSON)
./bin/ara690 serve                               # painel em http://127.0.0.1:6900
./bin/ara690 grafico assets/grafico.svg          # painel SVG
./bin/ara690 --version
make check                                       # testes + demo + gráfico byte a byte
```

No painel web, a agulha do velocímetro marca o consumo médio, o
medidor E–F mostra a autonomia, os tambores giram para o odômetro
atual, as luzes acendem pelos alertas e a caderneta de bordo aceita
o JSON editável.

## Formato de entrada

Veja [`exemplo/carro-exemplo.json`](exemplo/carro-exemplo.json): um
objeto com `veiculo` (`nome`, `odometro_atual_km`, `tanque_litros`,
`data_referencia` e `revisao` com última/intervalo em km e meses),
`viagens` (data, origem, destino, km), `abastecimentos` (data,
odômetro, litros, preço total, `tanque_cheio`) e `manutencoes`
(data, odômetro, tipo, custo). Marque `tanque_cheio: true` quando
encher o tanque — é isso que destrava a conta de consumo.

## API local

Servidor só em `127.0.0.1:6900`, sem rede externa:

| Rota | O que faz |
|---|---|
| `GET /` | o painel do carro antigo |
| `GET /api/health` | `{"ok":true,"agente":"ara690","porta":6900}` |
| `GET /api/demo` | entrada fictícia + relatório do Benedito |
| `POST /api/relatorio` | corpo = entrada JSON → consumo, custos, revisão e alertas |

## Testes

```sh
python3 -m unittest discover -s tests -v   # 14 testes
```

Cobrem o núcleo (consumo por trecho e médio, autonomia, custos,
viagens, alertas por km/data, gastos por mês, caso sem dois tanques
cheios, validação), a demo e o gráfico determinísticos, a CLI e o
servidor (health, página sem rede externa, demo, POST e erros
400/404/405).

## Privacidade

Local e privado por construção: o servidor escuta só em
`127.0.0.1`, não há telemetria, CDN nem fonte externa, e o agente
**não** usa GPS, OBD ou qualquer sensor — ele trabalha só com o JSON
que você entrega, nesta máquina. Para onde você foi continua sendo
assunto seu e do Benedito.

## Licença

MIT — veja [LICENSE](LICENSE). Copyright (c) 2026 allyxzs.
