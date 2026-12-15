# Changelog

## 1.0.0 — 2026-12-15

- Lançamento do ARA 690 — Automações do Carro (Python, só biblioteca
  padrão), da família 6xx de Automação & Integrações.
- Registro local de viagens, abastecimentos e manutenção a partir de
  um JSON: sem GPS, sem sensor, sem nuvem — o odômetro é o que você
  anota.
- Consumo pelo método clássico dos tanques cheios consecutivos, com
  média ponderada, autonomia estimada do tanque e alerta quando o
  consumo cai mais de 10% num trecho.
- Custos: combustível total, preço médio do litro, custo/km de
  combustível, manutenção total, custo/km geral e gastos por mês.
- Alertas de revisão por km e por data (o que vencer primeiro), com
  nível atenção/vencido — as luzes do painel.
- Painel do carro antigo em `127.0.0.1:6900`: velocímetro do consumo,
  medidor de combustível da autonomia, odômetro de tambores, luzes
  de alerta e caderneta de bordo com JSON editável chamando
  `/api/relatorio`; API com `/api/health` e `/api/demo`.
- CLI `demo`, `relatorio`, `serve`, `grafico`, `--version` e `help`;
  gráfico SVG (o painel) gerado pelo próprio código, determinístico
  byte a byte.
