# %% CELL 1: environment check (reports incompatible packages instead of assuming)
import sys, subprocess, importlib, importlib.util, importlib.metadata as md, platform, tempfile, os
TESTED_BUILD123D = "0.14.0"
def _ver(*names):
    for n in names:
        try: return md.version(n)
        except md.PackageNotFoundError: pass
    return None
def _install(pkg):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], capture_output=True, text=True)
    return r.returncode == 0, r.stderr[-800:]
FIX = (f"Fix: add a new cell with\n    !pip install -q build123d=={TESTED_BUILD123D} trimesh\n"
       "then Runtime > Restart session, then Runtime > Run all.")
if sys.version_info < (3, 10):
    raise RuntimeError(f"Python {platform.python_version()} found; build123d needs 3.10 or newer. "
                       "In Colab: Runtime > Change runtime type > default Python 3 runtime.")
for mod, pkg in (("build123d", f"build123d=={TESTED_BUILD123D}"), ("trimesh", "trimesh")):
    if importlib.util.find_spec(mod) is None:
        print("Installing", pkg, "...")
        ok, err = _install(pkg)
        if not ok: raise RuntimeError(f"Could not install {pkg}. pip said:\n{err}\n{FIX}")
BD_VER = _ver("build123d")
ENV = {"python": platform.python_version(), "build123d": BD_VER, "OCP": _ver("cadquery-ocp", "cadquery-ocp-novtk", "cadquery_ocp", "ocp"),
       "trimesh": _ver("trimesh"), "numpy": _ver("numpy"), "colab": "google.colab" in sys.modules}
VERSION_MATCH = BD_VER is not None and BD_VER.split(".")[:2] == TESTED_BUILD123D.split(".")[:2]
try:                                                   # smoke test of every feature Firefly uses
    import build123d as bd, trimesh
    _t = bd.Box(10, 10, 10) - bd.Cylinder(3, 20)
    assert _t.is_valid and abs(_t.volume - (1000 - 3.14159265 * 9 * 10)) < 2, "boolean result wrong"
    _d = tempfile.mkdtemp()
    bd.export_step(_t, _d + "/t.step"); bd.export_stl(_t, _d + "/t.stl"); bd.import_step(_d + "/t.step")
    _x = bd.ExportDXF(unit=bd.Unit.MM); _x.add_layer("L"); _x.add_shape(bd.Rectangle(5, 5), layer="L"); _x.write(_d + "/t.dxf")
    assert trimesh.load(_d + "/t.stl").is_watertight, "STL export not watertight"
    for f in ("make_face", "Polyline", "extrude", "mirror", "Compound", "Location", "Sphere"): getattr(bd, f)
    SMOKE = "passed"
except Exception as e:
    raise RuntimeError(f"build123d {BD_VER} failed the Firefly smoke test ({type(e).__name__}: {e}).\n{FIX}") from e
for k, v in ENV.items(): print(f"{k:10s} {v}")
print("smoke test", SMOKE)
if not VERSION_MATCH:
    print(f"WARNING: build123d {BD_VER} differs from the tested {TESTED_BUILD123D}. The smoke test passed, "
          "so the notebook will continue; if a later cell fails, apply the fix below.\n" + FIX)

# %% CELL 2: imports, modes and parameters
import math, csv, json, shutil, itertools, glob, zipfile, urllib.request, io, time
from build123d import *
VERSION = "firefly-v0.5"
IN = 25.4
TAGS = {}
def p(name, value, tag, note=""):
    TAGS[name] = (value, tag, note); return value
VERIFIED, USER, MFR, PROV, MEASURE = "VERIFIED", "USER-SUPPLIED", "MANUFACTURER-SPECIFIED", "PROVISIONAL", "MEASUREMENT REQUIRED"

# ---- configuration switches
MOUNT_MODE   = "adapter"        # "adapter": printed plate replaces your platform plate (nothing cut); "cut_platform": v0.2
BEARING_MODE = "gobilda"        # "gobilda": 3208-0004-0001 turret; "printed_roller": printed ring on 12 small bearings
USE_VENDOR_CAD = True           # download goBILDA STEP for motors and wheels and use them in collision checks

# ---- robot (your figures, read as INCHES, estimates)
ROBOT_W = p("robot_w", 17.25*IN, USER); ROBOT_L = p("robot_l", 16.285*IN, USER); ROBOT_H = p("robot_h", 14*IN, USER)
MOUNT_W = p("mount_w", 7.28*IN, USER);  MOUNT_L = p("mount_l", 8*IN, USER)
PLATFORM_Z = p("platform_z", 13*IN, USER, "floor to top of mounting platform")
PLATFORM_T = p("platform_t_robot", 3.0, MEASURE, "your plate thickness")
XFER_Z = p("xfer_floor_z", 8*IN, USER, "ASSUMED = underside of ball at transfer exit")
XFER_W = p("xfer_opening_w", 8.5*IN, USER)
MOUNT_CX = p("mount_area_center_x", 27.0 if BEARING_MODE == "gobilda" else 4.5, PROV, "mount-area centre from turret axis toward +X; roller base is 25 mm longer at -X")
ROBOT_HOLES = p("adapter_robot_holes", [(MOUNT_CX + sx*(101.6 - 10), sy*(92.5 - 10)) for sx in (-1, 1) for sy in (-1, 1)], MEASURE,
                "where the adapter bolts to your robot; corners assumed")
# ---- game pieces, rules
BALLS = {"POLLEN": p("pollen_d", 71.1, VERIFIED, "manual 9.8 approx 2.8 in"), "NECTAR": p("nectar_d", 91.4, VERIFIED, "manual 9.8 approx 3.6 in")}
BALL_MASS = p("ball_mass_bound", 0.100, MEASURE, "kg, upper bound assumed; manual gives none")
START = p("start_cube", 18*IN, VERIFIED, "R102"); EXP_H = p("expanded_h", 29*IN, VERIFIED, "R105")
# ---- turret stack
BASE_T = p("base_t", 8.0, PROV)
if BEARING_MODE == "gobilda":
    RING_TOP, TURRET_BORE, PINION_X = 20.0, 105.0, 96.0         # read from goBILDA 3208-0004-0001 STEP
    SPACER_T, SPACER_OD = 10.0, 140.0
else:
    RING_TOP, TURRET_BORE, PINION_X = 56.0, 106.0, 84.0         # printed roller ring (cell 5)
    SPACER_T, SPACER_OD = 6.0, 134.0
p("ring_top", RING_TOP, MFR if BEARING_MODE == "gobilda" else PROV); p("turret_bore", TURRET_BORE, MFR if BEARING_MODE == "gobilda" else PROV)
ROT_T = p("rot_plate_t", 8.0, PROV); ROT_R = p("rot_plate_r", 84.0, PROV)
CLEAR_ABOVE_PLATFORM = p("rot_plate_clearance", 3.0, PROV, "rotating plate above platform top")
ZR0 = RING_TOP + SPACER_T; ZR1 = ZR0 + ROT_T
T0 = PLATFORM_Z + CLEAR_ABOVE_PLATFORM - ZR0                  # floor height of turret z = 0 (top of base plate)
BASE_BOTTOM = p("base_bottom_z", T0 - BASE_T, PROV, "derived: hangs below the platform")
BORE = 105.0
PINION_OD = 52.8
# ---- shooter (frontspin: driven wheel above, floating ramp below)
ANGLE = p("launch_angle_deg", 70.0, PROV, "from horizontal; tune by test")
WHEEL_D = p("wheel_d", 72.0, MFR, "goBILDA 3613-0014-0072 Gecko, STEP measured"); WHEEL_W = p("wheel_w_each", 24.0, MFR)
SQUEEZE = p("squeeze", 7.0, PROV, "total diametral squeeze on both pieces")
PINCH_H = p("pinch_height", 15.0, PROV, "v0.3: lowered 10 mm from v0.2 for start-height margin")
INNER_W = p("barrel_inner_w", 106.0, PROV); SIDE_T = p("side_plate_t", 8.0, PROV)
MOTOR_D = p("motor_d", 37.5, MFR, "Yellow Jacket STEP")
# 5 mm HTD: goBILDA 3417-4008-0016 on motor, 3417-4008-0024 on wheel shaft, 3412 belt 445 mm (89T)
PULLEY_T_M, PULLEY_T_W = 16, 24
PULLEY_PD_M, PULLEY_PD_W = PULLEY_T_M*5/math.pi, PULLEY_T_W*5/math.pi
PULLEY_OD_M, PULLEY_OD_W = 27.96, 38.86                       # STEP measured
BELT_L = p("belt_pitch_length", 445.0, MFR, "goBILDA 3412-0009-0445")
SHAFT_CUT = p("wheel_shaft_cut_len", 143.0, PROV, "cut a 2106-4008-1680 (168 mm) shaft; keep the E-clip end")
# ---- hardware
M4C = p("m4_clear", 4.5, PROV); INSERT = p("m4_insert_hole", 5.6, MFR, "ruthex M4x8.1 / McMaster 94459A170: 5.6 mm hole")
BRG_OD = p("shaft_bearing_od", 14.0, MFR, "1611-0514-4008: 14 OD, 15 flange, 5 wide"); BRG_CLR = p("bearing_clear", 0.10, PROV, "tune with coupon")
SOFT_MARGIN = 5.0
# servo: goBILDA 2000-0025-0002 measured from STEP (frame: spline axis +z, ears z 0..2.5)
SERVO = dict(body=(-20, 20, -10, 10, -27.2, 0), ears=(-27.15, 27.15, -10, 10, 0, 2.5), case=(-18.1, 18.1, -10, 10, 2.5, 12.8),
             spline=(-10.0, 0.0), spline_top=16.9, ear_holes=[(sx*21.75, sy*5.0) for sx in (-1, 1) for sy in (-1, 1)])
p("servo_geometry", "2000-0025-000x body 40x20x27.2, ears 54.3 wide, holes 43.5x10, spline offset 10", VERIFIED, "goBILDA STEP")
HUB_D, HUB_T = 32.0, p("hub_1908_t", 8.0, MFR, "v0.4: goBILDA STEP is 8.0 mm overall (v0.3 used 6.0)")
# ---- transfer (servo-driven scissor lift, no extra motor)
TUBE_ID = p("lift_tube_id", 97.0, PROV, "NECTAR 91.4 + 5.6"); TUBE_WALL = 3.0
LIFT_N = 3; LIFT_L = p("lift_link_pitch", 50.0, PROV, "scissor pin spacing"); LIFT_TH0 = 8.0
ENGAGE = p("wheel_engagement_for_handoff", 2.0, PROV, "mm of tyre compression before the lift may stop")
GATE_H = p("gate_height", 60.0, PROV, "reduced automatically when the space below the base is shorter (roller mode)")

# ---- derived geometry
th = math.radians(ANGLE)
D_ = (math.cos(th), math.sin(th)); N_ = (-math.sin(th), math.cos(th))
def add(a, b, k=1.0): return (a[0]+k*b[0], a[1]+k*b[1])
B_N = (0.0, ZR1 + PINCH_H)
WC = add(B_N, N_, WHEEL_D/2 + BALLS["NECTAR"]/2 - SQUEEZE/2)
def ball_at_pinch(d): return add(WC, N_, -(WHEEL_D/2 + d/2 - SQUEEZE/2))
TRAVEL = BALLS["NECTAR"] - BALLS["POLLEN"]
RAMP_FLOAT = p("ramp_float", TRAVEL + 22.0, PROV, "slot length: NECTAR must push the ramp past its squeeze position while rising (feed model)")
Y0 = INNER_W/2; Y1 = Y0 + SIDE_T
FLOOR = XFER_Z - T0
def belt_center(L, d1, d2):
    lo, hi = 50.0, 400.0
    for _ in range(60):
        C = (lo+hi)/2; Lc = 2*C + math.pi*(d1+d2)/2 + (d2-d1)**2/(4*C)
        lo, hi = (C, hi) if Lc < L else (lo, C)
    return C
BELT_C = belt_center(BELT_L, PULLEY_PD_M, PULLEY_PD_W)
_dir = (90.0 - WC[0], ZR1 + 19.0 - WC[1]); _n = math.hypot(*_dir)    # belt line direction, relative to the head
MOTOR_XZ = (WC[0] + _dir[0]/_n*BELT_C, WC[1] + _dir[1]/_n*BELT_C)

