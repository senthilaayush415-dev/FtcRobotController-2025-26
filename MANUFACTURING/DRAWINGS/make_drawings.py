"""Firefly v0.5 manufacturing drawings: one A3 sheet per printed part (front/top/right hidden-line views + iso),
overall dimensions from the STEP bounding box, hole table from cylindrical faces, title block. Combined PDF at the end.
Usage: python make_drawings.py <parts_step_dir> <print_profiles.csv> <out_dir>"""
import sys, os, csv, math, glob, datetime
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from build123d import import_step, Compound, GeomType
from OCP.BRepTools import BRepTools

src, prof_csv, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
PROF = {r["part"]: r for r in csv.DictReader(open(prof_csv))}
# hole classes by diameter (mm) as modelled in firefly5.py; anything else is listed as "other" only if full circle
CLASSES = [(3.4, 0.15, "M3 clearance"), (3.6, 0.1, "M3 clearance"), (2.5, 0.1, "M3 tap (printed)"), (4.4, 0.2, "M4 clearance"),
           (5.6, 0.25, "M4 heat-set insert"), (5.7, 0.1, "M4 heat-set insert"), (8.0, 0.1, "8 mm REX / recess"),
           (14.2, 0.35, "bearing seat (14 mm OD)"), (6.2, 0.1, "magnet pocket")]

def classify(d):
    for c, tol, name in CLASSES:
        if abs(d - c) <= tol: return name
    return None

def holes(shape):
    """group cylindrical faces by (axis, axis line, radius); returns rows (dia, class, axis, centre, depth, count)"""
    groups = {}
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER: continue
        try:
            cyl = f.geom_adaptor().Cylinder(); ax = cyl.Axis(); d = ax.Direction(); p = ax.Location(); r = cyl.Radius()
        except Exception:
            continue
        v = np.array([d.X(), d.Y(), d.Z()]); i = int(np.argmax(abs(v)))
        if abs(v[i]) < 0.999: continue                               # only axis-aligned holes are tabulated
        v = np.sign(v[i])*v; axis = "XYZ"[i]
        c = np.array([p.X(), p.Y(), p.Z()]); o = [k for k in range(3) if k != i]
        # inside face? (hole) -> normal points to the axis
        bb = f.bounding_box(); mid = f.center()
        n = f.normal_at(mid); radial = np.array([mid.X, mid.Y, mid.Z]) - c; radial[i] = 0
        if np.dot([n.X, n.Y, n.Z], radial) > 0: continue                 # boss (outside surface), not a hole
        key = (axis, round(c[o[0]], 1), round(c[o[1]], 1), round(2*r, 2))
        lo, hi = [bb.min.X, bb.min.Y, bb.min.Z][i], [bb.max.X, bb.max.Y, bb.max.Z][i]
        u0, u1, _, _ = BRepTools.UVBounds_s(f.wrapped)
        g = groups.setdefault(key, [lo, hi, 0.0]); g[0] = min(g[0], lo); g[1] = max(g[1], hi); g[2] += abs(u1 - u0)
    rows = {}
    for (axis, a, b, d), (lo, hi, sweep) in groups.items():
        if sweep < 1.8*math.pi: continue                              # fillets / partial arcs are not holes
        cl = classify(d)
        if cl is None: continue
        k = (round(d, 1), cl, axis, round(hi - lo, 1))
        rows.setdefault(k, []).append((a, b, round(lo, 1), round(hi, 1)))
    return rows

VIEWS = {"FRONT (looking +Y)": ((0, -1000, 0), (0, 0, 1)), "TOP (looking -Z)": ((0, 0, 1000), (0, 1, 0)),
         "RIGHT (looking -X)": ((1000, 0, 0), (0, 0, 1)), "ISO": ((1000, -1000, 800), (0, 0, 1))}

def edges_xy(es, n=24):
    out = []
    for e in es:
        try:
            pts = [e.position_at(t/n) for t in range(n+1)] if e.geom_type != GeomType.LINE else [e.position_at(0), e.position_at(1)]
            out.append(np.array([[q.X, q.Y] for q in pts]))
        except Exception:
            pass
    return out

def draw_view(ax, shape, origin, up, title, dims, span=None):
    c = shape.bounding_box().center()
    o = (c.X + origin[0], c.Y + origin[1], c.Z + origin[2])
    vis, hid = shape.project_to_viewport(o, up, (c.X, c.Y, c.Z))
    V, H = edges_xy(vis), edges_xy(hid)
    for p in H: ax.plot(p[:, 0], p[:, 1], color="0.6", lw=0.35, ls=(0, (3, 2)))
    for p in V: ax.plot(p[:, 0], p[:, 1], color="k", lw=0.6)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=8, loc="left")
    allp = np.vstack(V) if V else np.zeros((1, 2))
    x0, y0 = allp.min(0); x1, y1 = allp.max(0)
    if dims:                                                      # overall dims (projected extents, true lengths in ortho views)
        w, h = x1 - x0, y1 - y0; g = 0.08*max(w, h, 10)
        ax.annotate("", (x0, y0 - g), (x1, y0 - g), arrowprops=dict(arrowstyle="<->", lw=0.5))
        ax.text((x0+x1)/2, y0 - g*1.15, f"{w:.1f}", ha="center", va="top", fontsize=7)
        ax.annotate("", (x1 + g, y0), (x1 + g, y1), arrowprops=dict(arrowstyle="<->", lw=0.5))
        ax.text(x1 + g*1.2, (y0+y1)/2, f"{h:.1f}", ha="left", va="center", fontsize=7, rotation=90)
        if span:                                                  # common scale for the three orthographic views
            cx, cy = (x0+x1)/2, (y0+y1)/2; ax.set_xlim(cx - span/2, cx + span/2); ax.set_ylim(cy - span/2, cy + span/2)
        else: ax.set_xlim(x0 - 2.2*g, x1 + 3*g); ax.set_ylim(y0 - 2.5*g, y1 + g)

