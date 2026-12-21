import html
import json
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MX-5 RF Hunter</title>
<style>
:root{--bg:#f6f5f2;--card:#fff;--ink:#1c1c1e;--mute:#6b6b70;--line:#e4e2dc;
--S:#7c3aed;--A:#15803d;--B:#2563eb;--C:#b45309;--D:#c2410c;--F:#b91c1c}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:24px 28px 8px}h1{margin:0;font-size:22px}.sub{color:var(--mute);margin-top:4px}
.bar{display:flex;gap:8px;flex-wrap:wrap;padding:12px 28px;align-items:center}
.chip{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 12px;cursor:pointer;font-weight:600}
.chip.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.stats{display:flex;gap:10px;flex-wrap:wrap;padding:4px 28px 12px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px}
.stat b{display:block;font-size:18px}.stat span{color:var(--mute);font-size:12px}
.wrap{padding:0 28px 40px;overflow-x:auto}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
th{text-align:left;font-size:12px;color:var(--mute);font-weight:600;padding:10px;border-bottom:1px solid var(--line);cursor:pointer;white-space:nowrap;user-select:none}
th:hover{color:var(--ink)}td{padding:10px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}tr.gone{opacity:.45}
.tier{display:inline-grid;place-items:center;width:38px;height:38px;border-radius:9px;color:#fff;font-weight:800;font-size:18px}
.score{font-size:11px;color:var(--mute);text-align:center;margin-top:2px}
img.ph{width:120px;height:80px;object-fit:cover;border-radius:6px;background:#ddd;display:block}
.car b{font-size:15px}.mute{color:var(--mute);font-size:12px}
.badge{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;margin:2px 4px 0 0}
.new{background:#dcfce7;color:#166534}.drop{background:#dbeafe;color:#1e40af}.up{background:#fee2e2;color:#991b1b}.gonebadge{background:#e5e5e5;color:#555}
.good{color:#15803d;font-weight:700}.bad{color:#b91c1c;font-weight:700}
.flag{font-size:12px;color:#92400e}.parts{font-size:11px;color:var(--mute)}
a{color:#2563eb}.links a{display:block;font-size:12px}
.demo{background:#fef3c7;border:1px solid #f59e0b;padding:10px 14px;margin:8px 28px;border-radius:8px}
</style></head><body>
<header><h1>MX-5 RF Grand Touring &middot; Manual</h1>
<div class="sub" id="sub"></div></header>
__DEMO__
<div class="stats" id="stats"></div>
<div class="bar" id="filters"></div>
<div class="wrap"><table><thead><tr>
<th data-k="score">Tier</th><th></th><th data-k="year">Car</th><th data-k="price">Price</th>
<th data-k="deal_pct">vs Market</th><th data-k="miles">Miles</th><th data-k="dist">Distance</th>
<th>History &amp; flags</th><th data-k="days">Listed</th><th>Links</th></tr></thead>
<tbody id="rows"></tbody></table></div>
<script>
const DATA = __DATA__;
const META = __META__;
const $ = s => document.querySelector(s);
const fmt$ = n => n==null ? "—" : "$" + Math.round(n).toLocaleString();
const fmtN = n => n==null ? "—" : Math.round(n).toLocaleString();
let sortK = "score", sortDir = -1, tierOn = new Set("SABCDF"), showGone = false;
$("#sub").textContent = `${META.criteria} · Updated ${META.run_at} · Valuation: ${META.model}`;
function stats(){
  const act = DATA.filter(d=>!d.gone), c = t => act.filter(d=>d.tier===t).length;
  $("#stats").innerHTML = [["Matching cars",act.length],["New today",act.filter(d=>d.status==="new").length],
    ["Price drops",act.filter(d=>d.status==="price_drop").length],["S / A tier",c("S")+" / "+c("A")],
    ["Removed",DATA.filter(d=>d.gone).length]].map(([k,v])=>`<div class="stat"><b>${v}</b><span>${k}</span></div>`).join("");
}
function filters(){
  $("#filters").innerHTML = [..."SABCDF"].map(t=>`<button class="chip ${tierOn.has(t)?"on":""}" data-t="${t}">${t}</button>`).join("")
   + `<button class="chip ${showGone?"on":""}" id="g">Show removed</button>`;
  document.querySelectorAll("[data-t]").forEach(b=>b.onclick=()=>{tierOn.has(b.dataset.t)?tierOn.delete(b.dataset.t):tierOn.add(b.dataset.t);filters();render()});
  $("#g").onclick=()=>{showGone=!showGone;filters();render()};
}
function esc(s){return String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function render(){
  const rows = DATA.filter(d=>tierOn.has(d.tier) && (showGone || !d.gone))
    .sort((a,b)=>((a[sortK]??-1e9)>(b[sortK]??-1e9)?1:-1)*sortDir);
  $("#rows").innerHTML = rows.map(d=>{
    const badges = (d.gone?'<span class="badge gonebadge">REMOVED</span>':"")
      + (d.status==="new"?'<span class="badge new">NEW</span>':"")
      + (d.status==="price_drop"?`<span class="badge drop">DROP from ${fmt$(d.prev_price)}</span>`:"")
      + (d.status==="price_up"?`<span class="badge up">UP from ${fmt$(d.prev_price)}</span>`:"");
    const deal = d.deal_pct==null ? "—" : `<span class="${d.deal_pct>=0?"good":"bad"}">${(Math.abs(d.deal_pct)*100).toFixed(1)}% ${d.deal_pct>=0?"under":"over"}</span><div class="mute">fair ${fmt$(d.fair)}</div>`;
    const hist = [d.carfax_clean_title===true?"✅ Clean title (dealer)":d.carfax_clean_title===false?"⛔ Not clean title":"❔ Title/accidents unknown",
      d.carfax_1_owner===true?"✅ 1 owner":d.carfax_1_owner===false?"Multiple owners":"❔ Owners unknown"].join("<br>");
    const flags = [...d.flags,...d.notes].map(f=>`<div class="flag">⚠ ${esc(f)}</div>`).join("");
    const parts = Object.entries(d.parts).map(([k,v])=>`${k} ${v}`).join(" · ");
    return `<tr class="${d.gone?"gone":""}"><td><div class="tier" style="background:var(--${d.tier})">${d.tier}</div><div class="score">${d.score}</div></td>
    <td>${d.photo?`<img class="ph" loading="lazy" src="${esc(d.photo)}" alt="">`:""}</td>
    <td class="car"><b>${d.year} MX-5 RF ${esc(d.trim||"")}</b><div class="mute">${esc(d.color)} · ${esc(d.transmission||"trans. n/a")}</div><div class="mute">${esc(d.vin)}</div>${badges}<div class="parts">${parts}</div></td>
    <td><b>${fmt$(d.price)}</b></td><td>${deal}</td><td>${fmtN(d.miles)}</td>
    <td>${d.dist==null?"—":fmtN(d.dist)+" mi"}<div class="mute">${esc(d.city)}, ${esc(d.state)}</div></td>
    <td style="font-size:12px">${hist}${flags}</td>
    <td>${d.days??"—"}d<div class="mute">since ${esc(d.first_seen)}</div></td>
    <td class="links">${d.url?`<a href="${esc(d.url)}" target="_blank" rel="noopener">Listing ↗</a>`:""}<a href="${esc(d.recall_url)}" target="_blank" rel="noopener">Open recalls ↗</a><span class="mute">${esc(d.dealer_name)}</span></td></tr>`}).join("")
    || `<tr><td colspan="10" style="text-align:center;padding:30px;color:#888">No cars match these filters right now.</td></tr>`;
}
document.querySelectorAll("th[data-k]").forEach(th=>th.onclick=()=>{const k=th.dataset.k;sortDir = sortK===k?-sortDir:-1;sortK=k;render()});
if (META.warnings && META.warnings.length) document.querySelector("header").insertAdjacentHTML("afterend",
  META.warnings.map(w=>`<div class="demo">⚠ ${esc(w)}</div>`).join(""));
stats();filters();render();
</script></body></html>"""


def write(path: Path, rows: list[dict], meta: dict, demo: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    safe = lambda o: json.dumps(o, default=str).replace("</", "<\\/")
    demo_html = ('<div class="demo"><b>DEMO DATA</b> - these listings are fake. Add your MarketCheck key '
                 'to .env and run again for real results.</div>') if demo else ""
    out = (TEMPLATE.replace("__DATA__", safe(rows)).replace("__META__", safe(meta))
           .replace("__DEMO__", demo_html))
    path.write_text(out, encoding="utf-8")
    return path


def email_html(items: list[dict], dashboard_path) -> str:
    li = "".join(
        f"<li><b>[{d['tier']}] {d['year']} RF {html.escape(d['trim'])}</b> - ${d['price']:,.0f}, "
        f"{d['miles']:,.0f} mi, {d['dist'] or 0:,.0f} mi away ({html.escape(d['city'])}, {d['state']}) "
        f"- {'NEW' if d['status']=='new' else 'PRICE DROP'} "
        f"{'<a href=\"'+html.escape(d['url'])+'\">listing</a>' if d['url'] else ''}</li>" for d in items)
    return f"<h2>MX-5 RF Hunter</h2><ul>{li}</ul><p>Full dashboard: <a href=\"{html.escape(str(dashboard_path))}\">{html.escape(str(dashboard_path))}</a></p>"
