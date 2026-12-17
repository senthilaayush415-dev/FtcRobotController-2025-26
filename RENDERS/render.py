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
rot, stat = turret_parts("POLLEN", export=True)
belt = None
try: belt = make_belt()
except Exception: pass
if belt is not None: rot["belt_3412_0445"] = belt
base = scene(rot, stat)
for v in ("iso", "front", "rear", "top", "side"):
    render(base, f"{OUT}/assembly_{v}.png", v, title=f"Firefly v0.4 ({MODE}) - {v} - lift down, gate open, ramp at POLLEN")
render(scene(rot, stat, explode=45), f"{OUT}/assembly_exploded.png", "iso", zoom=1.1, title="exploded (z offsets) - CAD-derived")
render(base, f"{OUT}/section_y0.png", "front", clip=((0, 1, 0), (0, 0.01, 0)), title="section y = 0 (through the lift, tube, turret bore and barrel centre)")
render(base, f"{OUT}/section_x_lift.png", "side", clip=((1, 0, 0), (LIFT_XL + 10, 0, 0)), title="section x through the lift scissor and sync shaft")
render(base, f"{OUT}/section_wheel_axle.png", "side", clip=((1, 0, 0), (WC[0], 0, 0)), title="section through the wheel axle: bearings, hubs, wheels, pulley")
for bn in BALLS:
    rb, sb = turret_parts(bn, lift=TH_HI, export=True)
    if belt is not None: rb["belt_3412_0445"] = belt
    b = ball(BALLS[bn], ball_at_pinch(BALLS[bn]))
    render(scene(rb, sb, balls=[(bn, b)]), f"{OUT}/config_{bn}_lift_up.png", "front", zoom=1.3,
           title=f"{bn} {BALLS[bn]} mm at the pinch, ramp at its {bn} position, lift at the top")
# interface details
def subset(keys, items): return [(k, v) for k, v in items if any(t in k for t in keys)]
render(subset(("side_plate_motor", "shooter_motor", "pulley", "belt", "wheel_shaft", "shaft_bearings", "belt_cover", "compliant", "hubs"), base),
       f"{OUT}/detail_drive_and_bearing.png", "iso", zoom=1.6, title="drive: motor slot, belt, pulleys, flanged bearings")
gi = [(k, v) for k, v in base if k.startswith("gate") or "funnel" in k or "transfer_frame" in k]
render(gi, f"{OUT}/detail_gate_open.png", "front", zoom=1.4, title="gate linkage open: crank on 1908 hub, link, slab; servo bracket")
rg, sg = turret_parts(gate_closed=True)
render([(k, v) for k, v in scene(rg, sg) if k.startswith("gate") or "funnel" in k], f"{OUT}/detail_gate_closed.png", "front", zoom=1.4, title="gate closed")
li = [(k, v) for k, v in base if k.startswith("lift")]
render(li, f"{OUT}/detail_lift_down.png", "iso", zoom=1.4, title="lift down: scissor, stage-1 REX sync shaft, slider-slot hard stops")
rl, sl = turret_parts(lift=TH_HI)
render([(k, v) for k, v in scene(rl, sl) if k.startswith("lift")], f"{OUT}/detail_lift_up.png", "iso", zoom=1.2, title="lift at the top of its stroke")
# component sheet: every printed part laid out on a grid
pr = list(printed.items()); n = len(pr); cols = 6; rows_ = math.ceil(n/cols)
p = pv.Plotter(off_screen=True, shape=(rows_, cols), window_size=(1900, 330*rows_))
for i, (k, v) in enumerate(pr):
    p.subplot(i // cols, i % cols); p.set_background("white")
    m = poly(v)
    if m is not None: p.add_mesh(m, color=color(k)); p.view_isometric()
    p.add_text(k, font_size=8, color="black")
p.screenshot(f"{OUT}/components_printed.png"); p.close()
# interactive Plotly viewer (same tessellation, coarser)
import plotly.graph_objects as go
fig = go.Figure()
for k, s in base:
    m = poly(s, tol=0.6)
    if m is None: continue
    if m.n_cells > 12000: m = m.decimate(1 - 12000/m.n_cells)
    f = m.faces.reshape(-1, 4)[:, 1:]; V = m.points
    fig.add_trace(go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=color(k), name=k, flatshading=True,
                            hovertemplate=k + "<extra></extra>", showlegend=True, lighting=dict(ambient=0.5, diffuse=0.8)))
fig.update_layout(scene=dict(aspectmode="data", xaxis_title="x mm", yaxis_title="y mm", zaxis_title="z mm (turret frame)"),
                  title=f"Firefly v0.4 ({MODE}) - CAD-derived interactive view (click legend items to hide parts)", margin=dict(l=0, r=0, t=40, b=0))
fig.write_html(f"{OUT}/firefly_v04_interactive.html", include_plotlyjs="cdn")
print("renders done")