def sheet(pdf, name, path):
    s = import_step(path); bb = s.bounding_box()
    fig = plt.figure(figsize=(16.54, 11.69))                       # A3 landscape
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 0.55], width_ratios=[1, 1, 0.9], left=0.03, right=0.97, top=0.93, bottom=0.03, hspace=0.12, wspace=0.08)
    pos = {"FRONT (looking +Y)": gs[0, 0], "TOP (looking -Z)": gs[1, 0], "RIGHT (looking -X)": gs[0, 1], "ISO": gs[1, 1]}
    for t, (o, up) in VIEWS.items():
        draw_view(fig.add_subplot(pos[t]), s, o, up, t, dims=(t != "ISO"), span=1.3*max(bb.size.X, bb.size.Y, bb.size.Z) + 20)
    # hole table
    rows = holes(s)
    axh = fig.add_subplot(gs[0:2, 2]); axh.axis("off")
    lines = ["HOLE TABLE (from cylindrical faces, part frame = turret frame, mm)", ""]
    lines.append(f"{'dia':>5}  {'type':<22}{'ax':<3}{'len':>6} {'n':>3}  positions (other two axes)")
    for (d, cl, axis, L), locs in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        p = "; ".join(f"({a:g},{b:g})" for a, b, _, _ in sorted(locs)[:6]) + (" ..." if len(locs) > 6 else "")
        lines.append(f"{d:>5.1f}  {cl:<22}{axis:<3}{L:>6.1f} {len(locs):>3}  {p}")
    if not rows: lines.append("(no tabulated interface holes)")
    axh.text(0, 1, "\n".join(lines[:60]), family="monospace", fontsize=6.3, va="top")
    # title block + notes
    pr = PROF.get(name, {})
    axt = fig.add_subplot(gs[2, :]); axt.axis("off")
    axt.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1, transform=axt.transAxes))
    tb = [("PART", name), ("PROJECT", "FTC 25756 Nano Ninjas - Firefly turret"), ("VERSION", "v0.5 (goBILDA bearing mode)"),
          ("MATERIAL", pr.get("material", "see print profile")), ("PRINT", f"{pr.get('layer_mm','?')} mm layers, {pr.get('walls','?')} walls, {pr.get('infill_pct','?')} % {pr.get('infill','')}"),
          ("ENVELOPE", f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm (X x Y x Z)"), ("VOLUME", f"{s.volume/1000:.1f} cm3"),
          ("SOURCE", f"CAD/parts/{name}.step (build123d, firefly5.py)"), ("DATE", datetime.date.today().isoformat()),
          ("STATUS", "NOT physically verified - CAD-derived drawing")]
    for k, (a, b) in enumerate(tb):
        col, row = k // 5, k % 5
        axt.text(0.01 + 0.33*col, 0.88 - 0.18*row, f"{a}: ", fontsize=8, weight="bold", transform=axt.transAxes, va="top")
        axt.text(0.08 + 0.33*col, 0.88 - 0.18*row, b, fontsize=8, transform=axt.transAxes, va="top")
    notes = ["NOTES", "1. Dimensions in mm, from the CAD model; no tolerances are specified on this sheet.",
             "2. FDM part: size holes and bearing seats with the PRINT/coupons test pieces; ream 8 mm REX and bearing bores.",
             "3. Overall dimensions are projected extents; hole positions are in the turret frame (z=0 race underside).",
             f"4. Print notes: {pr.get('notes','-')}", "5. Front, top and right views share one scale; iso view not to scale. Do not scale from print. Hidden edges dashed grey."]
    axt.text(0.67, 0.92, "\n".join(notes), fontsize=7, transform=axt.transAxes, va="top")
    fig.suptitle(f"Firefly v0.5 - {name}", fontsize=13, x=0.03, y=0.985, ha="left")
    fig.savefig(f"{out}/{name}.pdf"); pdf.savefig(fig); plt.close(fig)
    return len(rows)

parts = sorted(glob.glob(f"{src}/*.step"))
with PdfPages(f"{out}/Firefly_v0.5_drawings.pdf") as pdf:
    for p in parts:
        n = os.path.basename(p)[:-5]
        try: k = sheet(pdf, n, p); print("ok", n, "hole groups", k, flush=True)
        except Exception as e: print("FAILED", n, type(e).__name__, e, flush=True)
