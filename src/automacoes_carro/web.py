"""Página do ARA 690: o painel do carro antigo — velocímetro do
consumo, medidor de combustível da autonomia, odômetro de tambores
e luzes de alerta. Sem CDN nem fonte externa; só chama a API local.
"""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 690 — Automações do Carro · painel do carro antigo</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family: Georgia, "Times New Roman", serif; color:#f2e7c9;
    background:#171410; min-height:100vh; }
  .painel { max-width:1040px; margin:24px auto; padding:26px 30px 30px; border-radius:28px;
    background: linear-gradient(180deg,#453d31,#3a342c 55%,#322c24);
    border:3px solid #c8b28a; box-shadow: inset 0 2px 0 #5d5342, 0 20px 44px rgba(0,0,0,.6); }
  h1 { text-align:center; margin:2px 0 2px; font-size:30px; }
  .sub { text-align:center; font-style:italic; color:#b8ab90; margin:0 0 8px; }
  .veiculo { text-align:center; font-family:ui-monospace,Menlo,Consolas,monospace;
    color:#e8dcc0; margin-bottom:14px; }
  .instrumentos { display:flex; gap:30px; justify-content:center; align-items:flex-end;
    flex-wrap:wrap; }
  figure { margin:0; text-align:center; }
  figcaption { margin-top:8px; letter-spacing:2px; font-size:13px; color:#b8ab90;
    text-transform:uppercase; }
  .mostrador { background:#f4ead2; border-radius:50%; border:12px solid #171410;
    box-shadow: inset 0 0 0 3px #c8b28a, 0 10px 22px rgba(0,0,0,.5); }
  .tambores { display:flex; gap:4px; justify-content:center; }
  .tambor { width:34px; height:48px; border-radius:5px; background:#171410;
    border:2px solid #c8b28a; color:#f2e7c9; font-family:ui-monospace,Menlo,Consolas,monospace;
    font-size:27px; display:flex; align-items:center; justify-content:center;
    box-shadow: inset 0 8px 8px rgba(0,0,0,.8), inset 0 -8px 8px rgba(0,0,0,.8); }
  .luzes { display:flex; flex-direction:column; gap:8px; margin:22px auto 0; max-width:760px; }
  .luz { display:flex; gap:12px; align-items:center; background:#2b2620; border-radius:10px;
    padding:10px 16px; border:1.5px solid #5d5342; }
  .luz .bolinha { width:18px; height:18px; border-radius:50%; flex:none;
    box-shadow:0 0 14px currentColor; }
  .luz.vencido .bolinha { background:#d64541; color:#d64541; }
  .luz.atencao .bolinha { background:#e8a13a; color:#e8a13a; }
  .luz.ok .bolinha { background:#57c46a; color:#57c46a; }
  .caderneta { background:#f7efdb; color:#2b2118; border-radius:10px; padding:18px 22px;
    margin-top:24px; box-shadow:0 8px 20px rgba(0,0,0,.45); }
  .caderneta h2 { margin:0 0 10px; font-size:20px; }
  .numeros { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
    gap:12px; margin-bottom:14px; }
  .numero { background:#fffaf0; border:1.5px solid #d8c49a; border-radius:8px;
    padding:10px 14px; }
  .numero .rotulo { font-size:12px; letter-spacing:1.5px; text-transform:uppercase;
    color:#7a5c3d; }
  .numero .valor { font-size:23px; font-weight:bold; }
  textarea { width:100%; height:150px; font-family:ui-monospace,Menlo,Consolas,monospace;
    font-size:12px; background:#fffaf0; border:1.5px solid #b99b6b; border-radius:6px;
    padding:8px; color:#2b2118; }
  button { font:inherit; font-weight:bold; cursor:pointer; border-radius:999px;
    border:2px solid #5d3a1e; padding:9px 20px; background:#e8a13a; color:#2b2118;
    box-shadow:0 3px 0 #5d3a1e; margin-top:12px; }
  button:active { transform:translateY(2px); box-shadow:0 1px 0 #5d3a1e; }
  .erro { color:#8f2d1d; font-weight:bold; }
  .rodape { text-align:center; color:#b8ab90; font-style:italic; margin-top:18px; font-size:14px; }
</style>
</head>
<body>
<main class="painel">
  <h1>ARA 690 · Automações do Carro</h1>
  <p class="sub">viagens, combustível e manutenção registrados sozinhos — no painel do carro antigo</p>
  <p class="veiculo" id="veiculo">carregando o Benedito…</p>

  <div class="instrumentos">
    <figure>
      <svg class="mostrador" width="300" height="300" viewBox="0 0 300 300" role="img" aria-label="Velocímetro do consumo">
        <g id="marcas-consumo"></g>
        <line id="agulha-consumo" x1="150" y1="150" x2="150" y2="46" stroke="#b3542e" stroke-width="6" stroke-linecap="round"/>
        <circle cx="150" cy="150" r="13" fill="#171410"/>
        <text id="leitura-consumo" x="150" y="216" text-anchor="middle" font-family="Georgia,serif" font-size="24" fill="#3a342c">– km/L</text>
      </svg>
      <figcaption>consumo médio</figcaption>
    </figure>
    <figure>
      <div class="tambores" id="tambores" aria-label="Odômetro"></div>
      <figcaption>odômetro (km)</figcaption>
      <svg class="mostrador" width="216" height="216" viewBox="0 0 216 216" role="img" aria-label="Medidor de combustível" style="margin-top:18px">
        <text x="34" y="160" font-family="Georgia,serif" font-size="22" fill="#b3542e">E</text>
        <text x="166" y="160" font-family="Georgia,serif" font-size="22" fill="#3e7a3a">F</text>
        <line id="agulha-tanque" x1="108" y1="108" x2="108" y2="30" stroke="#b3542e" stroke-width="6" stroke-linecap="round"/>
        <circle cx="108" cy="108" r="11" fill="#171410"/>
        <text id="leitura-autonomia" x="108" y="162" text-anchor="middle" font-family="Georgia,serif" font-size="19" fill="#3a342c">≈ – km</text>
      </svg>
      <figcaption>autonomia do tanque</figcaption>
    </figure>
  </div>

  <div class="luzes" id="luzes"></div>

  <section class="caderneta">
    <h2>Caderneta de bordo</h2>
    <div class="numeros" id="numeros"></div>
    <p style="margin:0 0 6px">Viagens, abastecimentos e manutenção (JSON editável):</p>
    <textarea id="entrada" spellcheck="false"></textarea>
    <button id="btn-relatorio">🚗 Atualizar o painel</button>
    <p class="erro" id="erro"></p>
  </section>

  <p class="rodape">Tudo local em 127.0.0.1:6900 — sem GPS, sem sensor, sem nuvem: o odômetro é o que você anota.</p>
</main>
<script>
const $ = id => document.getElementById(id);
function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
function br(v, casas=2){return v==null?"–":Number(v).toLocaleString("pt-BR",{minimumFractionDigits:casas,maximumFractionDigits:casas});}

// Marcas do velocímetro: 0..20 km/L.
(function(){
  let s = "";
  for (let v = 0; v <= 20; v += 2) {
    const a = (-120 + v / 20 * 240 - 90) * Math.PI / 180;
    const x1 = 150 + 118 * Math.cos(a), y1 = 150 + 118 * Math.sin(a);
    const x2 = 150 + 132 * Math.cos(a), y2 = 150 + 132 * Math.sin(a);
    const tx = 150 + 96 * Math.cos(a), ty = 150 + 96 * Math.sin(a);
    s += '<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="#3a342c" stroke-width="3"/>' +
         '<text x="'+tx+'" y="'+(ty+6)+'" text-anchor="middle" font-family="Georgia,serif" font-size="17" fill="#3a342c">'+v+'</text>';
  }
  $("marcas-consumo").innerHTML = s;
})();

function mostrar(r) {
  $("veiculo").textContent = r.veiculo + " · referência " + r.data_referencia;
  const consumo = r.consumo.medio_km_por_litro ?? 0;
  $("agulha-consumo").setAttribute("transform",
    "rotate(" + (-120 + Math.min(consumo, 20) / 20 * 240) + " 150 150)");
  $("leitura-consumo").textContent = br(r.consumo.medio_km_por_litro) + " km/L";
  const autonomia = r.consumo.autonomia_tanque_km ?? 0;
  $("agulha-tanque").setAttribute("transform",
    "rotate(" + (-120 + Math.min(autonomia / 700, 1) * 240) + " 108 108)");
  $("leitura-autonomia").textContent = "≈ " + autonomia + " km";
  $("tambores").innerHTML = String(Math.trunc(r.odometro_atual_km)).padStart(6, "0")
    .split("").map(d => '<div class="tambor">' + d + "</div>").join("");

  $("luzes").innerHTML = r.alertas.length
    ? r.alertas.map(a => '<div class="luz ' + a.nivel + '"><span class="bolinha"></span>' +
        esc(a.texto) + "</div>").join("")
    : '<div class="luz ok"><span class="bolinha"></span>nenhuma luz acesa — revisão em dia</div>';

  const cartoes = [
    ["viagens", r.viagens.total + " · " + br(r.viagens.km_total, 0) + " km"],
    ["maior viagem", r.viagens.maior ? r.viagens.maior.destino + " (" + br(r.viagens.maior.km, 0) + " km)" : "–"],
    ["combustível", "R$ " + br(r.custos.combustivel_total) + " · " + br(r.custos.litros_total, 1) + " L"],
    ["preço médio", "R$ " + br(r.custos.preco_medio_litro) + "/L"],
    ["custo combustível", "R$ " + br(r.custos.custo_km_combustivel) + "/km"],
    ["manutenção", "R$ " + br(r.custos.manutencao_total)],
    ["custo total", "R$ " + br(r.custos.custo_km_total) + "/km"],
    ["próxima revisão", br(r.revisao.proxima_km, 0) + " km ou " + r.revisao.proxima_data],
  ];
  $("numeros").innerHTML = cartoes.map(([rotulo, valor]) =>
    '<div class="numero"><div class="rotulo">' + rotulo + '</div><div class="valor">' +
    esc(valor) + "</div></div>").join("");
}

async function relatorio() {
  $("erro").textContent = "";
  let entrada;
  try { entrada = JSON.parse($("entrada").value); }
  catch (e) { $("erro").textContent = "JSON inválido: " + e.message; return; }
  const resp = await fetch("/api/relatorio", { method:"POST",
    headers:{"content-type":"application/json"}, body: JSON.stringify(entrada) });
  const dados = await resp.json();
  if (!resp.ok) { $("erro").textContent = dados.erro || "erro inesperado"; return; }
  mostrar(dados);
}
$("btn-relatorio").addEventListener("click", relatorio);

(async () => {
  const dados = await (await fetch("/api/demo")).json();
  $("entrada").value = JSON.stringify(dados.entrada, null, 2);
  mostrar(dados.relatorio);
})();
</script>
</body>
</html>
"""
