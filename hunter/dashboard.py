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
select.sort{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 10px;font-weight:600;font:inherit}
.lbl{display:none}
.src{display:inline-block;font-size:12px;font-weight:700;background:#eef2ff;color:#3730a3;border-radius:6px;padding:1px 7px}
.src.big{background:#ecfeff;color:#155e75}
details.feat{margin-top:8px;font-size:12px;max-width:420px}
details.feat summary{cursor:pointer;font-weight:700;color:#2563eb;list-style:none;padding:4px 0}
details.feat summary::-webkit-details-marker{display:none}
details.feat summary::before{content:"▸ ";}details.feat[open] summary::before{content:"▾ ";}
.fbox{background:#faf9f6;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin-top:4px}
.fbox h4{margin:8px 0 3px;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
.fbox h4:first-child{margin-top:0}
.pk{display:inline-block;background:#ede9fe;color:#5b21b6;border-radius:6px;padding:2px 7px;margin:2px 3px 0 0;font-weight:600}
.fbox ul{margin:0;padding-left:16px;columns:2;column-gap:16px}.fbox li{break-inside:avoid}
.cmt{white-space:pre-wrap;color:#444;max-height:160px;overflow:auto}
.sw{display:inline-block;width:10px;height:10px;border-radius:50%;border:1px solid #0003;vertical-align:-1px;margin-right:4px}
td,.car{overflow-wrap:anywhere}
@media (max-width:760px){
  header{padding:16px 14px 4px}h1{font-size:19px}.sub{font-size:12px}
  .bar,.stats{padding-left:14px;padding-right:14px}.wrap{padding:0 10px 30px}
  .stat{padding:6px 10px}.stat b{font-size:16px}
  thead{display:none}table,tbody,td{display:block;width:100%}table{border:0;background:none}
  tr{display:grid;grid-template-columns:46px minmax(0,1fr) minmax(0,1fr);gap:4px 10px;background:var(--card);border:1px solid var(--line);
     border-radius:12px;padding:12px;margin-bottom:12px}
  td{border:0!important;padding:0}
  td.c-tier{grid-row:span 2}
  td.c-photo{grid-column:2/4}td.c-photo img.ph{width:100%;height:190px}
  td.c-car{grid-column:1/4}
  td.c-price,td.c-deal,td.c-miles,td.c-dist{grid-column:auto}
  td.c-price{grid-column:1/3}
  td.c-hist,td.c-links{grid-column:1/4}
  td.c-listed{grid-column:auto}
  .lbl{display:block;font-size:11px;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
  .links a{display:inline-block;margin-right:14px;font-size:14px;padding:4px 0}
  .demo{margin:8px 14px}
}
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
   + `<button class="chip ${showGone?"on":""}" id="g">Show removed</button>`
   + `<select class="sort" id="sortSel">${[["score","Best score"],["price","Lowest price"],["deal_pct","Best deal"],["miles","Lowest miles"],["dist","Closest"],["year","Newest"]]
       .map(([k,l])=>`<option value="${k}" ${k===sortK?"selected":""}>Sort: ${l}</option>`).join("")}</select>`;
  $("#sortSel").onchange=e=>{sortK=e.target.value;sortDir=["price","miles","dist"].includes(sortK)?1:-1;render()};
  document.querySelectorAll("[data-t]").forEach(b=>b.onclick=()=>{tierOn.has(b.dataset.t)?tierOn.delete(b.dataset.t):tierOn.add(b.dataset.t);filters();render()});
  $("#g").onclick=()=>{showGone=!showGone;filters();render()};
}
const SW={red:"#a3121f",gray:"#7d7f82",grey:"#7d7f82",white:"#f4f4f2",black:"#111",blue:"#1f4e9c",silver:"#c4c6c8",
  quartz:"#cfc8bd",polymetal:"#5f6b73",green:"#2f5d50",orange:"#d2691e",yellow:"#e8c33a",brown:"#6b4a2f",tan:"#c9a77c",beige:"#d9c7a5"};
function swatch(c){const k=Object.keys(SW).find(k=>(c||"").toLowerCase().includes(k));return k?`<span class="sw" style="background:${SW[k]}"></span>`:""}
const SITES={"carvana.com":"Carvana","carmax.com":"CarMax","cars.com":"Cars.com","autotrader.com":"Autotrader",
  "cargurus.com":"CarGurus","ebay.com":"eBay Motors","facebook.com":"Facebook"};
function siteName(d){
  let h=(d.source||"").toLowerCase();
  if(!h && d.url){try{h=new URL(d.url).hostname}catch(e){}}
  h=h.replace(/^www\./,"");
  return SITES[h] || h || "dealer site";
}
function srcTag(d){const n=siteName(d), big=["Carvana","CarMax"].includes(n);
  return `<span class="src ${big?"big":""}">${esc(n)}</span>${big?'<span class="mute"> · ships/transfers</span>':""}`}
function featBox(d){
  const f=d.details||{}, pk=f.packages||[], op=f.options||[], fe=f.features||[];
  const n=pk.length+op.length+fe.length;
  let h=`<h4>Color</h4>${swatch(d.color)}Exterior: ${esc(d.color||"n/a")}<br>${swatch(d.interior_color)}Interior: ${esc(d.interior_color||"n/a")}`;
  if(pk.length) h+=`<h4>Mazda option codes</h4><div class="mute" style="margin-bottom:3px">Factory codes - ask the dealer or search the code to decode</div>`+pk.map(p=>`<span class="pk">${esc(p)}</span>`).join("");
  if(op.length) h+=`<h4>Options</h4><ul>${op.map(o=>`<li>${esc(o)}</li>`).join("")}</ul>`;
  if(fe.length) h+=`<h4>Features (${fe.length})</h4><ul>${fe.map(o=>`<li>${esc(o)}</li>`).join("")}</ul>`;
  if(!d.details) h+=`<h4>Options</h4><span class="mute">Not loaded yet - fetched on the next run.</span>`;
  else if(!n) h+=`<h4>Options</h4><span class="mute">Dealer didn't list options.</span>`;
  if(f.comments) h+=`<h4>Dealer notes</h4><div class="cmt">${esc(f.comments)}</div>`;
  return `<details class="feat"><summary>Color, options &amp; dealer notes${pk.length?` · ${pk.length} codes`:""}</summary><div class="fbox">${h}</div></details>`;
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
    return `<tr class="${d.gone?"gone":""}"><td class="c-tier"><div class="tier" style="background:var(--${d.tier})">${d.tier}</div><div class="score">${d.score}</div></td>
    <td class="c-photo">${d.photo?`<img class="ph" loading="lazy" src="${esc(d.photo)}" alt="">`:""}</td>
    <td class="car c-car"><b>${d.year} MX-5 RF ${esc(d.trim||"")}</b><div class="mute">${esc(d.color)} · ${esc(d.transmission||"trans. n/a")}</div><div class="mute">${esc(d.vin)}</div><div style="margin-top:3px">Listed on ${srcTag(d)}</div>${badges}<div class="parts">${parts}</div>${featBox(d)}</td>
    <td class="c-price"><span class="lbl">Price</span><b>${fmt$(d.price)}</b></td><td class="c-deal"><span class="lbl">vs market</span>${deal}</td><td class="c-miles"><span class="lbl">Miles</span>${fmtN(d.miles)}</td>
    <td class="c-dist"><span class="lbl">Distance</span>${d.dist==null?"—":fmtN(d.dist)+" mi"}<div class="mute">${esc(d.city)}, ${esc(d.state)}</div></td>
    <td class="c-hist" style="font-size:12px">${hist}${flags}</td>
    <td class="c-listed"><span class="lbl">Listed</span>${d.days??"—"}d<div class="mute">since ${esc(d.first_seen)}</div></td>
    <td class="links">${d.url?`<a href="${esc(d.url)}" target="_blank" rel="noopener">View on ${esc(siteName(d))} ↗</a>`:""}<a href="${esc(d.recall_url)}" target="_blank" rel="noopener">Open recalls ↗</a><span class="mute">${esc(d.dealer_name)}</span></td></tr>`}).join("")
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


def email_subject(rows: list[dict], alerts: list[dict]) -> str:
    if alerts:
        return f"MX-5 RF Hunter: {len(alerts)} new or price-drop match(es)"
    return f"MX-5 RF Hunter: nothing new ({sum(1 for r in rows if not r['gone'])} cars)"


def _email_item(d: dict, label: str = "") -> str:
    link = f' <a href="{html.escape(d["url"])}">listing</a>' if d.get("url") else ""
    tier = "" if d["gone"] else f"[{d['tier']}] "
    tail = f" - {label}" if label else ""
    return (f"<li><b>{tier}{d['year']} RF {html.escape(d['trim'] or '')}</b> - ${d['price']:,.0f}, "
            f"{d['miles']:,.0f} mi ({html.escape(d['city'] or '')}, {html.escape(d['state'] or '')}){tail}{link}</li>")


def _change_label(d: dict) -> str:
    if d["gone"]:
        return "REMOVED"
    if d["status"] == "new":
        return "NEW"
    word = "PRICE DROP" if d["status"] == "price_drop" else "PRICE UP"
    return f"{word} from ${d['prev_price']:,.0f}"


def email_html(rows: list[dict], alerts: list[dict], dashboard_path, warnings=(), top_n: int = 5) -> str:
    """Daily summary: alert-worthy cars, other changes, then the best current cars."""
    def section(title, items):
        return f"<h3>{title}</h3><ul>{''.join(items)}</ul>" if items else ""

    alerted = {a["vin"] for a in alerts}
    changed = [r for r in rows if r["vin"] not in alerted
               and (r["gone"] or r["status"] in ("new", "price_drop", "price_up"))]
    top = sorted((r for r in rows if not r["gone"]), key=lambda r: -r["score"])[:top_n]
    body = (section("Worth a look", [_email_item(a, _change_label(a)) for a in alerts])
            + section("Other changes", [_email_item(c, _change_label(c)) for c in changed]))
    if not body:
        body = "<p>No changes since the last run.</p>"
    warn = "".join(f"<p><b>Warning:</b> {html.escape(str(w))}</p>" for w in warnings)
    url = html.escape(str(dashboard_path))
    return (f"<h2>MX-5 RF Hunter</h2>{warn}{body}{section('Top cars now', [_email_item(r) for r in top])}"
            f'<p>Full dashboard: <a href="{url}">{url}</a></p>')
