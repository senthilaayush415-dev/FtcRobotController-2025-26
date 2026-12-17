"""Firefly v0.5 lightweight interactive viewer (single self-contained HTML, Plotly from cdn.jsdelivr.net).
Meshes are tessellated from the same build123d objects the CAD source exports, then decimated.
usage: python viewer5.py --src /path/firefly5.py --verif verification_results.csv --out Firefly_v0.5_viewer.html"""
import sys, os, json, argparse, csv, time
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True); ap.add_argument("--verif", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--budget", type=int, default=60000, help="total triangle budget")
A = ap.parse_args()
OUT = os.path.abspath(A.out); VER = os.path.abspath(A.verif); SRC = os.path.abspath(A.src)
os.chdir(os.path.dirname(SRC)); t0 = time.time()
_src = open(SRC).read()
exec(_src[_src.index("# %% CELL 2"):_src.index("# %% CELL 10")])
if "def make_belt(" in _src:
    _i = _src.index("def make_belt("); _j = _src.index("\n", _src.index("return outer - inner", _i)) + 1
    exec(_src[_i:_j])
print(f"CAD built {time.time()-t0:.0f} s", flush=True)
import pyvista as pv

HW = ("shaft", "bearing", "eclip", "hub", "pulley", "screw", "collar_gobilda", "gobilda", "pinion", "race", "nut", "motor",
      "servo", "wheel", "2800", "2802", "2812", "1611", "1908", "2106", "1309", "3417", "3208", "3613", "5203", "2000-", "axle", "roller_brg")
SHOOT_W = ("side_plate", "brace", "shooter_guard", "belt_cover", "floating_ramp", "belt")
XFER_W = ("transfer", "lift", "gate", "funnel")
def group(name, where):
    n = name.lower()
    if "rev" in n or "sensor" in n or "home_switch" in n: return "sensors"
    if any(w in n for w in HW) and "bracket" not in n and "guard" not in n: return "vendor"
    if any(w in n for w in SHOOT_W): return "shooter"
    if any(w in n for w in XFER_W): return "transfer"
    return "rotating" if where == "rot" else "stationary"
COL = dict(stationary="#4a4f57", rotating="#6b7380", shooter="#3c4046", transfer="#e8711c", sensors="#1f8fff", vendor="#b8bdc4")
def colour(name, g):
    n = name.lower()
    if "motor" in n or "5203" in n: return "#d9a21b"
    if "wheel" in n or "3613" in n: return "#5fae35"
    if "servo" in n or "2000-" in n: return "#1d1f22"
    if n.startswith("belt"): return "#222222"
    if "ramp" in n: return "#e8711c"
    return COL[g]

def tri(shape, tol=0.3):
    try: v, f = shape.tessellate(tol, 0.35)
    except Exception: return None
    if not f: return None
    V = np.array([[p.X, p.Y, p.Z] for p in v]); F = np.asarray(f, dtype=np.int64)
    return pv.PolyData(V, np.hstack([np.full((len(F), 1), 3), F]).ravel()).clean()

def collect(ball_name):
    rot, stat = turret_parts(ball_name, export=True)
    it = [(k, v, "rot") for k, v in rot.items()] + [(k, v, "stat") for k, v in stat.items()]
    try: it.append(("belt_3412_0445", make_belt(), "rot"))
    except Exception as e: print("belt skipped", e)
    it.append((ball_name, ball(BALLS[ball_name], ball_at_pinch(BALLS[ball_name])), "rot"))
    return it

items = {}
for bn in ("POLLEN", "NECTAR"):
    for k, v, w in collect(bn):
        if bn == "NECTAR" and k in items and k != "floating_ramp": continue
        key = k if k not in ("floating_ramp",) else f"floating_ramp_{bn}"
        if k in BALLS: key = k
        items[key] = (v, w)
print(f"{len(items)} items, {time.time()-t0:.0f} s", flush=True)

meshes = {}
for k, (v, w) in items.items():
    m = tri(v)
    if m is not None and m.n_cells: meshes[k] = (m, w)
total = sum(m.n_cells for m, _ in meshes.values())
scale = min(1.0, A.budget/total)
traces = []
for k, (m, w) in meshes.items():
    tgt = max(60, int(m.n_cells*scale)) if m.n_cells > 200 else m.n_cells
    if tgt < m.n_cells:
        try: m = m.triangulate().decimate_pro(1 - tgt/m.n_cells, preserve_topology=False).clean()
        except Exception: pass
    if not m.n_cells: continue
    F = m.faces.reshape(-1, 4)[:, 1:]
    g = "ball" if k in BALLS else group(k, w)
    traces.append(dict(name=k, g=g, rot=(w == "rot"), c=colour(k, g) if g != "ball" else ("#f2c230" if k == "POLLEN" else "#7a46b8"),
                       v=np.round(m.points, 1).ravel().tolist(), f=F.ravel().astype(int).tolist()))
print(f"triangles {total} -> {sum(len(t['f'])//3 for t in traces)}", flush=True)

rows = list(csv.DictReader(open(VER)))
cols = rows[0].keys() if rows else []
def get(r, *names):
    for n in names:
        if n in r: return r[n]
    return ""
summ = {}
lines = []
for r in rows:
    st = get(r, "result", "status", "Result").upper()
    st = "PASS" if st.startswith("PASS") or st == "TRUE" else st
    summ[st] = summ.get(st, 0) + 1
    if st not in ("PASS", "INFO", ""):
        lines.append(f"{st}: {get(r, 'check', 'name', 'Check')} - {get(r, 'detail', 'details', 'value')}"[:220])

DATA = json.dumps(dict(traces=traces, summary=summ, issues=lines[:12]), separators=(",", ":"))
HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Firefly v0.5 viewer</title>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"></script>
<style>body{margin:0;font:13px system-ui,Arial,sans-serif;background:#f4f5f7;color:#222}#wrap{display:flex;height:100vh}
#side{width:250px;padding:12px;overflow:auto;background:#fff;border-right:1px solid #ddd;box-sizing:border-box}#plot{flex:1}
h1{font-size:15px;margin:0 0 4px}h2{font-size:12px;margin:14px 0 4px;text-transform:uppercase;color:#666}label{display:block;margin:3px 0}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}.note{color:#777;font-size:11px}
.pass{color:#1a7f37}.fail{color:#c62828}.open{color:#b26a00}#iss{font-size:11px;color:#444}</style></head><body>
<div id="wrap"><div id="side"><h1>Firefly v0.5 turret</h1><div class="note">CAD-derived, decimated meshes. Geometry computed checks only: not physically validated.</div>
<h2>Groups</h2><div id="grp"></div><h2>Piece in pinch</h2>
<label><input type="radio" name="b" value="POLLEN" checked> POLLEN</label><label><input type="radio" name="b" value="NECTAR"> NECTAR</label>
<h2>Turret angle <span id="av">0</span>&deg;</h2><input id="ang" type="range" min="-159" max="159" value="0" step="1" style="width:100%">
<div class="note">Software limit &plusmn;159&deg;</div><h2>Verification (goBILDA mode)</h2><div id="sum"></div><div id="iss"></div></div>
<div id="plot"></div></div>
<script>
const D = __DATA__;
const G = {stationary:"Stationary",rotating:"Rotating",shooter:"Shooter head",transfer:"Transfer",sensors:"Sensors (REV)",vendor:"Vendor hardware",ball:"Game piece"};
const COL = {stationary:"#4a4f57",rotating:"#6b7380",shooter:"#3c4046",transfer:"#e8711c",sensors:"#1f8fff",vendor:"#b8bdc4",ball:"#f2c230"};
let on = {}; Object.keys(G).forEach(k=>on[k]=true); let piece="POLLEN", ang=0;
const T = D.traces.map(t=>{const n=t.v.length/3, x=new Float32Array(n), y=new Float32Array(n), z=new Float32Array(n);
  for(let i=0;i<n;i++){x[i]=t.v[3*i];y[i]=t.v[3*i+1];z[i]=t.v[3*i+2];}
  const m=t.f.length/3, I=new Int32Array(m), J=new Int32Array(m), K=new Int32Array(m);
  for(let i=0;i<m;i++){I[i]=t.f[3*i];J[i]=t.f[3*i+1];K[i]=t.f[3*i+2];}
  return {t,x,y,z,I,J,K};});
function visible(t){ if(!on[t.g]) return false;
  if(t.name.startsWith("floating_ramp_")) return t.name.endsWith(piece);
  if(t.g==="ball") return t.name===piece; return true; }
function rotXY(o){ if(!o.t.rot||ang===0) return [Array.from(o.x),Array.from(o.y)];
  const c=Math.cos(ang*Math.PI/180), s=Math.sin(ang*Math.PI/180), n=o.x.length, X=new Array(n), Y=new Array(n);
  for(let i=0;i<n;i++){X[i]=c*o.x[i]-s*o.y[i];Y[i]=s*o.x[i]+c*o.y[i];} return [X,Y]; }
function build(){ return T.map(o=>{const [X,Y]=rotXY(o); return {type:"mesh3d",name:o.t.name,x:X,y:Y,z:Array.from(o.z),
  i:Array.from(o.I),j:Array.from(o.J),k:Array.from(o.K),color:o.t.c,flatshading:true,visible:visible(o.t),
  lighting:{ambient:0.45,diffuse:0.75,specular:0.15,roughness:0.6},hovertemplate:o.t.name+"<extra></extra>",showlegend:false};}); }
const layout={margin:{l:0,r:0,t:0,b:0},paper_bgcolor:"#f4f5f7",scene:{aspectmode:"data",xaxis:{visible:false},yaxis:{visible:false},zaxis:{visible:false},
  camera:{eye:{x:1.5,y:-1.5,z:0.9}}}};
Plotly.newPlot("plot", build(), layout, {responsive:true, displaylogo:false});
function refreshVis(){ Plotly.restyle("plot", {visible:T.map(o=>visible(o.t))}); }
function refreshRot(){ const idx=[], xs=[], ys=[]; T.forEach((o,i)=>{ if(o.t.rot){ const [X,Y]=rotXY(o); idx.push(i); xs.push(X); ys.push(Y);} });
  Plotly.restyle("plot", {x:xs, y:ys}, idx); }
const grp=document.getElementById("grp"); Object.keys(G).forEach(k=>{ if(!T.some(o=>o.t.g===k)) return;
  const l=document.createElement("label"); l.innerHTML=`<input type="checkbox" checked data-g="${k}"><span class="sw" style="background:${COL[k]}"></span>${G[k]}`;
  grp.appendChild(l); });
grp.addEventListener("change", e=>{ on[e.target.dataset.g]=e.target.checked; refreshVis(); });
document.querySelectorAll('input[name=b]').forEach(r=>r.addEventListener("change", e=>{ piece=e.target.value; refreshVis(); }));
let pend=null; document.getElementById("ang").addEventListener("input", e=>{ ang=+e.target.value; document.getElementById("av").textContent=ang;
  if(pend) cancelAnimationFrame(pend); pend=requestAnimationFrame(refreshRot); });
const s=D.summary; document.getElementById("sum").innerHTML=Object.keys(s).map(k=>`<span class="${k.toLowerCase()}"><b>${k}</b> ${s[k]}</span>`).join(" &nbsp; ");
document.getElementById("iss").innerHTML=D.issues.map(x=>`<p>${x.replace(/</g,"&lt;")}</p>`).join("");
</script></body></html>"""
open(OUT, "w").write(HTML.replace("__DATA__", DATA))
print(f"wrote {OUT} {os.path.getsize(OUT)/1e6:.2f} MB, {len(traces)} traces, {time.time()-t0:.0f} s")