def cyl(x, y, d, z0, z1): return Pos(x, y, (z0+z1)/2)*Cylinder(d/2, z1-z0)
def box(x0, x1, y0, y1, z0, z1): return Pos((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)*Box(x1-x0, y1-y0, z1-z0)
def ycyl(x, z, d, y0, y1): return Pos(x, (y0+y1)/2, z)*Rot(90, 0, 0)*Cylinder(d/2, y1-y0)
def xcyl(y, z, d, x0, x1): return Pos((x0+x1)/2, y, z)*Rot(0, 90, 0)*Cylinder(d/2, x1-x0)
def prism_xz(pts, y0, y1):
    return extrude(make_face(Polyline(*[(x, y0, z) for x, z in pts], close=True)), amount=y1-y0, dir=(0, 1, 0))
def hull(circles):
    pts = sorted({(round(cx+r*math.cos(a*math.pi/18), 3), round(cz+r*math.sin(a*math.pi/18), 3)) for cx, cz, r in circles for a in range(36)})
    def half(seq):
        out = []
        for q in seq:
            while len(out) > 1 and (out[-1][0]-out[-2][0])*(q[1]-out[-2][1])-(out[-1][1]-out[-2][1])*(q[0]-out[-2][0]) <= 0: out.pop()
            out.append(q)
        return out[:-1]
    return half(pts)+half(pts[::-1])
def polar(r, a): return (r*math.cos(math.radians(a)), r*math.sin(math.radians(a)))
def single(s):
    return max(s.solids(), key=lambda q: q.volume) if len(s.solids()) > 1 else s

# ---- v0.5 design-language helpers: every printed part is built from rounded 2D profiles (consistent radii),
# tapered (chamfered) edges, revolved housings and lofted guides instead of raw boxes.
R_IN, R_OUT, CHAMF = 3.0, 4.0, 1.0          # standard concave fillet, convex corner radius, edge chamfer
def rnd(face, r_out=R_OUT, r_in=R_IN):
    """round convex corners by r_out and concave corners by r_in (2D offset pairs)"""
    f = face
    if r_out: f = offset(offset(f, -r_out, kind=Kind.ARC), r_out, kind=Kind.ARC)
    if r_in: f = offset(offset(f, r_in, kind=Kind.ARC), -r_in, kind=Kind.ARC)
    return f
def plate(face, z0, z1, ch_top=CHAMF, ch_bot=0.0):
    """extrude a 2D (XY) profile from z0 to z1 with 45-degree chamfered top (and optional bottom) edges"""
    h = z1 - z0; parts = []
    zb = z0
    if ch_bot:
        try: parts.append(Pos(0, 0, z0)*extrude(offset(face, -ch_bot, kind=Kind.INTERSECTION), amount=ch_bot, taper=-45)); zb = z0 + ch_bot
        except Exception: zb = z0                       # OCCT offset can fail on some outlines: square bottom edge instead
    parts.append(Pos(0, 0, zb)*extrude(face, amount=(z1 - ch_top) - zb))
    if ch_top:
        try: parts.append(Pos(0, 0, z1 - ch_top)*extrude(face, amount=ch_top, taper=45))
        except Exception: parts[-1] = Pos(0, 0, zb)*extrude(face, amount=z1 - zb)
    out = parts[0]
    for q in parts[1:]: out = out + q
    return out
def disc(x, y, r): return Pos(x, y)*Circle(r)
def slot2d(a, b, w):
    L = math.dist(a, b); ang = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
    return Pos((a[0]+b[0])/2, (a[1]+b[1])/2)*Rot(0, 0, ang)*SlotOverall(L + w, w)
def sector2d(r0, r1, a0, a1, n=24):
    pts = [(r1*math.cos(math.radians(a0+(a1-a0)*i/n)), r1*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
    pts += [(r0*math.cos(math.radians(a1-(a1-a0)*i/n)), r0*math.sin(math.radians(a1-(a1-a0)*i/n))) for i in range(n+1)]
    return make_face(Polyline(*pts, close=True))
def revolve_rz(pts):
    """revolve a closed (r, z) profile 360 deg about Z"""
    f = make_face(Polyline(*[(r, 0, z) for r, z in pts], close=True))
    return revolve(f, Axis.Z, 360)
def arc_pts(c, r, a0, a1, n=8):
    return [(c[0] + r*math.cos(math.radians(a0+(a1-a0)*i/n)), c[1] + r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def gusset_y(x0, y0, z0, dx, dz, t):
    """triangular gusset in the XZ plane (legs dx along x, dz along z) of thickness t centred on y0"""
    return Pos(0, y0 + t/2, 0)*Rot(90, 0, 0)*extrude(make_face(Polyline((x0, z0), (x0+dx, z0), (x0, z0+dz), close=True)), amount=t)
# ---- v0.4 structural-geometry helpers (deterministic; every pocket is derived from the load-path nodes)
from scipy.spatial import Delaunay
def rib2d(p, q, w):
    L = math.dist(p, q); a = math.degrees(math.atan2(q[1]-p[1], q[0]-p[0]))
    return Pos((p[0]+q[0])/2, (p[1]+q[1])/2)*Rot(0, 0, a)*Rectangle(L + 1e-3, w)
def truss_pockets(outline_pts, nodes, rib=6.0, rim=5.0, rf=3.0, min_area=70.0, extra_keep=None, max_edge=140.0):
    """Lightening pockets for a flat part. nodes = [(x, y, r)] load points (holes, bosses, pivots) that must stay solid.
    Ribs follow the Delaunay triangulation of the nodes, so every load point is tied to its neighbours by a straight
    rib (triangulated truss, as in the reference FTC plates). Returns planar faces (XY) to cut, each corner-rounded rf."""
    outline = make_face(Polyline(*outline_pts, close=True))
    keep = None
    for x, y, r in nodes:
        c = Pos(x, y)*Circle(r); keep = c if keep is None else keep + c
    pts = [(x, y) for x, y, r in nodes]
    edges = set()
    for t in Delaunay(pts).simplices:
        for i, j in ((0, 1), (1, 2), (0, 2)):
            a, b = sorted((int(t[i]), int(t[j])))
            if math.dist(pts[a], pts[b]) <= max_edge: edges.add((a, b))
    for a, b in edges: keep += rib2d(pts[a], pts[b], rib)
    if extra_keep is not None: keep += extra_keep
    pk = offset(outline, -rim, kind=Kind.INTERSECTION) - keep
    out = []
    for f in pk.faces():
        try: g = offset(offset(f, -rf, kind=Kind.ARC), rf, kind=Kind.ARC)
        except Exception: continue
        out += [h for h in g.faces() if h.area >= min_area]
    return out
def cut_xz(solid, faces, y0, y1):
    """cut XY-drawn faces (x, z) through a plate lying between y0 and y1"""
    for f in faces: solid = solid - Pos(0, y1 + 1, 0)*Rot(90, 0, 0)*extrude(f, amount=(y1 - y0) + 2)
    return solid
def cut_xy(solid, faces, z0, z1):
    for f in faces: solid = solid - Pos(0, 0, z0 - 1)*extrude(f, amount=(z1 - z0) + 2)
    return solid

# %% CELL 3: robot reference (estimates) and mounting adapter
ADAPTER_T = p("adapter_t", 6.0, PROV); ADAPTER_RIB = p("adapter_rib_depth", 12.0, PROV)
SLOT_HALF = 75.2                                                  # opening half-width (ring OD/2 + 4)
MOUNT_H = [(x, b*84.0) for x in (-62.0, 62.0) for b in (-1, 1)]   # turret hanger screws
def make_robot_reference():
    hw, hl = ROBOT_W/2, ROBOT_L/2
    parts = dict(robot_perimeter_ENVELOPE=box(-hl, hl, -hw, hw, 0, ROBOT_H) - box(-hl+3, hl-3, -hw+3, hw-3, -1, ROBOT_H+1),
                 transfer_exit_ESTIMATE=box(-hl, -202, -XFER_W/2, XFER_W/2, XFER_Z-6, XFER_Z))
    for k, v in parts.items(): v.label = k
    return parts
def make_adapter():
    """v0.5: two removable printed rails, each a CLOSED BOX section (4 mm top flange, 3 mm bottom flange, 3 mm webs) with
    internal bulkheads at every fastener, solid bosses, heat-set inserts for the turret hangers, round web lightening
    windows on a constant pitch, rounded ends and a gusseted rotation stop. Bolts into your existing platform holes
    (ROBOT_HOLES = MEASUREMENT REQUIRED); nothing on the robot is cut. Returns (rails, underside z)."""
    z1 = PLATFORM_Z - T0; z0 = z1 - ADAPTER_T; zb = z0 - ADAPTER_RIB
    x0, x1 = MOUNT_CX - MOUNT_L/2, MOUNT_CX + MOUNT_L/2
    rails = {}
    for s, nm in ((-1, "mount_rail_right"), (1, "mount_rail_left")):
        ya, yb = sorted((s*SLOT_HALF, s*MOUNT_W/2)); yc, w = (ya+yb)/2, yb-ya
        prof = rnd(Pos((x0+x1)/2, yc)*Rectangle(x1-x0, w), 6, 0)
        a = plate(prof, zb, z1, CHAMF, 0.6)
        core = rnd(Pos((x0+x1)/2, yc)*Rectangle(x1-x0-16, w-6), 2.5, 0)
        a -= Pos(0, 0, zb+3)*extrude(core, amount=(z1-4)-(zb+3))
        pts = [(x, y) for x, y in MOUNT_H + list(ROBOT_HOLES) if y*s > 0]
        for x, y in pts: a += cyl(x, y, 13, zb, z1)
        pod = (s < 0)                                                             # right rail carries the home switch
        for xq in sorted({round(x0 + (x1-x0)*k/6, 1) for k in (1, 2, 3, 4, 5)}):
            if not (pod and abs(xq) < HOME_SW["L"]/2 + 6): a += box(xq-1.5, xq+1.5, ya, yb, zb, z1)
        for i in range(int((x1-x0-24)//16) + 1):                                   # web windows, constant 8 mm / 16 mm pitch
            xw = x0 + 12 + 16*i
            if all(abs(xw - x) > 11 for x, _ in pts) and all(abs(xw - (x0 + (x1-x0)*k/6)) > 6 for k in (1, 2, 3, 4, 5)) \
               and not (s < 0 and abs(xw) < HOME_SW["L"]/2 + 8):
                a -= ycyl(xw, (zb+3+z1-4)/2, 8.0, ya-1, yb+1)
        if s > 0:                                                                 # rotation stop + two gussets
            a += box(-12, 12, 86, 92, z1-1, ZR0+6)
            for gx, dx in ((-12, -10), (12, 10)): a += gusset_y(gx, 89.0, z1, dx, ZR0+6-z1-0.5, 6.0)
        if s < 0:                                                                 # home switch pocket: ears against the outer wall
            L, H, T = HOME_SW["L"], HOME_SW["H"], HOME_SW["T"]; zs = z1 - 0.5 - H
            yo = -MOUNT_W/2 + HOME_WALL                                           # ear face (outer side of the body)
            a += box(-L/2 - 5, L/2 + 5, -MOUNT_W/2, -SLOT_HALF, min(zb, zs - 2.2), z1)
            a -= box(-L/2 - 0.3, L/2 + 0.3, yo, yo + T + 0.5, zs, z1 + 1)      # open on the inner side (body sticks out 2 mm)
            for dx in (-HOME_SW["hole"]/2, HOME_SW["hole"]/2):
                a -= ycyl(dx, zs + HOME_SW["hole_z"], 3.4, -MOUNT_W/2 - 1, yo + 1)
                a -= Pos(dx, -MOUNT_W/2, zs + HOME_SW["hole_z"])*Rot(-90, 0, 0)*Cone(3.2, 1.7, 1.6, align=(Align.CENTER, Align.CENTER, Align.MIN))  # M3 countersink, nut in the switch ear recess
        for x, y in pts: a -= cyl(x, y, M4C, zb-30, z1+30)
        for x, y in MOUNT_H:
            if y*s > 0: a -= cyl(x, y, INSERT, zb-1, zb+8.5)
        for x, y in ROBOT_HOLES:
            if y*s > 0: a -= cyl(x, y, 8.0, z1-4, z1+1)                             # screw head recess (top)
        rails[nm] = single(a)
    return rails, zb
# %% CELL 4: purchased hardware and game pieces (real goBILDA STEP where available)
def ball(d, xz, y=0.0): return Pos(xz[0], y, xz[1])*Sphere(d/2)
VENDOR = {}
def vendor(pn):
    """Download goBILDA STEP, cache it; returns a Compound or None (then envelopes are used)."""
    if not USE_VENDOR_CAD: return None
    if pn in VENDOR: return VENDOR[pn]
    os.makedirs("vendor_cad", exist_ok=True); path = f"vendor_cad/{pn}.step"
    try:
        if not os.path.exists(path) and pn.startswith("REV-"):          # REV: plain .STEP (uppercase extension only)
            open(path, "wb").write(urllib.request.urlopen(f"https://www.revrobotics.com/content/cad/{pn}.STEP", timeout=60).read())
        if not os.path.exists(path):
            data = urllib.request.urlopen(f"https://www.gobilda.com/content/step_files/{pn}.zip", timeout=60).read()
            z = zipfile.ZipFile(io.BytesIO(data))
            name = [n for n in z.namelist() if n.lower().endswith((".step", ".stp"))][0]
            open(path, "wb").write(z.read(name))
        VENDOR[pn] = import_step(path)
    except Exception as e:
        print(f"  vendor CAD {pn} not used ({type(e).__name__}); falling back to measured envelope")
        VENDOR[pn] = None
    return VENDOR[pn]
def turret_motor_shape():
    v = vendor("5203-2402-0019")          # file: shaft +Y, axis at x=-37.15 z=-11.05, mounting face y=101.7
    if v is not None:
        return Pos(PINION_X, 0, 2.5 if BEARING_MODE == "gobilda" else -BASE_T)*Rot(90, 0, 0)*v.moved(Location((37.15, -101.7, 11.05)))
    z0 = 2.5 if BEARING_MODE == "gobilda" else -BASE_T
    return cyl(PINION_X, 0, MOTOR_D, z0-116.5, z0) + cyl(PINION_X, 0, 9, z0, z0+24)
def shooter_motor_shape():
    mx, mz = MOTOR_XZ
    v = vendor("5203-2402-0001")          # face y=92.9
    if v is not None: return v.moved(Location((mx+37.15, Y0-92.9, mz+11.05)))
    return ycyl(mx, mz, MOTOR_D, Y0-89, Y0) + ycyl(mx, mz, 20, Y0-107, Y0-89) + ycyl(mx, mz, 8, Y0, Y0+24)
def wheels_shape():
    v = vendor("3613-0014-0072")          # centred, axis Y, 24 wide
    if v is not None: return Compound([v.moved(Location((WC[0], s*12, WC[1]))) for s in (-1, 1)])
    return ycyl(*WC, WHEEL_D, -WHEEL_W, WHEEL_W) - ycyl(*WC, 14, -30, 30)
def servo_shape(place):
    """Envelope from the measured 2000-0025-0002 STEP; place maps servo frame to world."""
    s = box(*SERVO["body"]) + box(*SERVO["ears"]) + box(*SERVO["case"]) + cyl(*SERVO["spline"], 6.1, 12.8, SERVO["spline_top"])
    for x, y in SERVO["ear_holes"]: s -= cyl(x, y, 4.5, -1, 3)
    return place*s
if BEARING_MODE == "gobilda":
    HW_STATIC = dict(gobilda_outer_race=box(-72, 72, -72, 72, 0, 10) - cyl(0, 0, 128, -1, 11),
                     turret_motor=turret_motor_shape(),
                     turret_pinion=cyl(PINION_X, 0, PINION_OD, 13, 19),
                     gobilda_motor_mount=box(72, 115, -28, 28, 2.5, 8) - cyl(96, 0, 38, 1, 9))
    HW_ROT = dict(gobilda_ring_and_inner_race=cyl(0, 0, 142.4, 13, 20) + cyl(0, 0, 124, 1, 13) - cyl(0, 0, BORE, 0, 21))
else:
    HW_STATIC = dict(turret_motor=turret_motor_shape())
    HW_ROT = {}
def make_shooter_hw():
    mx, mz = MOTOR_XZ
    return dict(compliant_wheels=wheels_shape(),
                wheel_hubs_1309=ycyl(*WC, 32, 16, 26) + ycyl(*WC, 32, -26, -16),
                wheel_shaft_2106=ycyl(*WC, 8, -Y1-4.3, -Y1-4.3+SHAFT_CUT),
                shooter_motor=shooter_motor_shape(),
                pulley_motor_3417_16T=ycyl(mx, mz, PULLEY_OD_M, Y1+1, Y1+13),
                pulley_wheel_3417_24T=ycyl(*WC, PULLEY_OD_W, Y1+1, Y1+13),
                shaft_bearings_1611=ycyl(*WC, 14, Y1-5, Y1) + ycyl(*WC, 15, Y1, Y1+1) + ycyl(*WC, 14, -Y1, -Y1+5) + ycyl(*WC, 15, -Y1-1, -Y1),
                shaft_eclip=ycyl(*WC, 12, -Y1-2.0, -Y1-1.0))
SHOOTER_HW = make_shooter_hw()
def proxy_of(d):
    """Same parts with vendor STEP replaced by measured envelopes (fast, used in sweeps)."""
    mx, mz = MOTOR_XZ; z0 = 2.5 if BEARING_MODE == "gobilda" else -BASE_T
    rep = dict(shooter_motor=ycyl(mx, mz, MOTOR_D, Y0-89, Y0) + ycyl(mx, mz, 20, Y0-107, Y0-89) + ycyl(mx, mz, 8, Y0, Y0+24),
               compliant_wheels=ycyl(*WC, WHEEL_D, -WHEEL_W, WHEEL_W) - ycyl(*WC, 14, -30, 30),
               turret_motor=cyl(PINION_X, 0, MOTOR_D, z0-116.5, z0) + cyl(PINION_X, 0, 9, z0, z0+24))
    return {k: rep.get(k, v) for k, v in d.items()}

# %% CELL 5: turret structural components
RACE_H = [h for a in (-1, 1) for b in (-1, 1) for h in ((a*68, b*24), (a*24, b*68))]
RING_H = [h for s in (-1, 1) for t in (-16, 16) for h in ((s*64, t), (t, s*64))]
FOOT_H = [(a*36.0, b*68.0) for a in (-1, 1) for b in (-1, 1)]
XFER_H = [(x, b*66.0) for x in (-24.0, 24.0) for b in (-1, 1)]
POST_H = [(-7.0, 79.0), (7.0, 79.0)]
GUARD_H = [(96.0, -34.0), (96.0, 34.0)]
BASE_X = (-72.0, 126.0) if BEARING_MODE == "gobilda" else (-97.0, 105.0)
MOTOR_FACE = [(PINION_X+sx*8, sy*8) for sx in (-1, 1) for sy in (-1, 1)]
# ---- printed roller ring (alternative when the goBILDA turret is unavailable)
RR = dict(gear_m=1.5, gear_z=88, pin_z=24, gear_z0=10.0, gear_z1=22.0, fl=(22.0, 34.0), fl_r=(74.0, 80.0),
          body_od=126.0, top_fl=(48.0, 56.0, 139.0), roller_od=22.0, roller_w=7.0, stations=(40, 140, 220, 320))
# X-contact stations: one roller on the upper 45 deg face of the flange edge, one on the lower face.
# Together the 4 stations locate the ring radially and axially and resist tilt (8 bearings).
def involute_gear(m, z, w, internal_bore=None):
    """Spur gear outline (20 deg) as a planar face, extruded w along +z."""
    pa = math.radians(20); rp = m*z/2; rb = rp*math.cos(pa); ra = rp + m; rf = rp - 1.25*m
    def inv(a): return math.tan(a) - a
    pts = []
    half = math.pi/(2*z) + inv(pa)
    g4 = (2*math.pi/z - 2*half)*0.25
    for k in range(z):
        c = 2*math.pi*k/z
        flank = []
        for i in range(8):
            r = max(rb, rf) + (ra - max(rb, rf))*i/7
            a = inv(math.acos(min(1.0, rb/r)))
            flank.append((r, half - a))
        pts += [(rf*math.cos(c-half-g4), rf*math.sin(c-half-g4))]
        pts += [(r*math.cos(c-t), r*math.sin(c-t)) for r, t in flank]
        pts += [(r*math.cos(c+t), r*math.sin(c+t)) for r, t in flank[::-1]]
        pts += [(rf*math.cos(c+half+g4), rf*math.sin(c+half+g4))]
    g = extrude(make_face(Polyline(*pts, close=True)), amount=w)
    return g
def make_roller_ring():
    z0, z1 = RR["fl"]; ri, ro = RR["fl_r"]; zm = (z0+z1)/2
    r = cyl(0, 0, RR["body_od"], 2, RR["top_fl"][0]) + cyl(0, 0, 2*ri, z0, z1)
    r += Pos(0, 0, z0)*Cone(ri, ro, zm-z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    r += Pos(0, 0, zm)*Cone(ro, ri, z1-zm, align=(Align.CENTER, Align.CENTER, Align.MIN))
    r += cyl(0, 0, RR["top_fl"][2], *RR["top_fl"][:2])
    r += Pos(0, 0, RR["gear_z0"])*involute_gear(RR["gear_m"], RR["gear_z"], RR["gear_z1"]-RR["gear_z0"])
    r -= cyl(0, 0, TURRET_BORE, -1, 99)
    for x, y in RING_H: r -= cyl(x, y, INSERT, RING_TOP-9, RING_TOP+1)
    return r
def make_pinion_printed():
    g = Pos(PINION_X, 0, RR["gear_z0"])*involute_gear(RR["gear_m"], RR["pin_z"], RR["gear_z1"]-RR["gear_z0"])
    g -= cyl(PINION_X, 0, 14.2, 0, 40)
    for dx, dy in ((8, 8), (8, -8), (-8, 8), (-8, -8)): g -= cyl(PINION_X+dx, dy, M4C, 0, 40)
    return g
def station_geometry():
    """In a station frame (radial = +x). Returns list of (centre, tilt beta) for the two rollers."""
    z0, z1 = RR["fl"]; ri, ro = RR["fl_r"]; zm = (z0+z1)/2; k = RR["roller_od"]/2 + 0.3
    top_mid, bot_mid = ((ri+ro)/2, (zm+z1)/2), ((ri+ro)/2, (z0+zm)/2)
    s2 = math.sqrt(0.5)
    return [((top_mid[0]+k*s2, top_mid[1]+k*s2), 135.0), ((bot_mid[0]+k*s2, bot_mid[1]-k*s2), 45.0)]
def station(ang):
    brg, axl = [], []
    post = box(93, 104, -10, 10, 0, 46)
    for (cx, cz), beta in station_geometry():
        place = Pos(cx, 0, cz)*Rot(0, beta, 0)
        brg.append(place*(Cylinder(RR["roller_od"]/2, RR["roller_w"]) - Cylinder(4, RR["roller_w"]+1)))
        axl.append(place*Pos(0, 0, 3)*Cylinder(4, 24))
        post -= place*Pos(0, 0, 3)*Cylinder(4.1, 40)
        post -= place*Cylinder(RR["roller_od"]/2 + 1.5, RR["roller_w"] + 2.5)
    post -= cyl(95.5, 0, M4C, -1, 46) + cyl(101.5, 0, M4C, -1, 46)   # v0.4: 6 mm apart (4.5 mm made tangent holes, non-manifold STL)
    R = Rot(0, 0, ang)
    return [R*q for q in brg], [R*q for q in axl], R*post
def roller_set():
    out = {"brg": [], "axle": [], "bracket": []}
    for a in RR["stations"]:
        b, x, k = station(a); out["brg"] += b; out["axle"] += x; out["bracket"].append(("station", a, k))
    return out
FUNNEL_H = [(-66.0, -62.0), (-66.0, 62.0)]
# v0.5 turret homing: REV-31-1462 magnetic limit switch in a pocket of the RIGHT rail, sensing face up, magnet in a pocket
# under the stop tab (tab points -Y at turret 0 deg, so home = 0 deg). Dimensions from the REV STEP + drawing (key_specs.md):
# body 41.5 x 15 x 17, 2 x M3 ears 32 mm apart on one 41.5 x 15 face, hole centre 7.5 mm above the body bottom; magnet 6 x 5.
# Trigger: 10 mm from the top face, 5 mm from the side (REV product page).
HOME_SW = dict(L=p("home_switch_len", 41.5, MFR, "REV-31-1462 STEP/drawing"), H=p("home_switch_h", 15.0, MFR, "REV STEP"),
               T=p("home_switch_depth", 17.0, MFR, "REV STEP; ear face at one 41.5 x 15 side"),
               hole=p("home_switch_hole_pitch", 32.0, MFR, "M3 clearance, along the length"), hole_z=7.5)
MAG_D, MAG_T = p("home_magnet_d", 6.0, MFR, "REV magnet from the STEP; pocket 6.2 + CA glue"), p("home_magnet_t", 5.0, MFR)
HOME_WALL = 2.25                                                   # outer rail wall left for the countersunk M3 screws
HOME_R = MOUNT_W/2 - HOME_WALL - HOME_SW["T"]/2                    # switch centre radius = magnet radius (81.7)
def ring_pockets(face, nodes, rib, rim, rf, keep=None, min_area=80.0):
    """lightening pockets for an arbitrary 2D face: (face inset by rim) - (node bosses + Delaunay ribs + keep)"""
    pts = [(x, y) for x, y, r in nodes]; k = None
    for x, y, r in nodes: k = disc(x, y, r) if k is None else k + disc(x, y, r)
    edges = set()
    for t in Delaunay(pts).simplices:
        for i, j in ((0, 1), (1, 2), (0, 2)): edges.add(tuple(sorted((int(t[i]), int(t[j])))))
    for a_, b_ in edges: k += rib2d(pts[a_], pts[b_], rib)
    if keep is not None: k += keep
    out = []
    try: inner = offset(face, -rim, kind=Kind.INTERSECTION)
    except Exception:                                   # OCCT offset fails on some arc-blended outlines: use a 1 mm-chord polygon copy
        w = face.faces()[0].outer_wire(); n = max(64, int(w.length/1.0))
        poly = Polygon(*[(q.X, q.Y) for q in (w.position_at(i/n) for i in range(n))], align=None)
        inner = offset(poly, -rim, kind=Kind.INTERSECTION)
    for f in (inner - k).faces():
        try: g = offset(offset(f, -rf, kind=Kind.ARC), rf, kind=Kind.ARC)
        except Exception: continue
        out += [h for h in g.faces() if h.area >= min_area]
    return out
def base_profile():
    sq = Rectangle(2*72, 2*72) if BEARING_MODE == "gobilda" else Circle(104)
    f = sq + Pos((72 + BASE_X[1])/2 - 2, 0)*Rectangle(BASE_X[1] - 72 + 4, 64) if BEARING_MODE == "gobilda" else sq
    for x, y in MOUNT_H: f += rib2d((x*0.75, y*0.72), (x, y), 18) + disc(x, y, 8.0)        # lobes stay inside the mount area (|y| <= 92)
    for x, y in FUNNEL_H: f += disc(x, y, 8) + rib2d((x+10, y*0.85), (x, y), 14)
    f = rnd(f, 6, 10)
    if BEARING_MODE != "gobilda":                       # roller disc (R104) is wider than the mount area: trim the sides flat (v0.4 base was +-90)
        f = f & Pos(MOUNT_CX, 0)*Rectangle(MOUNT_L - 2, MOUNT_W - 4)
    return f
def make_base():
    """v0.5: contoured base - race square (goBILDA) or roller disc, motor tongue, four hanger lobes blended in with
    R10 fillets, funnel post lobes; triangulated lightening between race bolts, hanger and transfer inserts; solid
    band around the bore and under the motor mount."""
    f = base_profile()
    b = plate(f, -BASE_T, 0, CHAMF, 0.6)
    nodes = [(x, y, 8.0) for x, y in (RACE_H + GUARD_H if BEARING_MODE == "gobilda" else
                                      [polar(rq, a) for a in RR["stations"] for rq in (95.5, 101.5)] + MOTOR_FACE)]
    nodes += [(x, y, 9.0) for x, y in MOUNT_H] + [(x, y, 7.5) for x, y in XFER_H + FUNNEL_H]
    keep = Circle(62.0) + (Pos(PINION_X + 4, 0)*Rectangle(70, 58) if BEARING_MODE == "gobilda" else Pos(PINION_X, 0)*Circle(26))
    for pk in ring_pockets(f, nodes, rib=7.0, rim=6.0, rf=4.0, keep=keep): b -= Pos(0, 0, -BASE_T-1)*extrude(pk, amount=BASE_T+2)
    b -= cyl(0, 0, max(BORE, TURRET_BORE)+1, -20, 1)
    if BEARING_MODE == "gobilda":
        b -= cyl(96, 0, 42, -20, 1) + box(96, 127, -21, 21, -20, 1)
        for x, y in RACE_H + GUARD_H: b -= cyl(x, y, M4C, -20, 1) + cyl(x, y, 7.8, -BASE_T-1, -BASE_T+4)
    else:
        b -= cyl(PINION_X, 0, 26, -20, 1)
        for x, y in MOTOR_FACE: b -= cyl(x, y, M4C, -20, 1) + cyl(x, y, 8, -1.5, 1)
        for a in RR["stations"]:
            for rq in (95.5, 101.5):
                x, y = polar(rq, a); b -= cyl(x, y, M4C, -20, 1) + cyl(x, y, 7.8, -BASE_T-1, -BASE_T+4)
    for x, y in MOUNT_H: b -= cyl(x, y, M4C, -20, 1)
    for x, y in XFER_H: b -= cyl(x, y, INSERT, -BASE_T-1, -BASE_T+6)
    for x, y in FUNNEL_H: b -= cyl(x, y, INSERT, -BASE_T-1, -BASE_T+6)
    return single(b)
SPACER_REG = 0.3                                                   # radial print clearance of the rotating-plate register lip
def make_spacer():
    """v0.5: clamping ring with four bolt-group pads and scalloped (unloaded) sectors between them; the OD arcs of the
    pads are the register for the rotating plate's locating lip."""
    f = Circle(SPACER_OD/2) - Circle((BORE+1)/2)
    for q in (45, 135, 225, 315): f -= sector2d(61.0, SPACER_OD/2 + 1, q-22, q+22)
    f = rnd(f, 2.0, 3.0)
    s = plate(f, RING_TOP, ZR0, 0.6, 0.6)
    for x, y in RING_H: s -= cyl(x, y, M4C, 0, 99)
    return single(s)
def rot_plate_profile():
    f = Circle(ROT_R) + Rot(0, 0, -90)*Pos((ROT_R - 8 + 92)/2, 0)*Rectangle(92 - (ROT_R - 8), 12) + disc(0, -HOME_R, MAG_D/2 + 2.5)
    return rnd(f, 3.0, 5.0)
CABLE_ANCHORS = [165.0, 195.0]
def make_rot_plate():
    """v0.5: rotating chassis - solid bolt-group sectors over the spacer pads, four kidney pockets between them,
    continuous outer rim, R5-filleted stop tab, register lip that locates on the spacer pads (concentricity),
    foot bosses for the side plates and two zip-tie cable anchors behind the barrel."""
    f = rot_plate_profile()
    s = plate(f, ZR0, ZR1, CHAMF, 0.6)
    for q in (45, 135, 225, 315):
        s -= Pos(0, 0, ZR0-1)*extrude(rnd(sector2d(58.0, 70.0, q-13, q+13), 3.0, 0), amount=ROT_T+2)
    lip = Circle(SPACER_OD/2 + SPACER_REG + 2.0) - Circle(SPACER_OD/2 + SPACER_REG)
    for q in (45, 135, 225, 315): lip -= sector2d(SPACER_OD/2 - 1, SPACER_OD/2 + 4, q-22, q+22)
    s += Pos(0, 0, ZR0-2)*extrude(lip, amount=2.0)
    s -= cyl(0, 0, BORE+1, 0, 99)
    for x, y in RING_H: s -= cyl(x, y, M4C, 0, 99) + cyl(x, y, 7.8, ZR1-4, ZR1+1)
    for x, y in FOOT_H: s -= cyl(x, y, M4C, 0, 99)
    s -= cyl(0, -HOME_R, MAG_D + 0.2, ZR0 - 1, ZR0 + MAG_T)                    # home magnet pocket (from below)
    for a in CABLE_ANCHORS:
        for dr in (-4.0, 4.0):
            x, y = polar(79.0, a + math.degrees(dr/79.0))
            s -= Pos(x, y, ZR0-1)*Rot(0, 0, a)*extrude(Rectangle(2.4, 4.5), amount=ROT_T+2)     # 4.5 mm zip-tie slots
    return single(s)
def make_post():
    s = box(-12, 12, 72.5 if BEARING_MODE == "gobilda" else 82.5, 92, 0, 8) + box(-12, 12, 86, 92, 0, ZR0+6)
    for hx, hy in POST_H: s -= cyl(hx, hy, INSERT, -1, 9)
    return s
def make_pinion_guard():
    zg = 22.0 if BEARING_MODE == "gobilda" else RR["gear_z1"] + 1.5   # v0.5: 1 mm lower, clears the home magnet
    g = cyl(PINION_X, 0, 62, zg, zg+2) & box(PINION_X-10, PINION_X+34, -32, 32, 0, 99)
    gh = GUARD_H if BEARING_MODE == "gobilda" else [(PINION_X+22, -28.0), (PINION_X+22, 28.0)]
    for x, y in gh:
        g += box(x-5, x+5, *sorted((y, y*0.82)), zg, zg+2) + cyl(x, y, 11, 0, zg+2)
        g -= cyl(x, y, INSERT, -1, 8)
    g -= cyl(PINION_X, 0, 11, 0, 40)
    return g
def make_cable_anchor_base():
    """v0.5: P-clip style anchor under the base: filleted foot with insert-free through bolt, two zip-tie slots"""
    f = rnd(Pos(-32, 85)*Rectangle(22, 12), 3.0, 0)
    a = Pos(0, 0, -BASE_T-10)*extrude(f, amount=10) + Pos(0, 0, -BASE_T-14)*extrude(rnd(Pos(-32, 85)*Rectangle(14, 12), 3.0, 0), amount=4)
    a -= cyl(-32, 85, M4C, -40, 0) + cyl(-32, 85, 8.0, -BASE_T-15, -BASE_T-11)
    for dx in (-8.5, 8.5): a -= box(-32+dx-1.2, -32+dx+1.2, 79, 91, -BASE_T-10, -BASE_T-6)
    return single(a)
def make_spacers_to_platform(top_z):
    h = top_z
    assert h > 0, "turret base above the mounting surface; mounting geometry impossible"
    return {f"mount_spacer_{i+1}": cyl(x, y, 12, 0, h) - cyl(x, y, M4C, -1, h+1) for i, (x, y) in enumerate(MOUNT_H)}
ADAPTER, ADAPTER_LOW = make_adapter()
SPACER_TOP = (ADAPTER_LOW if MOUNT_MODE == "adapter" else PLATFORM_Z - PLATFORM_T - T0)
STATIC = dict(base_plate=make_base(), **make_spacers_to_platform(SPACER_TOP))
if BEARING_MODE == "gobilda": STATIC["pinion_guard"] = make_pinion_guard()     # roller mode: the ring flange covers the pinion
if MOUNT_MODE != "adapter": STATIC["stop_post"] = make_post()
if MOUNT_MODE == "adapter": STATIC.update(ADAPTER)
STATIC["cable_anchor_base"] = make_cable_anchor_base()
ROT = dict(spacer_ring=make_spacer(), rotating_plate=make_rot_plate())
if BEARING_MODE == "printed_roller":
    RS = roller_set()
    ROT["roller_ring"] = make_roller_ring()
    STATIC["printed_pinion"] = make_pinion_printed()
    for i, (kind, a, k) in enumerate(RS["bracket"]): STATIC[f"roller_bracket_{kind}_{a}"] = k
    HW_STATIC["roller_bearings_22mm"] = Compound(RS["brg"])
    HW_STATIC["roller_axles_2106"] = Compound(RS["axle"])
    HW_STATIC["pinion_hub_1309"] = cyl(PINION_X, 0, 32, 0, RR["gear_z0"])

# %% CELL 6: single-motor frontspin shooter
BR = [add(WC, (-26.5, -37.7)), add(WC, (37.5, 38.3))]          # cross braces, placed relative to the wheel axle
PIN_A = (15.0, 55.0)
def ramp_contact(a, off=0.0):
    return add(add(WC, N_, -(WHEEL_D/2 + BALLS["POLLEN"] - SQUEEZE + off)), D_, a)
def pin_at(a, off=0.0): return add(ramp_contact(a, off), N_, -12)
def guard_arc(r0, r1, a0=15, a1=200):
    A = [a0+(a1-a0)*i/20 for i in range(21)]
    return [(WC[0]+r1*math.cos(math.radians(a)), WC[1]+r1*math.sin(math.radians(a))) for a in A] + \
           [(WC[0]+r0*math.cos(math.radians(a)), WC[1]+r0*math.sin(math.radians(a))) for a in A[::-1]]
GUARD_SCREWS = [(WC[0]+47*math.cos(math.radians(a)), WC[1]+47*math.sin(math.radians(a))) for a in (25, 170)]
SLOT_IN = p("motor_slot_in", 6.0, PROV, "v0.4: motor slides 6 mm toward the wheel to fit the belt over the pulley flanges")
SLOT_OUT = p("motor_slot_out", 3.0, PROV, "tension travel beyond nominal centre distance")
SLOT_MOTOR = SLOT_OUT
def belt_legs():
    mx, mz = MOTOR_XZ; out = []
    for t in (0.3, 0.7):
        q = (WC[0]+(mx-WC[0])*t, WC[1]+(mz-WC[1])*t)
        nx, nz = (WC[1]-mz), (mx-WC[0]); L = math.hypot(nx, nz)
        out.append((q[0]+nx/L*26, q[1]+nz/L*26))
    return out
LEGS = belt_legs()
def side_plate_outline(sign):
    mx, mz = MOTOR_XZ
    circles = [(-104, ZR1+6, 6), (56, ZR1+6, 6), (*WC, 14), (mx, mz, 19)] + [(*b, 8) for b in BR] + [(*g, 6) for g in GUARD_SCREWS]
    circles += [(*pin_at(a, o), 7) for a in PIN_A for o in (-1, RAMP_FLOAT+1)]
    return [(x, max(z, ZR1)) for x, z in hull(circles)]
def side_plate_nodes(sign):
    """load points of the side plate: bearing boss, motor face, braces, guard screws, ramp-pin slots, spring anchors, feet"""
    mx, mz = MOTOR_XZ; ux, uz = _dir[0]/_n, _dir[1]/_n
    n = [(*WC, 17.0), (-104+4, ZR1+5, 6.0), (54, ZR1+5, 6.0)]
    n += [(*b, 9.0) for b in BR] + [(*g, 7.5) for g in GUARD_SCREWS]
    for a in PIN_A:
        n += [(*pin_at(a, 0), 8.0), (*pin_at(a, RAMP_FLOAT), 8.0), (*add(pin_at(a, 0), N_, 32), 6.5)]
    if sign > 0:
        n += [(mx-ux*SLOT_IN, mz-uz*SLOT_IN, 20.0), (mx+ux*SLOT_OUT, mz+uz*SLOT_OUT, 20.0)] + [(*q, 8.0) for q in LEGS]
    else:
        n += [(mx, mz, 26.0)]
    for x, y in FOOT_H:
        if y*sign > 0: n.append((x, ZR1+6, 8.0))
    return n
GUSSETS = p("side_plate_gussets", [(-86.0, 13.0), (-60.0, 13.0), (-30.0, 6.0), (0.0, 6.0)], PROV, "(x, height); v0.4 run 1 showed taller gussets at x 0/16 cut into the belt path")
PLATE_RIB, PLATE_RIM, PLATE_ROOT_BAND = p("side_plate_rib", 9.0, PROV, "FEA trade study fea/results/iter_*.json"), p("side_plate_rim", 8.0, PROV), p("side_plate_root_band", 34.0, PROV, "solid band above the foot flange")
def make_side_plate(sign, lighten=True):
    mx, mz = MOTOR_XZ
    ys = sorted((sign*Y0, sign*Y1))
    s = prism_xz(side_plate_outline(sign), *ys) & box(-200, 200, -200, 200, ZR1, 400)
    s += box(-104, 52, *sorted((sign*Y0, sign*(Y1+15))), ZR1, ZR1+6)
    # v0.4: triangular gussets tie the foot flange to the plate (flange was a bare cantilever in v0.3)
    for gx, gh in GUSSETS:                                       # kept clear of the foot screws and below the belt path
        tri = make_face(Polyline((0, sign*Y1, ZR1+6), (0, sign*(Y1+13), ZR1+6), (0, sign*Y1, ZR1+6+gh), close=True))
        s += Pos(gx-2, 0, 0)*extrude(tri, amount=4, dir=(1, 0, 0))
    for x, y in FOOT_H:
        if y*sign > 0: s -= cyl(x, y, M4C, 0, 99) + cyl(x, y, 9, ZR1+6, ZR1+20)
    out, inner = sign*Y1, sign*Y0
    s -= ycyl(*WC, 10, *ys)
    s -= ycyl(*WC, BRG_OD+BRG_CLR, *sorted((out, out-sign*(SIDE_T-1.5))))   # bearing pocket from outside, 1.5 mm lip
    s -= ycyl(*WC, 15.4, *sorted((out, out-sign*1.1)))                       # flange seat
    for b in BR + GUARD_SCREWS: s -= ycyl(*b, M4C, *ys)
    if lighten:                                                               # v0.4 triangulated lightening, before the slots
        keep = Pos(-24, ZR1 + PLATE_ROOT_BAND/2)*Rectangle(160, PLATE_ROOT_BAND)    # solid root band: highest bending moment
        s = cut_xz(s, truss_pockets(side_plate_outline(sign), side_plate_nodes(sign), rib=PLATE_RIB, rim=PLATE_RIM, rf=3.0, extra_keep=keep), *ys)
    if sign > 0:
        ux, uz = _dir[0]/_n, _dir[1]/_n
        n = 13
        for i in range(n):                                    # motor: slotted along the belt line (-SLOT_IN .. +SLOT_OUT)
            t = -SLOT_IN + (SLOT_IN+SLOT_OUT)*i/(n-1)
            cx, cz = mx+ux*t, mz+uz*t
            s -= ycyl(cx, cz, 14.5, *ys)
            for hx in (-8, 8):
                for hz in (-8, 8):
                    s -= ycyl(cx+hx, cz+hz, M4C, *ys) + ycyl(cx+hx, cz+hz, 8, out-4, out+1)
        for q in LEGS: s -= ycyl(*q, INSERT, Y1-7, Y1+1)
    else:
        s -= ycyl(mx, mz, 40, *ys)
    for a in PIN_A:
        e0, e1 = pin_at(a, 0), pin_at(a, RAMP_FLOAT)
        for i in range(25): s -= ycyl(*add(e0, (e1[0]-e0[0], e1[1]-e0[1]), i/24), 6.3, *ys)
        s -= ycyl(*add(pin_at(a, 0), N_, 32), M4C, *ys)       # spring anchor
    return single(s)
LEAD_RUN = p("ramp_lead_run", 0.0, PROV, "v0.5: 0 = v0.4 shape; the lead lies below the plate-top clip, so this value does not change the part")
def make_ramp(off=0.0):
    face = [ramp_contact(-6, off), ramp_contact(70, off)]
    r = prism_xz([face[0], face[1], add(face[1], N_, -6), add(face[0], N_, -6)], -Y0+3, Y0-3)
    lead = [ramp_contact(-6, off), ramp_contact(-22, off), add(ramp_contact(-22 - LEAD_RUN, off), N_, -14), add(ramp_contact(-6, off), N_, -6)]
    r += prism_xz(lead, -Y0+3, Y0-3)                          # v0.3: lead-in that turns away from the wheel
    # v0.5 audit: everything of this lead below ZR1+1.5 is clipped off, so the printed ramp has no lead lip (v0.3/v0.4 too).
    for s in (-1, 1):
        r += prism_xz([add(ramp_contact(8, off), N_, -3), add(ramp_contact(62, off), N_, -3),
                       add(ramp_contact(62, off), N_, -17), add(ramp_contact(8, off), N_, -17)], *sorted((s*(Y0-13), s*(Y0-1))))
        for a in PIN_A: r -= ycyl(*pin_at(a, off), INSERT, *sorted((s*(Y0-9), s*Y0)))
    return r & box(-300, 300, -300, 300, ZR1 + 1.5, 500)       # lip into the bore tried in v0.5 and rejected (collides with the lift, worse cam)
def make_guard():
    """v0.5: containment channel that follows the wheel at constant clearance (R42-44.4 arc, 15-200 deg) with two
    stiffening lips at the plate faces (kept 0.6 mm inside the brace) and gusseted insert bosses."""
    g = prism_xz(guard_arc(42, 44.4), -Y0, Y0)
    for s in (-1, 1): g += prism_xz(guard_arc(42, 47.0), *sorted((s*(Y0-3), s*Y0)))
    for x, z in GUARD_SCREWS:
        for s in (-1, 1):
            ang = math.atan2(z-WC[1], x-WC[0])
            g += prism_xz([(WC[0]+r*math.cos(ang+da), WC[1]+r*math.sin(ang+da)) for r, da in ((43, -.16), (52, -.1), (52, .1), (43, .16))], *sorted((s*(Y0-9), s*Y0)))
            g += ycyl(x, z, 10, *sorted((s*(Y0-9), s*Y0)))
            g -= ycyl(x, z, INSERT, *sorted((s*(Y0-8), s*(Y0+1))))
    return g
def make_brace(i):   # v0.4: heat-set insert at each end (v0.3 had a bare clearance hole with nothing to thread into)
    return ycyl(*BR[i], 12, -Y0, Y0) - ycyl(*BR[i], M4C, -99, 99) - ycyl(*BR[i], INSERT, Y0-8.5, Y0+1) - ycyl(*BR[i], INSERT, -Y0-1, -Y0+8.5)
def make_belt_cover():
    """v0.5: belt enclosure that follows the real belt path: 2.4 mm cover on the outside, 2 mm perimeter wall offset
    3-5 mm outside the belt and pulley flanges (stops short of the plate by 5 mm so the ramp-pin heads can slide
    under it), the two screw legs merged into the wall. Remove 2 screws to inspect or replace the belt."""
    mx, mz = MOTOR_XZ
    r24, r16 = 38.86/2 + 2.0, 27.96/2 + 2.0                                # pulley flange radii + clearance
    inner = prism_xz(hull([(*WC, r24 + 1.5), (mx, mz, r16 + 1.5)]), Y1+5, Y1+17)
    outer = prism_xz(hull([(*WC, r24 + 3.5), (mx, mz, r16 + 3.5)]), Y1+5, Y1+19.4)
    c = outer - inner
    for q in LEGS: c += ycyl(*q, 10, Y1, Y1+18) + prism_xz(hull([(*q, 5), (*closest_on_hull(q, r24 + 2.5, r16 + 2.5), 3)]), Y1+5, Y1+17)
    for q in LEGS: c -= ycyl(*q, M4C, 0, 200) + ycyl(*q, 8, Y1+17.6, Y1+20)
    c -= box(-106, 54, Y1-1, Y1+16.0, ZR1-1, ZR1+7)                          # clear the foot flange (+1 mm)
    for gx, gh in GUSSETS: c -= box(gx-3, gx+3, Y1-1, Y1+14, ZR1+5, ZR1+7+gh)  # and its gussets
    return single(c)
def closest_on_hull(q, r_w, r_m):
    mx, mz = MOTOR_XZ; t = max(0.0, min(1.0, ((q[0]-WC[0])*(mx-WC[0]) + (q[1]-WC[1])*(mz-WC[1]))/((mx-WC[0])**2 + (mz-WC[1])**2)))
    cx, cz = WC[0] + t*(mx-WC[0]), WC[1] + t*(mz-WC[1]); r = r_w + t*(r_m - r_w)
    d = math.dist(q, (cx, cz)); return (cx + (q[0]-cx)/d*r, cz + (q[1]-cz)/d*r)
SHOOT = dict(side_plate_motor=make_side_plate(1), side_plate_plain=make_side_plate(-1), shooter_guard=make_guard(),
             brace_rear=make_brace(0), brace_top=make_brace(1), belt_cover=make_belt_cover())
RAMPS = {"POLLEN": make_ramp(0.0), "NECTAR": make_ramp(TRAVEL)}

# %% CELL 7: transfer: lift tube, servo scissor lift (vertical), slab gate
# v0.3 replaced the v0.2 servo arm: the improved check showed a rotating arm long enough for the ~150 mm
# rise sweeps through the turret race, pinion and head (see ENGINEERING/servo_arm_kicker_validation_REJECTED.log).
# Sequence: lift down (platform flush with the seat), gate open -> one piece rolls in and stops at the +X tube wall
# -> gate closes -> lift rises straight up; in the head the spring-loaded ramp lead-in pushes the piece onto the
# wheel, which takes it. Lift returns, gate opens.
GATE_X = (-TUBE_ID/2 - 4.0, -TUBE_ID/2)
GATE_H = min(GATE_H, (-BASE_T - 4.0) - FLOOR - 3.0)              # v0.4: closed slab must stay 2 mm under the tube flange
BAR_W, BAR_T = 10.0, 3.5
PLANE_A, PLANE_B = (26.5, 30.0), (22.0, 25.5)          # |y| of the two bar planes (A driven)
LIFT_XL = -25.0                                           # left pins (all stages share this x)
PLAT_X, PLAT_Y, PLAT_T, PLAT_OFF = (-30.0, 34.0), 24.0, 4.0, 9.0
LIFT_ZB = FLOOR - PLAT_OFF - LIFT_N*LIFT_L*math.sin(math.radians(LIFT_TH0))
def plat_top(th): return LIFT_ZB + LIFT_N*LIFT_L*math.sin(math.radians(th)) + PLAT_OFF
def th_for_top(z):
    v = (z - PLAT_OFF - LIFT_ZB)/(LIFT_N*LIFT_L)
    return math.degrees(math.asin(max(-1, min(1, v))))
def lift_pins(th):
    t = math.radians(th); dx, dz = LIFT_L*math.cos(t), LIFT_L*math.sin(t)
    out = []; z = LIFT_ZB
    for i in range(LIFT_N):
        out.append(((LIFT_XL, z), (LIFT_XL+dx, z), (LIFT_XL, z+dz), (LIFT_XL+dx, z+dz))); z += dz
    return out
SYNC_STAGE = 1          # v0.4: an 8 mm REX shaft through the stage-1 crossing keys both A1 bars together (left/right sync)
SYNC_SHAFT = p("lift_sync_shaft", "goBILDA 2106-4008-0640 (8 mm REX, 64 mm)", MFR, "A1 bars hex-bored on it; B1 bars turn on it in 8.4 mm round bores")
def bar(p0, p1, y0, y1, hub=False, sync=None):
    """sync: None, "hex" (keyed to the sync shaft at mid-span) or "round" (turns on it)"""
    L = math.dist(p0, p1); a = math.degrees(math.atan2(p1[1]-p0[1], p1[0]-p0[0]))
    b = box(0, L, y0, y1, -BAR_W/2, BAR_W/2) + ycyl(0, 0, BAR_W, y0, y1) + ycyl(L, 0, BAR_W, y0, y1)
    if hub: b += ycyl(0, 0, 30.0, y0, y1)                                    # boss for the 1908 hub (16 mm pattern)
    if sync: b += ycyl(L/2, 0, 17.0, y0, y1)
    mid = 4.2 if not sync else (8.4 if sync == "round" else 0)
    b -= ycyl(0, 0, 4.2 if not hub else 8.6, y0-1, y1+1) + ycyl(L, 0, 4.2, y0-1, y1+1)
    if mid: b -= ycyl(L/2, 0, mid, y0-1, y1+1)
    if sync == "hex":                                                          # 8 mm REX hex, 0.15 mm print allowance
        b -= Pos(L/2, (y0+y1)/2, 0)*Rot(90, 0, 0)*extrude(RegularPolygon(8.15/math.sqrt(3), 6, major_radius=True), amount=(y1-y0)+2, both=True)
    if hub:
        for dx, dz in ((8, 8), (8, -8), (-8, 8), (-8, -8)):
            q = (dx*math.cos(math.radians(45)) - dz*math.sin(math.radians(45)), dx*math.sin(math.radians(45)) + dz*math.cos(math.radians(45)))
            b -= ycyl(*q, M4C, y0-1, y1+1)
    return Pos(p0[0], 0, p0[1])*Rot(0, -a, 0)*b
def make_lift_bars(th):
    bars = []
    for i, (bl, br, tl, tr) in enumerate(lift_pins(th)):
        for sg in (-1, 1):
            bars.append(bar(bl, tr, *sorted((sg*PLANE_A[0], sg*PLANE_A[1])), hub=(i == 0 and sg < 0), sync="hex" if i == SYNC_STAGE else None))
            bars.append(bar(br, tl, *sorted((sg*PLANE_B[0], sg*PLANE_B[1])), sync="round" if i == SYNC_STAGE else None))
    return Compound(bars)
def sync_point(th):
    bl, br, tl, tr = lift_pins(th)[SYNC_STAGE]; return ((bl[0]+tr[0])/2, (bl[1]+tr[1])/2)
TH_LO = LIFT_TH0
PLAT_V = p("platform_cradle_depth", 2.0, PROV, "v0.5: shallow V across y centres both pieces; edges R4 + 1 mm chamfer")
def make_platform(th, th_hi):
    """v0.5: cradle - rounded 64 x 48 deck with a shallow V that centres POLLEN and NECTAR across the lift, chamfered
    edges, filleted pivot and slot lugs."""
    top = plat_top(th); tl, tr = lift_pins(th)[-1][2], lift_pins(th)[-1][3]
    deck = rnd(Pos((PLAT_X[0]+PLAT_X[1])/2, 0)*Rectangle(PLAT_X[1]-PLAT_X[0], 2*PLAT_Y), 4.0, 0)
    p = plate(deck, top-PLAT_T, top, CHAMF, 0.6)
    vee = make_face(Polyline((-PLAT_Y+4, top+0.01), (PLAT_Y-4, top+0.01), (0, top-PLAT_V), close=True))
    p -= extrude(Plane.YZ.offset(PLAT_X[0]-1).location*make_face(Polyline((-PLAT_Y+4, top+0.01), (PLAT_Y-4, top+0.01), (0, top-PLAT_V), close=True)), amount=PLAT_X[1]-PLAT_X[0]+2)
    for sg in (-1, 1):
        p += box(tl[0]-7, tl[0]+7, *sorted((sg*18.0, sg*21.6)), tl[1]-7, top-PLAT_T) + ycyl(tl[0], tl[1], 14, *sorted((sg*18.0, sg*21.6)))
        p -= ycyl(tl[0], tl[1], 4.2, *sorted((sg*17.0, sg*22.6)))
        x_lo, x_hi = slider_x(th_hi + LIFT_STOP_MARGIN[1] + 1.5), slider_x(TH_LO - LIFT_STOP_MARGIN[0] - 1.0)
        p += box(x_lo-8, x_hi+8, *sorted((sg*30.5, sg*34.0)), tl[1]-8, top-PLAT_T)
        for i in range(17):
            xx = x_lo + (x_hi-x_lo)*i/16
            p -= ycyl(xx, tr[1], 4.4, *sorted((sg*29.5, sg*35.0)))
    return single(p)
LIFT_SERVO_YH = -(PLANE_A[1] + 0.5)                      # hub pattern face just outside the driven bar
def lift_servo_place():
    return Pos(LIFT_XL + 10, LIFT_SERVO_YH - HUB_T - 12.8, LIFT_ZB)*Rot(-90, 0, 0)
LIFT_STOP_MARGIN = p("lift_stop_margin_deg", (1.0, 1.5), PROV, "hard stops sit this far beyond the commanded bottom/top angles")
def slider_x(th): return LIFT_XL + LIFT_L*math.cos(math.radians(th))
def lift_hw(th):
    x, z = sync_point(th)
    return dict(lift_servo_2000_0025_0002=servo_shape(lift_servo_place()),
                lift_hub_1908=ycyl(LIFT_XL, LIFT_ZB, HUB_D, LIFT_SERVO_YH-HUB_T, LIFT_SERVO_YH),
                lift_far_pivot_screw_M4=ycyl(LIFT_XL, LIFT_ZB, 4.0, PLANE_A[0], 40.0) + ycyl(LIFT_XL, LIFT_ZB, 7.0, 40.0, 44.0),
                lift_sync_shaft_2106=ycyl(x, z, 8.0, -32.0, 32.0),
                lift_sync_collars=ycyl(x, z, 14.0, -33.0, -PLANE_A[1]-0.2) + ycyl(x, z, 14.0, PLANE_A[1]+0.2, 33.0))
def make_lift_frame(th_hi):
    """v0.5: compact lift frame - rounded, lightened base plate; slider rails as filleted ribs whose slot ends are the
    hard stops; far pivot tower with gusset; servo cradle plate with rounded window; three round posts with flared
    feet up to the tube floor."""
    zb = LIFT_ZB
    deck = rnd(Pos(-2, 0)*Rectangle(92, 92), 8.0, 0)
    f = plate(deck, zb-24, zb-18, CHAMF, 0.6)
    for q in ((-30, 0), (14, 0)):                                               # lightening between the rails
        f -= Pos(0, 0, zb-25)*extrude(rnd(Pos(*q)*Rectangle(16 if q[0] < 0 else 20, 24), 4.0, 0), amount=8)
    f += box(LIFT_XL-9, LIFT_XL+9, PLANE_A[1]+0.4, 42, zb-24, zb+8) + ycyl(LIFT_XL, zb, 18, PLANE_A[1]+0.4, 42)
    f += gusset_y(LIFT_XL+9, (PLANE_A[1]+0.4+42)/2, zb-18, 10, 18, 42-PLANE_A[1]-0.4)
    f -= ycyl(LIFT_XL, zb, INSERT, 34, 43) + ycyl(LIFT_XL, zb, M4C, 29, 35)
    x_lo, x_hi = slider_x(th_hi + LIFT_STOP_MARGIN[1]), slider_x(TH_LO - LIFT_STOP_MARGIN[0])
    for sg in (-1, 1):
        rail = rnd(Pos((x_lo+x_hi)/2, (zb-18+zb+5.5)/2)*Rectangle(x_hi-x_lo+18, 23.5), 5.0, 0)
        f += extrude(Plane.XZ.offset(-sg*17.5 if sg > 0 else 21.5).location*rail, amount=4.0) if False else \
             Pos(0, (sg*17.5 + sg*21.5)/2 + 2.0, 0)*Rot(90, 0, 0)*extrude(rail, amount=4.0)
        for i in range(17): f -= ycyl(x_lo + (x_hi-x_lo)*i/16, zb, 4.4, *sorted((sg*16.5, sg*22.5)))
    pl = LIFT_SERVO_YH - HUB_T - 12.8
    cradle = rnd(Pos(LIFT_XL+10, zb-5)*Rectangle(54, 38), 5.0, 0) - rnd(Pos(LIFT_XL+10, zb)*Rectangle(38, 21), 2.0, 0)
    f += Pos(0, pl+6.5, 0)*Rot(90, 0, 0)*extrude(cradle, amount=3.9)
    f += box(LIFT_XL-17, LIFT_XL+37, pl+2.6, -42.5, zb-24, zb-18)
    for x, y in SERVO["ear_holes"]: f -= ycyl(LIFT_XL + 10 + x, zb + y, 4.5, pl-1, pl+10)
    for px, py in LIFT_POSTS:
        f += cyl(px, py, 12, zb-24, FLOOR-4) + Pos(px, py, zb-18)*extrude(Circle(10), amount=6, taper=30)
        f -= cyl(px, py, M4C, zb-40, FLOOR)
    return single(f)
LIFT_POSTS = [(30.0, -40.0), (30.0, 40.0), (-38.0, 30.0)]
FLOOR_OPEN = (-31.0, 35.0, 35.5)                         # x0, x1, |y| of the seat-floor opening for the lift
def lift_sweep(th_hi, step=6.0, grow=1.0):
    sw = None; t = TH_LO
    while True:
        k = Compound([make_lift_bars(t), make_platform(t, th_hi)])
        k = k + k.moved(Location((grow, 0, 0))) + k.moved(Location((-grow, 0, 0))) + k.moved(Location((0, 0, grow)))
        sw = k if sw is None else sw + k
        if t >= th_hi: break
        t = min(th_hi, t + step)
    return sw
GATE_BRK_H = [(-10.0, -58.0), (14.0, -58.0)]
# colour sensor envelope (REV-31-1557 Color Sensor V3): MEASURE/verify against the REV STEP in MANUFACTURERS/key_specs.md
SENS_W, SENS_H, SENS_D = p("color_sensor_len", 41.5, MFR, "REV-31-1557 STEP"), p("color_sensor_h", 15.0, MFR), p("color_sensor_depth", 16.8, MFR)
SENS_HOLE_DY, SENS_WIN_Y, SENS_WIN_Z, M3TAP = p("color_sensor_hole_pitch", 32.0, MFR, "2 x M3 along the length"), 18.0, 10.0, 2.5   # lens 15.9 x 7.9
SENS_ANG = 0.0 if BEARING_MODE == "gobilda" else 90.0   # roller mode: +X is taken by the turret motor under the base
SENS_PAD_X = 44.0                                                # pad starts inside the tube wall so it is fused over its full width
SENS_Z = FLOOR + 22.0                                            # looks at the lower half of a seated POLLEN and NECTAR                   # v0.4: gate servo bracket screws (under the flange)
def make_transfer_frame(th_hi):
    """v0.5: central transfer housing, REVOLVED: 3 mm tube blended into the base flange (R8) and the floor flange (R6),
    four radial gussets under the base flange, rounded gate window, rounded motor/pinion relief, insert bosses for the
    lift posts, gate bracket and colour-sensor mount, and a sensor window on the +X wall at the seat."""
    zt = -BASE_T - 4; ri, ro = TUBE_ID/2, TUBE_ID/2 + TUBE_WALL
    prof = [(ri, FLOOR-4), (65.0, FLOOR-4), (66.0, FLOOR-3), (66.0, FLOOR)]
    prof += arc_pts((ro + 6, FLOOR + 6), 6, 270, 180)
    prof += arc_pts((ro + 8, zt - 8), 8, 180, 90)
    prof += [(79.0, zt), (80.0, zt + 1), (80.0, -BASE_T), (ri, -BASE_T)]
    t = revolve_rz(prof)
    for a in (60, 120, 240, 300): t += Rot(0, 0, a)*gusset_y(ro - 1, 0, zt, 80 - ro - 4, -24, 4)
    win = rnd(Pos(0, FLOOR - 1 + (GATE_H + 1)/2)*Rectangle(100, GATE_H + 1), 6, 0)          # gate window (YZ)
    t -= extrude(Plane.YZ.offset(-80).location*win, amount=60)
    t -= box(-99, GATE_X[1]+0.4, -99, 99, FLOOR-9, FLOOR+1)
    t -= Pos(0, 0, -50)*extrude(rnd(Pos(PINION_X + 74, 0)*Rectangle(200, 68), 6, 0), amount=50)
    for px, py in LIFT_POSTS: t -= cyl(px, py, INSERT, FLOOR-5, FLOOR+3)
    for px, py in GATE_BRK_H: t -= cyl(px, py, INSERT, FLOOR-5, FLOOR-4+8.5)
    t -= cyl(PINION_X, 0, MOTOR_D + 3.0, FLOOR - 20, 0)
    for x, y in XFER_H: t -= cyl(x, y, M4C, -99, 0) + cyl(x, y, 8, -99, zt)
    t -= box(FLOOR_OPEN[0], FLOOR_OPEN[1], -FLOOR_OPEN[2], FLOOR_OPEN[2], FLOOR-10, FLOOR+1)
    # colour sensor (REV-31-1557) window and mount pad on the +X wall, looking at the seated piece
    sr = Rot(0, 0, SENS_ANG)                                   # features built on +X, then turned to the sensor angle
    pad = sr*box(SENS_PAD_X, ro + 4, -SENS_W/2 - 3, SENS_W/2 + 3, SENS_Z - SENS_H/2 - 3, SENS_Z + SENS_H/2 + 3)
    t += pad - cyl(0, 0, ri, SENS_Z - 20, SENS_Z + 20)
    t -= sr*box(ri - 3, ro + 5, -SENS_WIN_Y/2, SENS_WIN_Y/2, SENS_Z - SENS_WIN_Z/2, SENS_Z + SENS_WIN_Z/2)
    for dy in (-SENS_HOLE_DY/2, SENS_HOLE_DY/2): t -= sr*xcyl(dy, SENS_Z, M3TAP, SENS_PAD_X + 2, ro + 5)
    return single(t)
# ---- v0.4 gate: servo -> 1908 hub -> printed crank -> printed link -> slab. Every pin axis is along Y (v0.3 had
# the slab lug bored along X while the link was bored along Y, so it could not be assembled).
GATE_R, GATE_L = p("gate_crank_r", 30.0, PROV), p("gate_link_l", 50.0, PROV)
GATE_HUB_Y = p("gate_hub_face_y", -72.0, PROV, "hub face; crank y -72..-67, link -66.5..-62.5, slab lug -62..-55")
CRANK_Y, LINK_Y, LUG_Y = (-72.0, -67.0), (-66.5, -62.5), (-62.0, -55.0)
LUG_DZ = 4.0                                       # slab pin sits 4 mm below the slab bottom, inside the lug
GATE_CZ = FLOOR - GATE_R - GATE_L - 1.0 - LUG_DZ  # closed: slab bottom 1 mm below the seat floor; open: slab top 1 mm below it
GATE_CX = (GATE_X[0] + GATE_X[1])/2
def gate_pin_z(phi_deg):
    ph = math.radians(phi_deg)
    return GATE_CZ + GATE_R*math.sin(ph) + math.sqrt(GATE_L**2 - (GATE_R*math.cos(ph))**2)
def gate_lift(phi_deg): return gate_pin_z(phi_deg) + LUG_DZ                # slab bottom
def gate_phi(closed): return 90.0 if closed is True else -90.0 if closed is False else float(closed)
def make_gate(closed):
    zb = gate_pin_z(gate_phi(closed)) + LUG_DZ
    g = box(GATE_X[0], GATE_X[1], -54, 54, zb, zb+GATE_H)
    # wedge top on the upstream (-X) face: a following piece that touches the slab is cammed back, not trapped
    g -= Pos(GATE_X[0], 0, zb+GATE_H)*Rot(0, 45, 0)*Box(4.2, 120, 4.2)
    lug = box(GATE_X[0]-3, GATE_X[1], LUG_Y[0], -53.0, zb-LUG_DZ-6, zb+8)
    g += lug - ycyl(GATE_CX, zb-LUG_DZ, INSERT, LUG_Y[0]-1, LUG_Y[0]+6)         # M4 insert, pin screw from the link side
    return g
def make_gate_crank(closed):
    ph = math.radians(gate_phi(closed)); pin = (GATE_CX + GATE_R*math.cos(ph), GATE_CZ + GATE_R*math.sin(ph))
    c = prism_xz(hull([(GATE_CX, GATE_CZ, 17.0), (*pin, 7.0)]), *CRANK_Y)
    c -= ycyl(GATE_CX, GATE_CZ, 8.5, CRANK_Y[0]-1, CRANK_Y[1]+1)                  # clears the hub boss / spline screw
    for dx, dz in ((8, 8), (8, -8), (-8, 8), (-8, -8)):                            # 16 mm pattern to the 1908 hub
        q = (GATE_CX + dx*math.cos(ph) - dz*math.sin(ph), GATE_CZ + dx*math.sin(ph) + dz*math.cos(ph))
        c -= ycyl(*q, M4C, CRANK_Y[0]-1, CRANK_Y[1]+1) + ycyl(*q, 7.6, CRANK_Y[1]-3.0, CRANK_Y[1]+1)
    c -= ycyl(*pin, INSERT, CRANK_Y[0]+1, CRANK_Y[1]+1)                             # crank-pin insert (blind, from link side)
    return c
def gate_link_ends(phi):
    ph = math.radians(phi)
    return (GATE_CX + GATE_R*math.cos(ph), GATE_CZ + GATE_R*math.sin(ph)), (GATE_CX, gate_pin_z(phi))
def make_gate_link(closed):
    a, b = gate_link_ends(gate_phi(closed))
    L = math.dist(a, b); ang = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
    t = LINK_Y[1] - LINK_Y[0]
    k = box(0, L, -t/2, t/2, -4, 4) + ycyl(0, 0, 11, -t/2, t/2) + ycyl(L, 0, 11, -t/2, t/2)
    k -= ycyl(0, 0, 4.3, -9, 9) + ycyl(L, 0, 4.3, -9, 9)                         # rides on the M4 shoulder of each pin screw
    return Pos(a[0], (LINK_Y[0]+LINK_Y[1])/2, a[1])*Rot(0, -ang, 0)*k
def gate_servo_place():
    return Pos(GATE_CX + 10, GATE_HUB_Y - 12.8 - HUB_T, GATE_CZ)*Rot(-90, 0, 0)
def gate_hw(closed):
    a, b = gate_link_ends(gate_phi(closed))
    return dict(gate_servo_2000_0025_0003=servo_shape(gate_servo_place()),
                gate_hub_1908=ycyl(GATE_CX, GATE_CZ, HUB_D, GATE_HUB_Y-HUB_T, GATE_HUB_Y),
                gate_pin_screws_M4=ycyl(*a, 4.0, CRANK_Y[0]+1.5, LINK_Y[1]) + ycyl(*a, 7.0, LINK_Y[1], LINK_Y[1]+4.0)
                                   + ycyl(*b, 4.0, LINK_Y[0], LUG_Y[0]+5.5) + ycyl(*b, 7.0, LINK_Y[0]-4.0, LINK_Y[0]))
def make_gate_servo_bracket():
    """v0.4: the gate servo had no mount in v0.3. Printed bracket: servo ear plate + a web that rises outside the
    crank/link sweep (x > -20) to two inserts under the lift-tube flange."""
    pl = GATE_HUB_Y - HUB_T - 12.8; cx = GATE_CX + 10
    b = box(cx-27.2-6, -2.0, pl+2.6, pl+6.5, GATE_CZ-17, GATE_CZ+17) - box(cx-19, cx+19, pl+2.0, pl+7.0, GATE_CZ-10.5, GATE_CZ+10.5)
    b += box(-18.0, 22.0, pl+2.6, -52.0, FLOOR-10, FLOOR-4)                      # top pad under the flange
    b += box(-18.0, -2.0, pl+2.6, pl+8.0, GATE_CZ-17, FLOOR-4)                    # web
    b += box(-18.0, -2.0, pl+2.6, -52.0, FLOOR-16, FLOOR-10)                     # web return
    for x, y in SERVO["ear_holes"]: b -= ycyl(cx + x, GATE_CZ + y, 4.5, pl-1, pl+10)
    for x, y in GATE_BRK_H: b -= cyl(x, y, M4C, FLOOR-30, FLOOR) + cyl(x, y, 8.0, FLOOR-30, FLOOR-10+1.5)
    return single(b)
FUN_X0 = -200.0
def fun_w(x, xe):
    """inner half-width: smooth cosine convergence from the transfer exit to the gate"""
    hw = XFER_W/2; t = max(0.0, min(1.0, (x - FUN_X0)/(xe - FUN_X0)))
    return 50.0 + (hw - 50.0)*0.5*(1 + math.cos(math.pi*t))
def make_funnel():
    """v0.5: lofted feeding funnel - smooth cosine-converging walls (no corners for a piece to catch on), 8 mm cove
    between floor and walls (anti-jam, centres the pieces), 10 mm entry flare, rounded top lip, two posts screwing up
    into base inserts, gate guide channel and removable gate access (the slab drops out below after 2 screws)."""
    xe = GATE_X[0] - 6; t = 3.0; c = 8.0
    top = min(FLOOR - 4 + 48, -BASE_T - 5)
    secs = []
    for i in range(13):
        x = FUN_X0 + (xe - FUN_X0)*i/12
        w = fun_w(x, xe); fl = 10.0*max(0.0, 1 - (x - FUN_X0)/30.0)
        poly = [(-w-t-fl, top), (-w-t, FLOOR-4), (w+t, FLOOR-4), (w+t+fl, top), (w+fl, top), (w, FLOOR+c), (w-c, FLOOR),
                (-(w-c), FLOOR), (-w, FLOOR+c), (-w-fl, top)]
        secs.append(make_face(Polyline(*[(x, y, z) for y, z in poly], close=True)))
    f = loft(secs, ruled=True)
    for k in (-1, 1):
        f += box(GATE_X[0]-6, GATE_X[1]+6, *sorted((k*50, k*60)), FLOOR-GATE_H-6, min(FLOOR+GATE_H+4, -BASE_T-4.5))
        f -= box(GATE_X[0]-0.4, GATE_X[1]+0.4, *sorted((k*49, k*55)), FLOOR-GATE_H-10, FLOOR+GATE_H+10)
    f += box(xe-2, GATE_X[0]-0.4, -56, 56, FLOOR-4, FLOOR)                     # floor bridge up to the gate slot
    f -= box(GATE_X[0]-0.4, GATE_X[1]+0.4, -55, 55, FLOOR-GATE_H-10, FLOOR+0.01)
    f -= box(GATE_X[0]-3.4, GATE_X[1]+0.4, -63, -49, FLOOR-GATE_H-20, FLOOR+GATE_H+10)
    for x, y in FUNNEL_H:
        f += cyl(x, y, 11, top - 2, -BASE_T) + rib2d_y(x, y, top)
        f -= cyl(x, y, M4C, FLOOR-10, 0) + cyl(x, y, 8, FLOOR-10, top - 6)
    return single(f)
def rib2d_y(x, y, top):
    """short web joining a funnel post to the wall"""
    s = 1 if y > 0 else -1
    return box(x - 2, x + 2, *sorted((y - s*12, y)), FLOOR - 4, top)
# ---- head-entry model (2D, quasi-static): what the rising piece meets inside the head
def clip_poly(poly, zmin):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]
        ina, inb = a[1] >= zmin, b[1] >= zmin
        if ina: out.append(a)
        if ina != inb:
            t = (zmin - a[1])/(b[1] - a[1]); out.append((a[0] + t*(b[0]-a[0]), zmin))
    return out
def ramp_polys(off):
    face = [ramp_contact(-6, off), ramp_contact(70, off), add(ramp_contact(70, off), N_, -6), add(ramp_contact(-6, off), N_, -6)]
    lead = [ramp_contact(-6, off), ramp_contact(-22, off), add(ramp_contact(-22 - LEAD_RUN, off), N_, -14), add(ramp_contact(-6, off), N_, -6)]
    return [q for q in (clip_poly(face, ZR1 + 1.5), clip_poly(lead, ZR1 + 1.5)) if len(q) >= 3]
def circle_poly_pen(c, r, poly):
    """penetration depth of a circle into a convex polygon (0 if clear)"""
    inside = True; best = 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]
        ex, ez = b[0]-a[0], b[1]-a[1]; L2 = ex*ex + ez*ez
        t = max(0, min(1, ((c[0]-a[0])*ex + (c[1]-a[1])*ez)/L2)) if L2 else 0
        d = math.dist(c, (a[0]+t*ex, a[1]+t*ez)); best = min(best, d)
        if (ex*(c[1]-a[1]) - ez*(c[0]-a[0])) * (ex*(poly[(i+2) % len(poly)][1]-a[1]) - ez*(poly[(i+2) % len(poly)][0]-a[0])) < 0: inside = False
    return r + best if inside else max(0.0, r - best)
def head_obstacles():
    obs = [("brace_" + str(i), (b, 6.0)) for i, b in enumerate(BR)]
    arc = guard_arc(42, 44.4); n = len(arc)//2
    for i in range(n-1):
        obs.append(("shooter_guard", [arc[i], arc[i+1], arc[n*2-2-i], arc[n*2-1-i]]))
    return obs
HEAD_OBS = head_obstacles()
BORES = [(FLOOR, 0.0, TUBE_ID/2, "lift tube"), (-BASE_T, 0.0, max(BORE, TURRET_BORE)/2 + 0.5, "base plate"),
         (0.0, RING_TOP, TURRET_BORE/2, "turret bore"), (RING_TOP, ZR0, (BORE+1)/2, "spacer ring"), (ZR0, ZR1, (BORE+1)/2, "rotating plate")]
def bore_pen(xh, yh, zc, r):
    worst = (0.0, "")
    for z0, z1, R, nm in BORES:
        if zc + r < z0 or zc - r > z1: continue
        d = 0.0 if z0 <= zc <= z1 else min(abs(zc - z0), abs(zc - z1))
        rho = math.sqrt(max(0.0, r*r - d*d)); pen = math.hypot(xh, yh) + rho - R
        if pen > worst[0]: worst = (pen, nm)
    return worst
def feed_sim(name, phi, x_start):
    """Lift the piece; in head frame the ramp (spring) pushes it toward the wheel. Returns dict."""
    r = BALLS[name]/2; a = math.radians(-phi)
    xh, yh = x_start*math.cos(a), x_start*math.sin(a)
    z = FLOOR + r; log = []; worst_bore = (0, ""); max_off = 0.0; prev_off = 0.0; dodz = 0.0
    while z < ZR1 + 80:
        z += 1.0
        off_needed = None
        for step in range(0, 91):
            x_try = xh - step*0.5                            # ramp pushes the piece toward head -X first
            pen_w = r + WHEEL_D/2 - math.dist((x_try, z), WC)
            pen_b = bore_pen(x_try, yh, z, r)[0]
            if pen_w > 0.5 or pen_b > 0.3: break
            if all(circle_poly_pen((x_try, z), r, q) <= 0.05 for q in ramp_polys(0.0)): xh = x_try; off_needed = 0.0; break
        if off_needed is None:                                # cannot move further: ramp must retract
            for k in range(0, int(RAMP_FLOAT/0.5) + 1):
                if all(circle_poly_pen((xh, z), r, q) <= 0.05 for q in ramp_polys(k*0.5)): off_needed = k*0.5; break
        if off_needed is None: return dict(ok=False, why=f"ramp jam at z={z:.0f}", z=z, xh=xh, off=None, bore=worst_bore)
        log.append((z, off_needed)); max_off = max(max_off, off_needed); dodz = max(dodz, off_needed - prev_off); prev_off = off_needed   # 1 mm z steps
        for nm, ob in HEAD_OBS:
            pen = (r + ob[1] - math.dist((xh, z), ob[0])) if isinstance(ob, tuple) else circle_poly_pen((xh, z), r, ob)
            if pen > 0.3: return dict(ok=False, why=f"hits {nm} at z={z:.0f}", z=z, xh=xh, off=max_off, bore=worst_bore)
        xs_, ys_ = xh*math.cos(-a) - yh*math.sin(-a), xh*math.sin(-a) + yh*math.cos(-a)
        if not (PLAT_X[0] + 3 <= xs_ <= PLAT_X[1] - 3 and abs(ys_) <= PLAT_Y - 3):
            return dict(ok=False, why=f"rolls off the platform at z={z:.0f}", z=z, xh=xh, off=max_off, bore=worst_bore)
        bp = bore_pen(xh, yh, z, r); worst_bore = max(worst_bore, bp)
        if bp[0] > 0.5: return dict(ok=False, why=f"rubs {bp[1]} {bp[0]:.1f} mm", z=z, xh=xh, off=max_off, bore=worst_bore)
        comp = r + WHEEL_D/2 - math.dist((xh, z), WC)
        if comp >= ENGAGE:
            return dict(ok=True, why="wheel engaged", z=z, xh=xh, off=max_off, bore=worst_bore, plat=z - r, dodz=dodz, log=log)
    return dict(ok=False, why="never reached the wheel", z=z, xh=xh, off=max_off, bore=worst_bore)
FEED = {}
for bn in BALLS:
    for x0 in (TUBE_ID/2 - BALLS[bn]/2, 0.0):
        for phi in range(-180, 181, 15):
            FEED[(bn, round(x0, 1), phi)] = feed_sim(bn, phi, x0)
PLAT_NEEDED = max(v.get("plat", -999) for v in FEED.values() if v["ok"]) if any(v["ok"] for v in FEED.values()) else plat_top(70)
TH_HI = p("lift_top_angle", round(th_for_top(PLAT_NEEDED + 3.0), 1), PROV, "servo angle at the top of the stroke (plus 3 mm)")
XFER = dict(transfer_frame=make_transfer_frame(TH_HI), lift_frame=make_lift_frame(TH_HI), transfer_funnel=make_funnel(), gate_servo_bracket=make_gate_servo_bracket())

# v0.5 sensors: envelopes = REV STEP bounding boxes (MANUFACTURERS/key_specs.md); the REV STEP itself goes in the FULL_DETAIL export
_ro = TUBE_ID/2 + TUBE_WALL
_yo = -MOUNT_W/2 + HOME_WALL
SENSORS = dict(home_switch_REV_31_1462=box(-HOME_SW["L"]/2, HOME_SW["L"]/2, _yo, _yo + HOME_SW["T"],
                                           PLATFORM_Z - T0 - 0.5 - HOME_SW["H"], PLATFORM_Z - T0 - 0.5),
               color_sensor_REV_31_1557=Rot(0, 0, SENS_ANG)*box(_ro + 4, _ro + 4 + SENS_D, -SENS_W/2, SENS_W/2, SENS_Z - SENS_H/2, SENS_Z + SENS_H/2))
# %% CELL 8: assemblies
def turret_parts(ball_name="POLLEN", lift=None, gate_closed=False, proxy=False, export=False):
    lift = TH_LO if lift is None else lift
    rot = {**ROT, **SHOOT, "floating_ramp": RAMPS[ball_name], **HW_ROT, **SHOOTER_HW}
    if not export:       # wheel tread envelope = exact outer surface; spokes are irrelevant to clearance and very slow
        rot["compliant_wheels"] = ycyl(*WC, WHEEL_D, -WHEEL_W, WHEEL_W) - ycyl(*WC, 14, -30, 30)
    stat = {**STATIC, **XFER, **HW_STATIC, **lift_hw(lift), **gate_hw(gate_closed),
            "lift_bars": make_lift_bars(lift), "lift_platform": make_platform(lift, TH_HI),
            "gate_slab": make_gate(gate_closed), "gate_link": make_gate_link(gate_closed), "gate_crank": make_gate_crank(gate_closed),
            **SENSORS}
    return (proxy_of(rot), proxy_of(stat)) if proxy else (rot, stat)
def assembly(ball_name="POLLEN", angle=0, lift=None, explode=0.0, with_ball=False, label="turret", light=True):
    """light=True: vendor parts as measured envelopes (files about 1/30 the size); light=False: full goBILDA STEP detail."""
    rot, stat = turret_parts(ball_name, lift, proxy=light, export=not light)
    kids = []
    for i, (k, v) in enumerate(rot.items()):
        c = v.moved(Location((0, 0, T0+explode*(1+(i % 6))), (0, 0, angle))); c.label = k; kids.append(c)
    for k, v in stat.items():
        c = v.moved(Location((0, 0, T0-explode*(0 if "base" in k else 1)))); c.label = k; kids.append(c)
    if not light:
        hr, hs = hardware_detail()
        for c in hr: kids.append(c.moved(Location((0, 0, T0+explode), (0, 0, angle))))
        for c in hs: kids.append(c.moved(Location((0, 0, T0-explode))))
    if with_ball:
        b = ball(BALLS[ball_name], ball_at_pinch(BALLS[ball_name])).moved(Location((0, 0, T0), (0, 0, angle)))
        b.label = ball_name + "_reference"; kids.append(b)
    return Compound(label=label, children=kids)

# ---- v0.4 hardware registry: every purchased item with its placement; the BOM quantities are counted from here
HW = []
def hw(pn, desc, loc=None, group="stat", note="", price="", src=""):
    HW.append(dict(pn=pn, desc=desc, loc=loc, group=group, note=note, price=price, src=src))
def ax(x, y, z, axis):
    """screw STEP frame: head top at origin, shank along -z. axis = direction the shank points."""
    return Pos(x, y, z)*{"-z": Rot(0, 0, 0), "+z": Rot(180, 0, 0), "+y": Rot(90, 0, 0), "-y": Rot(-90, 0, 0)}[axis]
def nut(x, y, z, axis):
    """2812 nyloc STEP frame: axis Y, y 0..4.85. axis = outward direction from the clamped face."""
    return Pos(x, y, z)*{"+y": Rot(0, 0, 0), "-y": Rot(0, 0, 180), "+z": Rot(-90, 0, 0), "-z": Rot(90, 0, 0)}[axis]
M4 = {8: "2800-0004-0008", 10: "2800-0004-0010", 12: "2800-0004-0012", 14: "2800-0004-0014", 16: "2800-0004-0016",
      20: "2800-0004-0020", 25: "2800-0004-0025", 30: "2800-0004-0030", 35: "2800-0004-0035", 40: "2800-0004-0040"}
NUT = "2812-0004-0007"
def build_registry():
    HW.clear()
    gb = BEARING_MODE == "gobilda"
    # turret
    if gb: hw("3208-0004-0001", "Gear-driven turret 105 mm ID (ring, races, pinion, motor mount)", group="stat", price="$169.99", src="goBILDA")
    hw("5203-2402-0019", "Yellow Jacket 312 rpm (turret)", group="stat", price="", src="goBILDA")
    hw("5203-2402-0001", "Yellow Jacket 6000 rpm (flywheel)", group="rot", price="US$85.98 (Abra)", src="goBILDA")
    for s_ in (-1, 1): hw("3613-0014-0072", "GripForce Gecko wheel 72 mm", group="rot", price="$8.99")
    for s_ in (-1, 1): hw("1309-0016-4008", "Sonic hub 8 mm REX", group="rot", price="AUD 13.50")
    hw("3417-4008-0016", "HTD 5 mm pulley 16T (motor)", group="rot", price="$9.99")
    hw("3417-4008-0024", "HTD 5 mm pulley 24T (wheel shaft)", group="rot", price="$12.99")
    hw("3412-0009-0445", "HTD 5 mm belt 445 mm 9 mm wide (no vendor STEP; modelled as pitch-path band)", group="rot", price="$6.39")
    hw("2106-4008-1680", "8 mm REX shaft 168 mm, cut to %.0f mm (wheel shaft)" % SHAFT_CUT, group="rot")
    hw("1611-0514-4008", "Flanged bearing 8 mm REX bore, 14 OD (wheel shaft, motor side; flange direction VERIFY)", Pos(WC[0], Y1-4, WC[1]), group="rot")
    hw("1611-0514-4008", "Flanged bearing 8 mm REX bore, 14 OD (wheel shaft, plain side; flange direction VERIFY)", Pos(WC[0], -Y1+4, WC[1])*Rot(0, 0, 180), group="rot")
    mx_, mz_ = MOTOR_XZ
    for h_ in HW:
        if h_["pn"] == "3417-4008-0016": h_["loc"] = Pos(mx_, Y1+7, mz_)*Rot(90, 0, 0)
        if h_["pn"] == "3417-4008-0024": h_["loc"] = Pos(WC[0], Y1+1, WC[1])*Rot(-90, 0, 0)
        if h_["pn"] == "2106-4008-1680": h_["loc"] = Pos(WC[0]+43.35, -Y1-4.3-23.42, WC[1]-6.97); h_["note"] = "full-length STEP shown; cut to length"
    hw("2000-0025-0002", "Servo 25-2 torque (lift)", lift_servo_place(), group="stat", price="$36.99")
    hw("2000-0025-0003", "Servo 25-3 speed (gate)", gate_servo_place(), group="stat")
    hw("1908-0025-0032", "Servo hub 25T 32 mm (lift; face orientation VERIFY)", Pos(LIFT_XL, LIFT_SERVO_YH-HUB_T, LIFT_ZB), group="stat", price="$7.99")
    hw("1908-0025-0032", "Servo hub 25T 32 mm (gate; face orientation VERIFY)", Pos(GATE_CX, GATE_HUB_Y-HUB_T, GATE_CZ), group="stat", price="$7.99")
    sx_, sz_ = sync_point(TH_LO)
    hw("2106-4008-0640", "8 mm REX shaft 64 mm (lift sync shaft)", Pos(sx_+43.35, -32.0-23.42, sz_-6.97), group="stat")
    # fasteners: positions and lengths from the stack-ups
    for x, y in RING_H: hw(M4[20 if gb else 16], "M4 SHCS ring/spacer/rotating plate", ax(x, y, ZR1, "-z"), "rot")
    if gb:
        for x, y in RACE_H + GUARD_H: hw(M4[10], "M4 SHCS race/guard from below", ax(x, y, -BASE_T, "+z"))
    for x, y in MOUNT_H: hw(M4[25], "M4 SHCS hanger: base + spacer into rail insert", ax(x, y, -BASE_T, "+z"))
    for x, y in ROBOT_HOLES: hw("M4 (length after M1/M2)", "rail to robot platform - MEASURE plate thickness first", group="stat", note="OPEN")
    for x, y in FOOT_H:
        hw(M4[20], "M4 SHCS side-plate foot", ax(x, y, ZR1+10, "-z"), "rot"); hw(NUT, "M4 nyloc nut under rotating plate", nut(x, y, ZR0, "-z"), "rot")
    for s_ in (-1, 1):
        for b_ in BR: hw(M4[16], "M4 SHCS brace end (insert)", ax(b_[0], s_*(Y1+4), b_[1], "-y" if s_ > 0 else "+y"), "rot")
        for g_ in GUARD_SCREWS: hw(M4[16], "M4 SHCS guard (insert)", ax(g_[0], s_*(Y1+4), g_[1], "-y" if s_ > 0 else "+y"), "rot")
        for a_ in PIN_A:
            q = pin_at(a_, 0); hw(M4[16], "M4 SHCS ramp slide pin (insert in ramp; add 6 mm printed sleeve)", ax(q[0], s_*(Y1+4), q[1], "-y" if s_ > 0 else "+y"), "rot")
            q = add(pin_at(a_, 0), N_, 32); hw(M4[16], "M4 SHCS spring anchor", ax(q[0], s_*(Y1+4), q[1], "-y" if s_ > 0 else "+y"), "rot")
            hw(NUT, "M4 nyloc nut spring anchor", nut(q[0], s_*Y0, q[1], "-y" if s_ > 0 else "+y"), "rot")
    mx, mz = MOTOR_XZ
    for hx in (-8, 8):
        for hz in (-8, 8): hw(M4[10], "M4 SHCS shooter motor face", ax(mx+hx, Y1, mz+hz, "-y"), "rot")
    for q in LEGS: hw(M4[30], "M4 SHCS belt cover", ax(q[0], Y1+19.4+4, q[1], "-y"), "rot")
    pl = LIFT_SERVO_YH - HUB_T - 12.8
    for x, y in SERVO["ear_holes"]:
        hw(M4[12], "M4 SHCS lift servo ear", ax(LIFT_XL+10+x, pl+6.5+4, LIFT_ZB+y, "-y")); hw(NUT, "M4 nyloc lift servo ear", nut(LIFT_XL+10+x, pl, LIFT_ZB+y, "-y"))
    plg = GATE_HUB_Y - HUB_T - 12.8
    for x, y in SERVO["ear_holes"]:
        hw(M4[12], "M4 SHCS gate servo ear", ax(GATE_CX+10+x, plg+6.5+4, GATE_CZ+y, "-y")); hw(NUT, "M4 nyloc gate servo ear", nut(GATE_CX+10+x, plg, GATE_CZ+y, "-y"))
    for k in range(4): hw(M4[10], "M4 SHCS lift bar to 1908 hub")
    for k in range(4): hw(M4[8], "M4 SHCS gate crank to 1908 hub")
    hw(M4[16], "M4 SHCS gate crank pin (shoulder: link rides on the shank)"); hw(M4[16], "M4 SHCS gate slab pin")
    for x, y in GATE_BRK_H: hw(M4[12], "M4 SHCS gate servo bracket to tube flange (insert)", ax(x, y, FLOOR-10+1.5, "+z"))
    for x, y in XFER_H: hw(M4[16], "M4 SHCS transfer frame to base (insert)", ax(x, y, -BASE_T-4, "+z"))
    for x, y in FUNNEL_H: hw(M4[16], "M4 SHCS funnel post to base (insert)", ax(x, y, -19.0, "+z"))
    hw("REV-31-1462", "REV Magnetic Limit Switch (turret home), with its magnet in the stop-tab pocket", Pos(0, -MOUNT_W/2 + HOME_WALL, PLATFORM_Z - T0 - 0.5 - HOME_SW["H"] - 12.5),
       group="stat", src="REV", note="REV STEP placed (body); magnet 6 x 5 pressed into the rotating plate")
    hw("REV-31-1557", "REV Color Sensor V3 (piece presence at the seat, I2C)", Rot(0, 0, SENS_ANG)*Pos(TUBE_ID/2 + TUBE_WALL + 4, 0, SENS_Z)*Rot(0, 0, -90),
       group="stat", src="REV", note="REV STEP placed; window (y=0 face) looks through the tube")
    for k in range(2): hw("M3 x 16 SHCS + M3 nut (generic, supplier TBD)", "home switch to rail pod", group="stat", note="awaiting selection")
    for k in range(2): hw("M3 x 8 SHCS (generic, supplier TBD)", "colour sensor to housing pad (threads into printed 2.5 mm hole; heat-set M3 insert alternative)", group="stat", note="awaiting selection")
    for x, y in LIFT_POSTS: hw(M4[25] if False else M4[40], "M4 SHCS lift post to tube floor (insert) - length from post height", ax(x, y, LIFT_ZB-24, "+z"))
    # lift pivots: every scissor joint except the synced stage-1 crossing; screw + nyloc
    for i, (bl, br, tl, tr) in enumerate(lift_pins(TH_LO)):
        joints = [((bl[0]+tr[0])/2, (bl[1]+tr[1])/2)] if i != SYNC_STAGE else []
        joints += [tl, tr] if i < LIFT_N - 1 else []
        for j in joints:
            for s_ in (-1, 1):
                hw(M4[12], "M4 SHCS scissor pivot", ax(j[0], s_*(PLANE_A[1]+4), j[1], "-y" if s_ > 0 else "+y"))
                hw(NUT, "M4 nyloc scissor pivot", nut(j[0], s_*PLANE_B[0], j[1], "-y" if s_ > 0 else "+y"))
    for s_ in (-1, 1):
        for j in (lift_pins(TH_LO)[-1][2], lift_pins(TH_LO)[-1][3], lift_pins(TH_LO)[0][1]):
            hw(M4[16], "M4 SHCS scissor to platform / frame slider pin", ax(j[0], s_*(PLANE_A[1]+4), j[1], "-y" if s_ > 0 else "+y"))
            hw(NUT, "M4 nyloc scissor end pin", group="stat")
    hw(M4[16], "M4 SHCS far bottom pivot into frame insert", ax(LIFT_XL, 44.0, LIFT_ZB, "-y"))
    for k in range(2): hw("M3 x 4 set screw", "set screw for printed sync-shaft collar (generic M3)", note="generic")
    for k in range(sum(1 for v in [1])): pass
    if not gb:
        for a_ in RR["stations"]:
            for k in range(2):
                hw("ServoCity 22 mm OD flanged bearing, 8 mm bore (PN VERIFY)", "roller bearing (X-contact station)", group="stat", price="$1.99")
                hw("2106-4008-0240", "8 mm REX shaft 24 mm (roller axle)", group="stat")
            for k in range(2): hw(M4[40], "M4 SHCS roller station post to base")
        hw("1309-0016-4008", "Sonic hub (printed pinion)", group="stat", price="AUD 13.50")
    # inserts: counted from every INSERT-sized hole in the printed parts (see insert_count in run_info)
    return HW
build_registry()
def _hw_shape(pn):
    if pn == "REV-31-1462":                                   # STEP holds the switch body (z 12.5..27.5) and the magnet tab: body only
        v = vendor(pn)
        return None if v is None else Compound([q for q in v.solids() if q.bounding_box().min.Z > 10.0])
    v = vendor(pn) if (pn[:4].isdigit() or pn.startswith("REV-")) else None
    return v
def hardware_detail():
    """full-detail compounds (vendor STEP) for every registry item that has a placement"""
    rot, stat = [], []
    for h in HW:
        if h["loc"] is None: continue
        v = _hw_shape(h["pn"])
        if v is None: continue
        c = h["loc"]*v; c.label = f"{h['pn']} {h['desc']}"
        (rot if h["group"] == "rot" else stat).append(c)
    return rot, stat
# %% CELL 9: whole-robot integration (robot geometry is estimated)
def robot_reference():
    r = make_robot_reference()
    if MOUNT_MODE == "cut_platform":
        o = Pos(MOUNT_CX, 0)*Rectangle(MOUNT_L, MOUNT_W) - Pos(MOUNT_CX, 0)*Rectangle(MOUNT_L+20, 2*SLOT_HALF)
        for x, y in MOUNT_H: o -= Pos(x, y)*Circle(M4C/2)
        r["platform_plate_CUT_ESTIMATE"] = extrude(o, amount=PLATFORM_T).moved(Location((0, 0, PLATFORM_Z-PLATFORM_T)))
    return r
def integrated():
    return Compound(label="robot_plus_turret", children=list(robot_reference().values()) + [assembly(label="turret")])

# %% CELL 10: validation (computed geometry; NOT physical validation)
RESULTS = []
def check(name, ok, detail="", basis="exact", info=False, open_=False):
    """basis: exact = modelled part geometry; simplified = envelope or approximation involved;
    assumed = depends on robot figures you have not measured; kinematic = quasi-static motion model; calc = hand calculation"""
    s = "OPEN" if open_ else "INFO" if info else ("PASS" if ok else "FAIL")
    RESULTS.append((s, basis, name, detail)); print(f"{s:4s} [{basis}] {name} {detail}")
def vol(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(getattr(ba.min, c) > getattr(bb.max, c) or getattr(bb.min, c) > getattr(ba.max, c) for c in "XYZ"): return 0.0
    tot = 0.0
    for s in a.solids():
        for t in b.solids():
            i = s & t
            if i is not None: tot += sum(q.volume for q in i.solids())
    return tot
printed = {**{k: v for k, v in STATIC.items()}, **ROT, **SHOOT, **XFER, "floating_ramp": RAMPS["POLLEN"],
           "lift_bar_x12": bar((0, 0), (LIFT_L, 0), 0, BAR_T), "lift_platform": make_platform(TH_LO, TH_HI),
           "gate_slab": make_gate(False), "gate_link": make_gate_link(False), "gate_crank": make_gate_crank(False),
           "lift_sync_collar_x2": ycyl(0, 0, 14.0, 0, 3.0) - Pos(0, 1.5, 0)*Rot(90, 0, 0)*extrude(RegularPolygon(8.15/math.sqrt(3), 6, major_radius=True), amount=5, both=True) - xcyl(1.5, 0, 2.8, 0, 8)}
for k, v in printed.items():
    bb = v.bounding_box(); dims = sorted((bb.size.X, bb.size.Y, bb.size.Z))
    check(f"{k}: one valid solid, fits 256 mm bed", v.is_valid and len(v.solids()) == 1 and dims[2] <= 248,
          f"solids={len(v.solids())} {bb.size.X:.0f}x{bb.size.Y:.0f}x{bb.size.Z:.0f}")
# intended contacts are tested as fits instead of being skipped
INTENDED = [{"wheel_shaft_2106", x} for x in ("compliant_wheels", "pulley_wheel_3417_24T", "side_plate_motor", "side_plate_plain",
            "shaft_bearings_1611", "shaft_eclip", "wheel_hubs_1309")] + \
           [{"shooter_motor", "pulley_motor_3417_16T"}, {"shooter_motor", "side_plate_motor"}, {"turret_motor", "turret_pinion"},
            {"turret_pinion", "gobilda_ring_and_inner_race"}, {"gobilda_motor_mount", "turret_motor"},
            {"shaft_bearings_1611", "side_plate_motor"}, {"shaft_bearings_1611", "side_plate_plain"}, {"shaft_eclip", "shaft_bearings_1611"},
            {"pulley_wheel_3417_24T", "shaft_bearings_1611"}, {"compliant_wheels", "wheel_hubs_1309"},
            {"lift_bars", "lift_hub_1908"}, {"lift_hub_1908", "lift_servo_2000_0025_0002"}, {"lift_bars", "lift_sync_shaft_2106"},
            {"lift_sync_shaft_2106", "lift_sync_collars"}, {"lift_bars", "lift_far_pivot_screw_M4"}, {"lift_far_pivot_screw_M4", "lift_frame"},
            {"gate_hub_1908", "gate_servo_2000_0025_0003"}, {"gate_servo_bracket", "gate_servo_2000_0025_0003"}, {"gate_crank", "gate_hub_1908"}, {"gate_pin_screws_M4", "gate_crank"},
            {"gate_pin_screws_M4", "gate_link"}, {"gate_pin_screws_M4", "gate_slab"},
            {"printed_pinion", "turret_motor"}, {"base_plate", "turret_motor"}, {"home_switch_REV_31_1462", "mount_rail_right"}, {"color_sensor_REV_31_1557", "transfer_frame"}, {"pinion_hub_1309", "turret_motor"}, {"pinion_hub_1309", "printed_pinion"},
            {"roller_axles_2106", "roller_bearings_22mm"},
            {"printed_pinion", "roller_ring"}, {"pinion_guard", "turret_motor"}] + \
           [{"roller_axles_2106", f"roller_bracket_station_{a}"} for a in RR["stations"]] + [{"roller_bearings_22mm", "roller_ring"}]
def ball_pen(center, rad, shape):
    """Penetration (mm) of a sphere into a shape, from exact point-to-solid distance.
    v0.3 note: sphere-box booleans in this OCCT build returned wrong volumes (0 or 100x too large),
    so no check uses a sphere boolean any more."""
    c = Vector(*center); worst = 0.0
    for so in shape.solids():
        bb = so.bounding_box()
        if any(getattr(c, a) + rad < getattr(bb.min, a) or getattr(c, a) - rad > getattr(bb.max, a) for a in "XYZ"): continue
        d = so.distance_to(c)
        worst = max(worst, rad + d if so.is_inside(c) else rad - d)
    return worst
def clashes(A, B=None, tol=1.0):
    pairs = itertools.combinations(A.items(), 2) if B is None else itertools.product(A.items(), B.items())
    return [(a, b, round(o, 1)) for (a, x), (b, y) in pairs if {a, b} not in INTENDED and (o := vol(x, y)) > tol]
_t0 = time.time()
for bn in BALLS:
    rot, _ = turret_parts(bn)
    c = clashes(rot); check(f"rotating head self-interference, ramp at {bn} position", not c, str(c[:6]),
                            "exact" if USE_VENDOR_CAD and VENDOR.get("5203-2402-0001") is not None else "simplified")
print(f"  head self-interference {time.time()-_t0:.0f} s"); _t0 = time.time()
rot, stat = turret_parts()
c = clashes(stat); check("stationary parts self-interference (lift down, gate open)", not c, str(c[:6]), "simplified")
print(f"  stationary self-interference {time.time()-_t0:.0f} s"); _t0 = time.time()
# printed roller ring: gear mesh and roller contact
if BEARING_MODE == "printed_roller":
    cd = RR["gear_m"]*(RR["gear_z"]+RR["pin_z"])/2
    check("printed ring gear centre distance", abs(cd - PINION_X) < 0.05, f"{cd:.2f} mm vs pinion at {PINION_X}")
    flange_low = vol(ROT["roller_ring"], HW_STATIC["roller_bearings_22mm"])
    check("roller ring: rollers sit 0.3 mm off the flange faces (no preload modelled)", flange_low < 0.5, f"overlap {flange_low:.2f} mm3", "simplified")
def stop_angle(sign):
    lo, hi = 90.0, 200.0
    for _ in range(12):
        mid = (lo+hi)/2
        if vol(ROT["rotating_plate"].moved(Location((0, 0, 0), (0, 0, sign*mid))), STATIC.get("stop_post", STATIC.get("mount_rail_left"))) > 0.01: hi = mid
        else: lo = mid
    return lo
STOPS = (stop_angle(1), stop_angle(-1)); SOFT = math.floor(min(STOPS) - SOFT_MARGIN)
_t0 = time.time()
check("hard stops", 140 < min(STOPS) < 185, f"+{STOPS[0]:.1f}/-{STOPS[1]:.1f}; software +/-{SOFT} deg")
bad = {}
rot, stat = turret_parts(proxy=True)
for bn in BALLS:
    rot, _ = turret_parts(bn, proxy=True)
    for ang in sorted(set(list(range(-SOFT, SOFT+1, 15)) + [SOFT])):
        moved = {k: v.moved(Location((0, 0, 0), (0, 0, ang))) for k, v in rot.items()}
        c = clashes(moved, stat)
        if c: bad.setdefault((bn, c[0][0], c[0][1]), []).append(ang)
check("rotation sweep 15 deg steps, both ramp positions, against stationary parts", not bad, str({k: v[:4] for k, v in bad.items()}), "simplified")
print(f"  rotation sweep {time.time()-_t0:.0f} s"); _t0 = time.time()

print(f"  sweeps {time.time()-_t0:.0f} s"); _t0 = time.time()
# ---- transfer
# 1 head entry: 2D quasi-static model in the head frame at every turret angle, two start positions on the platform
for bn in BALLS:
    rows = {k: v for k, v in FEED.items() if k[0] == bn}
    bad = [(k[1], k[2], v["why"]) for k, v in rows.items() if not v["ok"]]
    offs = [v["off"] for v in rows.values() if v["off"] is not None]
    check(f"{bn}: head entry at every turret angle (lead-in pushes it onto the wheel; no jam, no obstruction)", not bad,
          f"{len(rows)-len(bad)}/{len(rows)} cases OK; failures {bad[:4]}; max ramp retraction {max(offs) if offs else 0:.1f} of {RAMP_FLOAT:.1f} mm", "kinematic")
    oks = [v for v in rows.values() if v["ok"]]
    if oks: check(f"{bn}: lift height needed for hand-off", True, f"platform top {min(v['plat'] for v in oks):.0f}..{max(v['plat'] for v in oks):.0f} mm (turret frame)", "kinematic", info=True)
# 2 lift mechanism over the stroke against stationary parts (gate closed) and at the top against the head
steps = [TH_LO + (TH_HI - TH_LO)*i/8 for i in range(9)]
_, statp = turret_parts(proxy=True, gate_closed=True)
own = ("lift_bars", "lift_platform", "lift_hub_1908", "lift_far_pivot_screw_M4", "lift_sync_shaft_2106", "lift_sync_collars", "lift_servo_2000_0025_0002")
hits = {}
for t in steps:
    lb, pl = make_lift_bars(t), make_platform(t, TH_HI)
    for k, v in statp.items():
        if k in own: continue
        if vol(lb, v) > 1: hits.setdefault("bars-" + k, []).append(round(t))
        if vol(pl, v) > 1: hits.setdefault("platform-" + k, []).append(round(t))
    if vol(lb, pl) > 1: hits.setdefault("bars-platform", []).append(round(t))
check("lift bars and platform clear every stationary part over the stroke (9 positions)", not hits, str({k: v[:4] for k, v in hits.items()}), "kinematic")
rotp, _ = turret_parts(proxy=True)
lb, pl = make_lift_bars(TH_HI), make_platform(TH_HI, TH_HI); hits = {}
for ang in range(-SOFT, SOFT+1, 15):
    for k, v in rotp.items():
        vm = v.moved(Location((0, 0, 0), (0, 0, ang)))
        if vol(lb, vm) > 1 or vol(pl, vm) > 1: hits.setdefault(k, []).append(ang)
check("lift at the top of its stroke clears the rotating head at every turret angle", not hits, str({k: v[:4] for k, v in hits.items()}), "kinematic")
xs = [lift_pins(t)[-1][2][0] for t in steps]
check("lift motion is purely vertical (platform pivot x constant over the stroke)", max(xs) - min(xs) < 1e-6, f"stroke {plat_top(TH_HI) - plat_top(TH_LO):.0f} mm, {TH_LO}..{TH_HI} deg", "exact")
for bn in BALLS:
    xr = TUBE_ID/2 - BALLS[bn]/2
    check(f"{bn}: seated piece (against the +X wall) is supported by the platform", PLAT_X[0] + 3 <= xr <= PLAT_X[1] - 3, f"centre x {xr:.1f}", "exact")
    worst = max((v["bore"] for k, v in FEED.items() if k[0] == bn), key=lambda q: q[0])
    check(f"{bn}: clears the tube and turret bores on the way up", worst[0] <= 0.5, f"worst {worst[0]:.1f} mm ({worst[1]})", "kinematic")
# gate: closed blocks, open clears, closing needs a gap (double-feed analysis)
gate_c, gate_o = make_gate(True), make_gate(False)
sw = lift_sweep(TH_HI, step=12.0, grow=0.0)
for bn in BALLS:
    r = BALLS[bn]/2
    pw = ball_pen((GATE_X[0] - r - 0.5, 0, FLOOR + r), r, sw)
    check(f"{bn}: piece waiting at the closed gate is clear of the lift sweep", pw <= 0.3, f"{pw:.1f} mm", "kinematic")
    pp = max(ball_pen((x, 0, FLOOR + r + 0.5), r, gate_o) for x in range(-150, int(TUBE_ID/2 - r) + 1, 5))
    check(f"{bn}: open gate leaves the entry path clear", pp <= 0.3, f"{pp:.1f} mm", "exact")
    pen = ball_pen((GATE_X[0] - r + 3, 0, FLOOR + r), r, gate_c)
    check(f"{bn}: closed gate stops it", pen >= 2.5, f"test penetration {pen:.1f} mm", "exact")
GAP = {}
for b1, b2 in itertools.product(BALLS, BALLS):
    r1 = BALLS[b1]/2; c1 = TUBE_ID/2 - r1
    GAP[(b1, b2)] = round(max(0.0, (c1 - r1) - GATE_X[0] + 1.0), 1)
check("double feed: seated piece is clear of the closing gate", all(TUBE_ID/2 - BALLS[b] > GATE_X[1] for b in BALLS), "", "exact")
check("double feed: gap needed between consecutive pieces for the gate to close", False,
      "; ".join(f"{a}->{b}: {g} mm" for (a, b), g in GAP.items()) + " (touching pieces jam the gate; your transfer must space them)", "kinematic", open_=True)
print(f"  transfer checks {time.time()-_t0:.0f} s"); _t0 = time.time()
# 3 v0.4 gate linkage through its whole stroke (every 15 deg of crank), against every stationary part
_, statg = turret_parts(proxy=True)
gate_own = ("gate_slab", "gate_link", "gate_crank", "gate_servo_2000_0025_0003", "gate_hub_1908", "gate_pin_screws_M4")
hits = {}
for ph in range(-90, 91, 15):
    mv = {"gate_slab": make_gate(ph), "gate_link": make_gate_link(ph), "gate_crank": make_gate_crank(ph), **gate_hw(ph)}
    for a_, A in mv.items():
        for b_, B in statg.items():
            if b_ in gate_own or {a_, b_} in INTENDED: continue
            if vol(A, B) > 0.5: hits.setdefault(f"{a_}-{b_}", []).append(ph)
    for a_, b_ in (("gate_link", "gate_crank"), ("gate_link", "gate_slab"), ("gate_crank", "gate_servo_2000_0025_0003")):
        if vol(mv[a_], mv[b_]) > 0.5: hits.setdefault(f"{a_}-{b_}", []).append(ph)
check("gate linkage clears all stationary parts and itself at 13 crank positions (-90..90 deg)", not hits, str({k: v[:4] for k, v in hits.items()}), "kinematic")
lk = [math.dist(*gate_link_ends(ph)) for ph in range(-90, 91, 5)]
check("gate link length constant over the stroke (pins on one axis, model consistent)", max(lk) - min(lk) < 1e-6, f"{lk[0]:.3f} mm", "exact")
# pinch: upward slab force at the 9.3 kg-cm gate servo; near top dead centre the mechanism advantage grows without limit
def dz_dphi(ph, h=0.01): return (gate_pin_z(ph + h) - gate_pin_z(ph - h))/math.radians(2*h)
GATE_TQ = 9.3*0.0981
pinch = {ph: GATE_TQ/max(1e-6, dz_dphi(ph)/1000) for ph in (-90+5, -45, 0, 45, 80, 85, 88)}
check("gate closing force on whatever is above the slab (stall torque / dz/dphi)", True,
      "; ".join(f"{ph:+d} deg: {F:.0f} N" for ph, F in pinch.items()) + " -> a piece or finger over the slab near the end of closing is squeezed hard: "
      "software must not close on a detected piece; cover the slab top with the funnel lip", "calc", info=True)
# 4 v0.4 lift drive torque along the stroke: weight + acceleration + ramp cam resistance, vs a continuous rating
SERVO_STALL_KGCM = 21.6; SERVO_CONT_FRAC = p("servo_continuous_fraction", 0.33, PROV, "no manufacturer continuous rating published; 1/3 of stall is a design guideline, not a spec")
LIFT_MOVING_KG = p("lift_moving_mass", round(sum(v.volume for v in make_lift_bars(TH_LO).solids())*1.3e-6 + make_platform(TH_LO, TH_HI).volume*1.3e-6*0.6, 3), PROV,
                   "printed bars + platform from CAD volume, PETG-CF 1.30 g/cm3, platform at 60 % fill estimate")
ACC = p("lift_peak_accel", 4.0, PROV, "m/s2; REQUIRES the software ramp in LiftGate.java (stroke in 0.35 s, trapezoid). Full-speed 0.20 s stroke = about 12 m/s2")
MU = p("lift_pivot_friction_factor", 1.5, PROV, "x static torque for 20 printed pivots and the sync shaft; to be measured")
RAMP_SPRING = p("ramp_spring_force", 6.0, MEASURE, "N at full ramp retraction; spring not yet chosen")
def _face_dodz():
    """ramp retraction per mm of vertical piece travel = |n_z| of the ramp surfaces a rising piece can touch: the main face and
    the two lead-in faces (virtual work, no friction; friction is in MU). v0.4 run 1 used the feed-model step log, which jumps
    when the model switches from sliding the piece to retracting the ramp (non-physical), so it is not used."""
    pts = [(ramp_contact(-6), ramp_contact(70)), (ramp_contact(-22), ramp_contact(-6)),
           (add(ramp_contact(-22 - LEAD_RUN), N_, -14), ramp_contact(-22))]
    return max(abs(b_[0]-a_[0])/math.dist(a_, b_) for a_, b_ in pts)
DODZ_FACES = _face_dodz()
def _feed_slope(name):
    """retraction per mm of lift from the feed model of the real ramp outline (4 mm moving window, worst case over all
    start positions and turret angles): replaces the face-normal estimate, which counted lip faces the part did not have"""
    best = {}
    for (bn, x0, ph), v in FEED.items():
        if bn != name or not v.get("ok") or not v.get("log"): continue
        L = v["log"]
        for i in range(len(L) - 4):
            k = round(L[i][0]); sl = (L[i+4][1] - L[i][1])/(L[i+4][0] - L[i][0])
            best[k] = max(best.get(k, 0.0), sl)
    return best
SLOPE = {bn: _feed_slope(bn) for bn in BALLS}
DODZ = max(max(v.values(), default=0.0) for v in SLOPE.values())
def lift_torque_profile():
    rows = []; feed_ok = [v for k, v in FEED.items() if v["ok"]]
    for i in range(21):
        th_ = TH_LO + (TH_HI - TH_LO)*i/20; t = math.radians(th_)
        dzdth = LIFT_N*LIFT_L*math.cos(t)/1000.0                     # m per rad at the driven joint
        w = (BALL_MASS + LIFT_MOVING_KG)*(9.81 + ACC)
        # ramp: retraction off(z) from the feed model; virtual work F_v = F_spring(off) * d(off)/dz (worst case NECTAR)
        cam = 0.0
        for bn in BALLS:                                                # spring force x simulated retraction rate at this lift height
            zc = round(plat_top(th_) + BALLS[bn]/2)
            cam = max(cam, RAMP_SPRING*max([SLOPE[bn].get(zc + d, 0.0) for d in (-2, -1, 0, 1, 2)]))
        tq = (w + cam)*dzdth*MU                                         # N m
        rows.append((round(th_, 1), round(plat_top(th_), 1), round(tq/0.0981, 2), round(w, 2), round(cam, 2), round(dzdth*1000, 1)))
    return rows
LIFT_TQ = lift_torque_profile()
tq_peak = max(r[2] for r in LIFT_TQ)
check(f"lift servo torque vs continuous guideline (21.6 kg-cm stall x 0.33) incl. weight, {ACC:.0f} m/s2 acceleration, pivot friction x{MU}, ramp spring {RAMP_SPRING} N",
      tq_peak <= SERVO_STALL_KGCM*SERVO_CONT_FRAC, f"peak {tq_peak:.1f} kg-cm at {max(LIFT_TQ, key=lambda r: r[2])[0]} deg; "
      f"guideline {SERVO_STALL_KGCM*SERVO_CONT_FRAC:.1f}; stall margin {SERVO_STALL_KGCM/tq_peak:.1f}x", "calc")
RAMP_MAX = min((SERVO_STALL_KGCM*SERVO_CONT_FRAC*0.0981/MU/(r[5]/1000.0) - r[3])/max(DODZ, 1e-3) for r in LIFT_TQ if r[4] > 0)
check("ramp cam ratio used (retraction per mm of lift)", True, f"{DODZ:.2f} mm/mm peak (4 mm window) from the feed simulation of the real ramp outline; face-normal estimate {DODZ_FACES:.2f} (v0.4 method, counted clipped faces)", "calc", info=True)
check("largest ramp spring force the lift can push through anywhere in the ramp zone (continuous guideline)", True, f"{RAMP_MAX:.1f} N - CONFLICT: the spring also has to hold the squeeze during the shot (force not yet known); see report section Lift vs ramp", "calc", info=True)
CYCLE_S = p("cycle_time_s", 1.5, PROV, "one shot every 1.5 s worst case")
duty = 2*(TH_HI - TH_LO)/60*0.20/CYCLE_S
check("lift servo duty (moving time / cycle) - heating; holding at the bottom costs ~0 torque", duty < 0.6, f"{duty*100:.0f} % moving; "
      "servo heating is NOT modelled; run the 50-cycle heat test (TEST_PLAN T6)", "calc")
check("lift stroke time", True, f"servo minimum {(TH_HI-TH_LO)/60*0.20:.2f} s at 6 V; commanded 0.35 s (software ramp) to keep acceleration at {ACC} m/s2", "calc", info=True)
check("servo electrical limits R502 (stall 2.5 A at 6 V, <4 A; output power < 8 W)", 2.5 < 4.0 and 2.12*5.24/4 < 8, f"est. peak output {2.12*5.24/4:.1f} W", "calc")
check("servo travel needed (lift) within 135 deg narrow-PWM range", TH_HI - TH_LO < 135, f"{TH_HI-TH_LO:.0f} deg", "calc")
xs_lo, xs_hi = slider_x(TH_HI + LIFT_STOP_MARGIN[1]), slider_x(TH_LO - LIFT_STOP_MARGIN[0])
check("lift hard stops: slider slot ends at commanded range +1.5 deg (top) / -1.0 deg (bottom)", True,
      f"slot x {xs_lo:.1f}..{xs_hi:.1f}; platform slot is 1-1.5 deg longer so the frame slot is the stop", "exact", info=True)
# 5 v0.4 contact classification (no penetration is called a clearance)
CONTACTS = []
def contact(pair, value, category, basis, physical):
    CONTACTS.append((pair, value, category, basis, physical))
for bn in BALLS:
    worst = max((v["bore"] for k, v in FEED.items() if k[0] == bn), key=lambda q: q[0])
    contact(f"{bn} vs {worst[1]} on the way up", f"{worst[0]:+.1f} mm (positive = overlap)", "incidental rubbing" if worst[0] > 0 else "clearance",
            "kinematic, nominal diameter", "YES: depends on real piece size; run the gauge-ring coupon")
contact("wheel vs piece at hand-off", f"{ENGAGE:.1f} mm tyre compression", "intended compression", "kinematic", "YES: grip test")
contact("wheel vs piece in the pinch", f"{SQUEEZE:.1f} mm diametral squeeze", "intended compression", "design value", "YES: speed/accuracy test")
contact("ramp vs piece", "spring-loaded, retracts up to %.0f mm" % max((v['off'] or 0) for v in FEED.values()), "intended compression", "kinematic", "YES: spring choice")
contact("1611 bearings in side plates", f"pocket {BRG_OD+BRG_CLR:.2f} on 14.00 OD", "intended fit (light press/slip)", "calc", "YES: bearing coupon")
contact("REX hex in sync bars / collars", "8.15 across flats on 8.00 REX", "intended fit (slip)", "calc", "YES: hex coupon")
contact("M4 screws in heat-set inserts (pivots, gate pins)", "thread engagement", "intended fit", "exact", "no")
contact("lift slider pins at slot ends", "0 mm at +1.5/-1.0 deg overtravel", "intended contact (hard stop)", "exact", "YES: stall current at stop")
# piece size tolerance: rerun the head-entry model with each piece 1.5 mm larger and smaller
BALL_TOL = p("ball_tolerance_studied", 1.5, MEASURE, "mm on diameter; measure 10 real pieces of each kind")
TOL = {}
_balls0 = dict(BALLS)
for bn in list(_balls0):
    for dd in (-BALL_TOL, BALL_TOL):
        BALLS[bn] = _balls0[bn] + dd
        res = [feed_sim(bn, phi, TUBE_ID/2 - BALLS[bn]/2) for phi in range(-180, 181, 30)]
        TOL[(bn, dd)] = (sum(r["ok"] for r in res), len(res), max(r["bore"][0] for r in res))
    BALLS[bn] = _balls0[bn]
for (bn, dd), (ok_, n_, bw) in TOL.items():
    check(f"{bn} {dd:+.1f} mm: head entry still works (tolerance study)", ok_ == n_, f"{ok_}/{n_} OK, worst bore overlap {bw:+.1f} mm", "kinematic")
# 6 v0.4 belt: real pitch path (HTD 5M: 3.6 mm total, 9 mm wide) and its clearances
def make_belt(c_off=0.0):
    mx, mz = MOTOR_XZ; ux, uz = _dir[0]/_n, _dir[1]/_n; mx, mz = mx + ux*c_off, mz + uz*c_off
    yb = (Y1+1+Y1+13)/2
    outer = prism_xz(hull([(*WC, PULLEY_PD_W/2 + 1.5), (mx, mz, PULLEY_PD_M/2 + 1.5)]), yb-4.5, yb+4.5)
    inner = prism_xz(hull([(*WC, PULLEY_PD_W/2 - 2.1), (mx, mz, PULLEY_PD_M/2 - 2.1)]), yb-6, yb+6)
    return outer - inner
BELT = make_belt()
bc = {k: round(vol(BELT, v), 1) for k, v in {**SHOOT, **{k: v for k, v in SHOOTER_HW.items() if "pulley" not in k}}.items()}
bc = {k: v for k, v in bc.items() if v > 0.5}
check("belt (pitch path, 3.6 x 9 mm) clears side plate, cover, legs, motor and wheels", not bc, str(bc), "exact")
slack = 2*SLOT_IN
check("belt fitting: motor slid in by SLOT_IN gives belt slack to pass the 1.8 mm pulley flanges", slack >= 2*math.pi*1.8/2, f"{slack:.0f} mm of path slack", "calc")
print(f"  v0.4 linkage/torque/contact/belt checks {time.time()-_t0:.0f} s"); _t0 = time.time()
# 6 envelope and mounting
rot, stat = turret_parts()
allv = list(rot.values()) + list(stat.values())
top = T0 + max(v.bounding_box().max.Z for v in rot.values())
low = T0 + min(v.bounding_box().min.Z for v in allv)
check("start height <= 18 in (turret only)", top <= START, f"top {top:.0f} mm, margin {START-top:.0f} mm", "assumed")
check("lowest turret point", True, f"{low:.0f} mm above floor ({low/IN:.2f} in)", "assumed", info=True)
bbs = [v.bounding_box() for k, v in STATIC.items() if k != "mount_adapter" and "spacer" not in k]
fx = max(b.max.X for b in bbs) - min(b.min.X for b in bbs); fy = max(b.max.Y for b in bbs) - min(b.min.Y for b in bbs)
check("stationary footprint at base level within mounting area", fx <= MOUNT_L + 0.5 and fy <= MOUNT_W + 0.5, f"{fx:.0f} x {fy:.0f}", "assumed")
sweptR = max(math.hypot(q.X, q.Y) for k, v in rot.items() for q in v.tessellate(0.5)[0])
check("swept radius of the head (keep-out above your platform)", True, f"R{sweptR:.0f} mm", "exact", info=True)
if MOUNT_MODE == "adapter":
    c = [f"{r}-{k}" for r, R in ADAPTER.items() for k, v in {**STATIC, **XFER, **HW_STATIC}.items() if "mount_" not in k and vol(R, v) > 1]
    c += [f"{r}-{k}@{a}" for r, R in ADAPTER.items() for a in range(-SOFT, SOFT+1, 30) for k, v in {**ROT, **SHOOT}.items() if vol(R, v.moved(Location((0, 0, 0), (0, 0, a)))) > 1]
    check("mount adapter clears turret, transfer and the rotating head", not c, str(c[:5]))
RING_SCREW = 20 if BEARING_MODE == "gobilda" else 16
for name, length, grip in ((f"ring screw M4x{RING_SCREW}", RING_SCREW, ROT_T-4+SPACER_T), ("race/post screw M4x10", 10, BASE_T-4)):
    check(f"thread engagement {name}", 5 <= length-grip <= 8.5, f"{length-grip:.1f} mm", "calc")
mx, mz = MOTOR_XZ
check("belt 3412-0009-0445 centre distance", True, f"{BELT_C:.1f} mm (16T:24T), motor slot -{SLOT_IN:.0f}/+{SLOT_OUT:.0f} mm", "calc", info=True)
check("wheel shaft bearing pocket fit", 14.0 < BRG_OD+BRG_CLR <= 14.2, f"{BRG_OD+BRG_CLR:.2f} mm for 14 mm OD (coupon decides)", "calc")

# %% CELL 11: STEP / STL / DXF exports
import trimesh
OUT = "firefly_out"; shutil.rmtree(OUT, ignore_errors=True)
for d in ("CAD/parts", "CAD/dxf", "PRINT/parts", "PRINT/coupons", "PRINT/template", "PRINT/spares", "ENGINEERING", "SOURCE"): os.makedirs(f"{OUT}/{d}", exist_ok=True)
for k, v in printed.items(): export_step(v, f"{OUT}/CAD/parts/{k}.step")
export_step(assembly(light=False), f"{OUT}/CAD/turret_assembly_FULL_VENDOR_DETAIL.step")
export_step(assembly(), f"{OUT}/CAD/turret_assembly.step")
for bn in BALLS:
    export_step(assembly(bn, with_ball=True, label=bn), f"{OUT}/CAD/config_{bn}.step")
    export_step(assembly(bn, lift=TH_HI, label=bn+"_lift_up"), f"{OUT}/CAD/config_{bn}_lift_up.step")
for ang in (-90, 90, 180 if SOFT >= 180 else SOFT): export_step(assembly(angle=ang, label=f"rot{ang}"), f"{OUT}/CAD/config_rotated_{ang}.step")
export_step(assembly(explode=45, label="exploded"), f"{OUT}/CAD/turret_exploded.step")
export_step(Compound(label="robot_reference_ESTIMATE", children=list(robot_reference().values())), f"{OUT}/CAD/robot_reference_ESTIMATE.step")
export_step(integrated(), f"{OUT}/CAD/robot_plus_turret.step")
export_step(Pos(0, 0, PLATFORM_Z)*Cylinder(sweptR+5, START-PLATFORM_Z, align=(Align.CENTER, Align.CENTER, Align.MIN)), f"{OUT}/CAD/keepout_swept_head_ABOVE_PLATFORM.step")
ORIENT = dict(side_plate_motor=Rot(90, 0, 0), side_plate_plain=Rot(-90, 0, 0), shooter_guard=Rot(90, 0, 0), brace_rear=Rot(90, 0, 0),
              brace_top=Rot(90, 0, 0), belt_cover=Rot(-90, 0, 0), floating_ramp=Rot(90, 0, 0), lift_bar_x12=Rot(90, 0, 0), lift_platform=Rot(180, 0, 0),
              gate_link=Rot(90, 0, 0), mount_rail_left=Rot(180, 0, 0), mount_rail_right=Rot(180, 0, 0),
              gate_slab=Rot(0, 90, 0), gate_crank=Rot(90, 0, 0), lift_sync_collar_x2=Rot(90, 0, 0))
def stl(shape, path, rot=None):
    s = (rot or Rot(0, 0, 0))*shape; bb = s.bounding_box()
    s = s.moved(Location((-bb.center().X, -bb.center().Y, -bb.min.Z)))
    export_stl(s, path, tolerance=0.03, angular_tolerance=0.25)
    m = trimesh.load(path); note = ""
    if not m.is_watertight:                                   # OCCT tessellation seams on tilted cylinder cuts: weld and fill
        m.merge_vertices(); trimesh.repair.fill_holes(m); trimesh.repair.fix_normals(m); m.export(path); note = "repaired (vertices welded, holes filled)"
    check(f"STL watertight {os.path.basename(path)}", trimesh.load(path).is_watertight, note)
for k, v in printed.items(): stl(v, f"{OUT}/PRINT/parts/{k}.stl", ORIENT.get(k))
for k in ("floating_ramp", "lift_bar_x12", "lift_platform", "gate_slab", "gate_link", "rotating_plate"): shutil.copy(f"{OUT}/PRINT/parts/{k}.stl", f"{OUT}/PRINT/spares/")
c1 = box(0, 40, 0, 30, 0, 8) - cyl(20, 15, BRG_OD+BRG_CLR, 1.5, 9) - cyl(20, 15, 10, -1, 9) - cyl(20, 15, 15.4, 6.9, 9)
c2 = box(0, 60, 0, 20, 0, 8) - cyl(8, 10, INSERT, -1, 9) - cyl(22, 10, M4C, -1, 9) - box(32, 52, 6.85, 13.15, -1, 9)
c3 = box(0, 50, 0, 50, 0, 3) + box(0, 50, 0, 4, 3, 30)               # servo-ear and 16 mm pattern coupon
for x, y in SERVO["ear_holes"]: c3 -= cyl(25+x, 25+y, 4.5, -1, 9)
for dx, dy in ((8, 8), (8, -8), (-8, 8), (-8, -8)): c3 -= cyl(25+dx, 25+dy, M4C, -1, 9)
c3 -= cyl(25, 25, 8.3, -1, 9)
stl(c1, f"{OUT}/PRINT/coupons/bearing_1611.stl"); stl(c2, f"{OUT}/PRINT/coupons/insert_clearance_slot.stl"); stl(c3, f"{OUT}/PRINT/coupons/servo_ears_16mm_pattern.stl")
tmpl = extrude(Pos(MOUNT_CX, 0)*Rectangle(MOUNT_L, MOUNT_W), amount=1.2) - extrude(Pos(MOUNT_CX, 0)*Rectangle(MOUNT_L-24, 2*SLOT_HALF-20), amount=3)
for x, y in MOUNT_H + list(ROBOT_HOLES): tmpl -= cyl(x, y, M4C, -1, 3)
stl(tmpl, f"{OUT}/PRINT/template/hole_template.stl")
def dxf(shape, name, z):
    sec = shape.moved(Location((0, 0, -z))) & (Pos(0, 0, 0)*Rectangle(900, 900))
    ex = ExportDXF(unit=Unit.MM); ex.add_layer("CUT"); ex.add_shape(sec, layer="CUT"); ex.write(f"{OUT}/CAD/dxf/{name}.dxf")
dxf(STATIC["base_plate"], "base_plate", -BASE_T/2)
dxf(ROT["rotating_plate"], "rotating_plate", (ZR0+ZR1)/2)
if MOUNT_MODE == "adapter":
    for r, R in ADAPTER.items(): dxf(R, r, PLATFORM_Z - T0 - ADAPTER_T/2)
ex = ExportDXF(unit=Unit.MM); ex.add_layer("HOLES"); ex.add_layer("KEEPOUT_SWEPT_HEAD")
for x, y in MOUNT_H + list(ROBOT_HOLES): ex.add_shape(Pos(x, y)*Circle(M4C/2), layer="HOLES")
ex.add_shape(Circle(sweptR).edges(), layer="KEEPOUT_SWEPT_HEAD"); ex.write(f"{OUT}/CAD/dxf/holes_and_keepout.dxf")

# %% CELL 12: data files written by the notebook
with open(f"{OUT}/ENGINEERING/parameters.csv", "w", newline="") as f:
    csv.writer(f).writerows([["name", "value", "classification", "note"]] + [[k, *v] for k, v in TAGS.items()])
with open(f"{OUT}/ENGINEERING/verification_results.csv", "w", newline="") as f:
    def category(name, basis):
        n = name.lower()
        if n.startswith("stl watertight"): return "watertightness"
        if "valid solid" in n: return "solid validity"
        if basis == "kinematic": return "motion model"
        if basis == "calc": return "calculation"
        if basis == "assumed": return "assumed robot compatibility"
        if any(t in n for t in ("fit", "bearing", "thread", "belt")): return "hardware interface"
        return "static interference"
    csv.writer(f).writerows([["status", "category", "basis", "check", "detail", "physically tested"]] + [(st, category(n, b), b, n, d, "NO") for st, b, n, d in RESULTS])
with open(f"{OUT}/ENGINEERING/feed_simulation.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["piece", "start_x_on_platform", "turret_deg", "ok", "result", "z_at_end", "head_x_at_end", "ramp_retraction_mm", "worst_bore_mm", "platform_top"])
    for (bn, x0, phi), v in FEED.items():
        w.writerow([bn, x0, phi, v["ok"], v["why"], round(v["z"], 1), round(v["xh"], 1), v["off"], round(v["bore"][0], 2), round(v.get("plat", float("nan")), 1)])
# v0.4: BOM counted from the hardware registry (+ printed parts and inserts counted from the CAD)
from collections import OrderedDict
bom = OrderedDict()
for h in HW:
    k = (h["pn"], h["desc"].split(" (")[0] if h["pn"][:4].isdigit() and h["pn"].startswith("2800") is False else h["pn"])
    key = h["pn"] if h["pn"][:4].isdigit() else h["pn"] + " | " + h["desc"]
    r = bom.setdefault(key, dict(pn=h["pn"], desc=h["desc"], qty=0, uses=set(), placed=0, price=h["price"], note=h["note"]))
    r["qty"] += 1; r["uses"].add(h["desc"]); r["placed"] += h["loc"] is not None
def insert_count():
    n = 0
    for k, v in printed.items():
        for f in v.faces().filter_by(GeomType.CYLINDER):
            if abs(f.radius - INSERT/2) < 0.01: n += 1
    return n
N_INSERTS = insert_count()
with open(f"{OUT}/ENGINEERING/BOM_hardware_from_registry.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["part_number", "description", "qty", "qty_placed_in_FULL_DETAIL_step", "unit_price", "uses", "note"])
    for r in bom.values(): w.writerow([r["pn"], r["desc"], r["qty"], r["placed"], r["price"], " / ".join(sorted(r["uses"]))[:300], r["note"]])
    w.writerow(["insert M4 heat-set (McMaster 94459A170 or ruthex M4x8.1)", "counted from every 5.6 mm hole in the printed parts (cylindrical faces; one hole may count twice if split)", N_INSERTS, 0, "$12.09/50", "", "approximate count"])
    for k in printed: w.writerow([f"PRINTED {k}", "see PRINT/parts", 12 if k == "lift_bar_x12" else 2 if k.endswith("_x2") else 1, 0, "", "", ""])
with open(f"{OUT}/ENGINEERING/contact_classification.csv", "w", newline="") as f:
    csv.writer(f).writerows([["pair", "value", "category", "basis", "physical validation needed"]] + CONTACTS)
with open(f"{OUT}/ENGINEERING/lift_torque_profile.csv", "w", newline="") as f:
    csv.writer(f).writerows([["servo_deg", "platform_top_mm_turret_frame", "required_kgcm_incl_friction_accel_ramp", "weight_plus_inertia_N", "ramp_cam_N", "dz_dtheta_mm_per_rad"]] + LIFT_TQ)
with open(f"{OUT}/ENGINEERING/run_info.json", "w") as f:
    json.dump(dict(version=VERSION, env=ENV, modes=dict(MOUNT_MODE=MOUNT_MODE, BEARING_MODE=BEARING_MODE, USE_VENDOR_CAD=USE_VENDOR_CAD),
                   vendor_cad_used={k: v is not None for k, v in VENDOR.items()}, T0=T0, top=top, low=low, swept_R=sweptR,
                   lift=dict(link=LIFT_L, stages=LIFT_N, th_lo=TH_LO, th_hi=TH_HI, stroke=plat_top(TH_HI)-plat_top(TH_LO)), gate_gap=dict((f"{a}->{b}", g) for (a, b), g in GAP.items()),
                   belt_center=BELT_C, motor_xz=MOTOR_XZ, soft_limit=SOFT, stops=STOPS, lift_torque_peak_kgcm=tq_peak, inserts=N_INSERTS, hub_t=HUB_T), f, indent=1, default=str)
if os.path.exists("firefly4.py"): shutil.copy("firefly4.py", f"{OUT}/SOURCE/")
print("FAILED:", [n for s, b, n, d in RESULTS if s == "FAIL"] or "none")

# %% CELL 13: zip and download
shutil.make_archive(f"{VERSION}-{BEARING_MODE}-{MOUNT_MODE}", "zip", OUT)
print("Created", f"{VERSION}-{BEARING_MODE}-{MOUNT_MODE}.zip")
try:
    from google.colab import files; files.download(f"{VERSION}-{BEARING_MODE}-{MOUNT_MODE}.zip")
except ImportError: pass
