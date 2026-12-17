"""CAD-derived renders and an interactive Plotly viewer, tessellated from the same build123d objects that are exported.
usage: xvfb-run -a python render.py <out_dir> <mode: gobilda|printed_roller>"""
import sys, os, math, numpy as np
OUT = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else "gobilda"
os.makedirs(OUT, exist_ok=True)
os.chdir("/home/claude/v2/v4/run_gb" if MODE == "gobilda" else "/home/claude/v2/v4/run_roller")
src = open("firefly4.py").read()
src = src[src.index("# %% CELL 2"):src.index("# %% CELL 10")]
exec(src)
import pyvista as pv
pv.OFF_SCREEN = True
def poly(shape, tol=0.25):
    v, f = shape.tessellate(tol, 0.3)
    if not f: return None
    V = np.array([[p.X, p.Y, p.Z] for p in v]); F = np.hstack([[3, *t] for t in f])
    return pv.PolyData(V, F)
VENDOR_KEYS = ("motor", "wheel", "hub", "pulley", "bearing", "shaft", "servo", "gobilda", "eclip", "screw", "collar", "pinion", "roller_", "axle")
def color(k):
    if any(t in k for t in ("side_plate", "belt_cover", "base_plate", "rotating_plate", "mount_rail", "lift_frame", "transfer_frame", "brace", "spacer", "bracket")): return "#3a3d42"
    if "ball" in k or k in ("POLLEN", "NECTAR"): return "#e8c13a" if "POLLEN" in k else "#6b3fa0"
    if "servo" in k: return "#202020"
    if "motor" in k: return "#d9a400"
    if "wheel" in k and "hub" not in k: return "#7fbf3f"
    if any(t in k for t in VENDOR_KEYS): return "#b8bcc2"
    if "belt" in k: return "#303030"
    if "robot" in k or "platform" in k and "lift" not in k: return "#9fb6cc"
    return "#3a3d42" if any(t in k for t in ("side_plate", "base", "rotating", "rail", "frame", "brace", "spacer")) else "#ff7a1a"
def scene(rot, stat, angle=0.0, explode=0.0, balls=(), lift=None):
    items = []
    for i, (k, v) in enumerate(rot.items()):
        items.append((k, v.moved(Location((0, 0, explode*(1 + (i % 6))), (0, 0, angle)))))
    for k, v in stat.items():
        items.append((k, v.moved(Location((0, 0, -explode*(0 if "base" in k else 1))))))
    for nm, c in balls: items.append((nm, c.moved(Location((0, 0, 0), (0, 0, angle)))))
    return items
def render(items, path, view, zoom=1.5, clip=None, size=(1600, 1100), title=""):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background("white")
    for k, s in items:
        m = poly(s)
        if m is None: continue
        if clip is not None:
            m = m.clip(normal=clip[0], origin=clip[1], invert=False)
            if m.n_points == 0: continue
        p.add_mesh(m, color=color(k), smooth_shading=False, specular=0.2, show_edges=False)
    p.enable_anti_aliasing("ssaa")
    if view == "iso": p.view_isometric(); p.camera.azimuth = -35; p.camera.elevation = 10
    elif view == "front": p.view_xz(negative=False)
    elif view == "rear": p.view_xz(negative=True)
    elif view == "top": p.view_xy()
    elif view == "side": p.view_yz()
    p.camera.zoom(zoom)
    if title: p.add_text(title, font_size=11, color="black")
    p.screenshot(path); p.close()
_fb = open("firefly4.py").read(); exec(_fb[_fb.index("def make_belt(c_off=0.0):"):_fb.index("BELT = make_belt()")])
rot, stat = turret_parts("POLLEN", export=True)
belt = make_belt()
rot["belt_3412_0445"] = belt
base = scene(rot, stat)
printed = {**STATIC, **ROT, **SHOOT, **XFER, "floating_ramp": RAMPS["POLLEN"], "lift_platform": make_platform(TH_LO, TH_HI),
           "gate_slab": make_gate(False), "gate_link": make_gate_link(False), "gate_crank": make_gate_crank(False),
           "lift_bar_hub_A0near": bar((0, 0), (LIFT_L, 0), 0, BAR_T, hub=True), "lift_bar_hex_A1": bar((0, 0), (LIFT_L, 0), 0, BAR_T, sync="hex")}
printed = {k: v for k, v in printed.items() if "spacer_" not in k or k == "spacer_ring"}
# interactive Plotly viewer (same tessellation, coarser)
import plotly.graph_objects as go
fig = go.Figure()
for k, s in base:
    m = poly(s, tol=0.6)
    if m is None: continue
    m = m.clean()
    try:
        m = m.extract_cells_by_type(pv.CellType.TRIANGLE).extract_surface()
        if m.n_cells > 3000: m = m.decimate(1 - 3000/m.n_cells)
    except Exception as e: print("no decimation for", k, e)
    f = m.faces.reshape(-1, 4)[:, 1:].astype("int32"); V = m.points.astype('float32').round(1)
    fig.add_trace(go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=color(k), name=k, flatshading=True,
                            hovertemplate=k + "<extra></extra>", showlegend=True, lighting=dict(ambient=0.5, diffuse=0.8)))
fig.update_layout(scene=dict(aspectmode="data", xaxis_title="x mm", yaxis_title="y mm", zaxis_title="z mm (turret frame)"),
                  title=f"Firefly v0.4 ({MODE}) - CAD-derived interactive view (click legend items to hide parts)", margin=dict(l=0, r=0, t=40, b=0))
html = fig.to_html(include_plotlyjs="cdn", full_html=True)
html = html.replace("<head>", '<head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Firefly v0.4 interactive turret</title><meta name="claude:search" content="Interactive 3D view of the Firefly v0.4 FTC turret shooter, tessellated from the build123d CAD. Rotate, zoom and click legend entries to hide parts such as side plates, lift, gate and goBILDA hardware. Engineering CAD viewer.">', 1)
if not html.lstrip().lower().startswith("<!doctype html>"): html = "<!DOCTYPE html>\n" + html
open(f"{OUT}/index.html", "w").write(html)
print("renders done")
