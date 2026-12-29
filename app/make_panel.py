"""Builds app/online/panel.html from the owner's control_panel.html (which stays untouched for laptop use).
Run from the project folder:  python app/make_panel.py
Re-run after changing control_panel.html. Every replacement is checked; the script stops if one is missing.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "control_panel.html")
OUT = os.path.join(ROOT, "app", "online", "panel.html")

FIELDSET = """<fieldset>
    <legend>Online agent</legend>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button class="ghost" id="runBtn" style="font-weight:600;border-color:var(--co2);color:var(--co2)">Run now</button>
      <button class="ghost" id="pauseBtn" data-paused="false">Pause agent</button>
    </div>
    <p id="runMsg" role="status" style="font-size:13px;color:var(--warn);margin:8px 0 0"></p>
    <div id="digest" style="font-size:13px;margin:10px 0 0"></div>
    <div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap">
      <button class="ghost" id="readBtn">Mark digest read</button>
    </div>
    <p id="usage" style="font-size:12px;color:var(--mute);margin:8px 0 0"></p>
    <div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--line);font-size:12px;color:var(--mute)">
      <p style="margin:0 0 6px"><b>Weekly search:</b> Sunday 09:00, set in GitHub (later n8n).</p>
      <p style="margin:0 0 6px"><button class="ghost" disabled>Allow scheduled starts</button> Only on your computer</p>
      <p style="margin:0">Searching the stores: Only on your computer. Run the search with Claude on your laptop, then push results.json.</p>
    </div>
  </fieldset>"""

SCRIPT = r"""/* Online: every call goes to this app, behind the sign-in. Run now uses the same limits as /run. */
const AJ={"X-Requested-With":"dashboard"};let lastAt=null,paused=false,lastRun=null;
async function api(path,method){
  const r=await fetch(path,{method:method||"GET",headers:AJ,credentials:"same-origin"});
  if(r.status===401){location.href="/login";throw new Error("signed out")}
  let j={};try{j=await r.json()}catch(e){}
  return [r.status,j];
}
const when=t=>{try{return new Date(t).toLocaleString()}catch(e){return t}};
function isRead(at){try{return localStorage.getItem("lf-digest-read")===at}catch(e){return false}}
function showDigest(){
  const d=$("digest");if(!lastRun){d.innerHTML='<span style="color:var(--mute)">No run yet since the app started. Press Run now.</span>';return}
  if(!lastRun.ok){d.innerHTML=`<b style="color:var(--bad)">Last run failed</b> (${esc(when(lastRun.at))}): ${esc(lastRun.summary||"")}`;return}
  const r=lastRun.result||{},al=r.alerts||[],sl=r.shortlist||[];
  const news=sl.filter(x=>x.new||x.price_changed);
  d.innerHTML=`<p style="margin:0 0 4px"><b>Last digest</b> ${isRead(lastRun.at)?'<span style="color:var(--mute)">(read)</span>':'<span style="color:var(--co2)">(unread)</span>'}<br>
  <span style="color:var(--mute)">${esc(when(lastRun.at))} · from ${esc(lastRun.source)} · ${esc(r.verifier||"")} · ${esc(r.source||"")}</span></p>
  <p style="margin:0 0 4px">${esc(r.summary||"")}</p>
  ${al.length?`<ul style="margin:4px 0;padding-left:18px;color:var(--warn)">${al.map(a=>`<li>${esc(a)}</li>`).join("")}</ul>`:""}
  ${news.length?`<p style="margin:4px 0 0"><b>New or price changed:</b></p><ul style="margin:2px 0;padding-left:18px">${news.slice(0,10).map(x=>`<li>${esc(x.model)}: ${x.best_price_ils!=null?esc(nis(x.best_price_ils)):"price unknown"}${x.new?" (new)":""}${x.price_changed?" (price changed)":""}</li>`).join("")}</ul>`:""}`;
}
function showOverview(o){
  paused=!!o.paused;
  $("ctlPill").textContent=paused?"Agent PAUSED (kill switch on)":"Agent running";
  $("pauseBtn").textContent=paused?"Resume agent":"Pause agent";
  $("modePill").textContent=o.mode==="live"?"Live (Claude API)":"Demo data (mock)";
  $("shadowPill").textContent=o.shadow?"Shadow mode":"SHADOW OFF";
  $("usage").textContent=`Runs today ${o.runs_today}/${o.runs_cap} · tokens ${o.tokens_today}/${o.tokens_cap} · memory: ${o.remembered} items since ${when(o.started_at)} (erased when the free host sleeps)`;
  lastRun=(o.results||[])[0]||null;showDigest();
  if(lastRun&&lastRun.ok&&lastRun.at!==lastAt&&lastRun.result&&lastRun.result.results){
    lastAt=lastRun.at;try{load(lastRun.result.results,"Run "+when(lastRun.at)+" ("+lastRun.source+")")}catch(e){}
  }
}
async function refresh(){
  try{const [c,o]=await api("/api/overview");if(c!==200)throw new Error("HTTP "+c);showOverview(o);if($("runMsg").dataset.wake)$("runMsg").textContent="";delete $("runMsg").dataset.wake;return true}
  catch(e){if(e.message!=="signed out"){$("ctlPill").textContent="App is waking up…";$("runMsg").textContent="The free host may be asleep (about a minute). Trying again by itself.";$("runMsg").dataset.wake="1"}return false}
}
async function loop(){const ok=await refresh();setTimeout(loop,ok?30000:10000)}
$("runBtn").addEventListener("click",async()=>{
  const b=$("runBtn");b.disabled=true;$("runMsg").textContent="Running…";
  try{const [c,j]=await api("/api/run","POST");
    $("runMsg").textContent=c===200?"Done: "+(j.summary||""):c===423?"Paused: press Resume agent first.":c===429?"Limit reached: "+(j.error||""):"Run failed: "+(j.error||("HTTP "+c));
  }catch(e){$("runMsg").textContent="Could not start the run: "+e.message}
  b.disabled=false;refresh();
});
$("pauseBtn").addEventListener("click",async()=>{try{await api(paused?"/api/resume":"/api/pause","POST")}catch(e){}refresh()});
$("readBtn").addEventListener("click",()=>{if(!lastRun)return;try{localStorage.setItem("lf-digest-read",lastRun.at)}catch(e){}showDigest()});
"""

HEADER_PILLS = """<span class="pill" id="ctlPill">Agent status: checking…</span>
    <span class="pill" id="modePill">…</span>
    <span class="pill" id="shadowPill">Shadow mode</span>"""
HEADER_LINKS = """<label class="btn">Load results.json<input type="file" id="fileIn" accept=".json,application/json"></label>
    <a class="pill" href="/runs" style="color:inherit">Run history</a>
    <form method="post" action="/logout" style="display:inline;margin:0"><button class="pill" style="border:0;color:inherit;cursor:pointer;font:inherit">Sign out</button></form>"""


def sub(text, pattern, repl, flags=re.S):
    new, n = re.subn(pattern, lambda m: repl, text, count=1, flags=flags)
    if n != 1:
        sys.exit("make_panel: pattern not found: " + pattern[:60])
    return new


def build(html):
    html = sub(html, r"<title>.*?</title>", "<title>Laptop finder · online</title>")
    html = sub(html, r"<h1>Laptop finder: control panel</h1>", "<h1>Laptop finder: online panel</h1>")
    html = sub(html, r'<span class="pill" id="ctlPill">[^<]*</span>', HEADER_PILLS)
    html = sub(html, r'<label class="btn">Load results\.json<input type="file" id="fileIn"[^>]*></label>', HEADER_LINKS)
    html = sub(html, r"<fieldset>\s*<legend>Scheduler and pause</legend>.*?</fieldset>", FIELDSET)
    html = sub(html, r"\nconst RESULTS=\{.*?\};\n", "\nconst RESULTS=null; /* online: results come from the last run */\n")
    html = sub(html, r"/\* Scheduler and pause:.*?refreshCtl\(\);setInterval\(refreshCtl,15000\);\n", SCRIPT)
    html = sub(html, r'weights\(\);load\(RESULTS,"Agent results"\);', 'weights();load(DEMO,"Demo data");loop();')
    for gone in ("127.0.0.1", "control_helper", "projSel", "schedSel", "helper("):
        if gone in html:
            sys.exit("make_panel: laptop-only code left in the online panel: " + gone)
    return html


if __name__ == "__main__":
    with open(SRC, encoding="utf-8") as f:
        out = build(f.read())
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)
    print("wrote", os.path.relpath(OUT, ROOT), len(out), "bytes")
