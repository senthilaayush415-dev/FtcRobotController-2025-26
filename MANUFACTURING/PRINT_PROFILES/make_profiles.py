"""Per-part FDM print profiles for Bambu P2S from the exported STLs (bbox, volume, orientation check)."""
import sys, csv, glob, os, trimesh
src, out = sys.argv[1], sys.argv[2]
MAT = {  # part-name prefix -> (material, walls, infill %, pattern, layer mm, notes)
 "side_plate": ("PETG-CF", 5, 40, "gyroid", 0.20, "print flat on outer face; shaft bores reamed to size"),
 "rotating_plate": ("PETG-CF", 5, 40, "gyroid", 0.20, "print flat, top up; magnet pocket faces bed: pause not needed (press-fit after)"),
 "base_plate": ("PETG-CF", 4, 35, "gyroid", 0.20, "print flat"),
 "mount_rail": ("PETG-CF", 4, 40, "gyroid", 0.20, "print upright as modelled (box section closes with bridges <=10 mm)"),
 "mount_spacer": ("PETG-CF", 4, 40, "gyroid", 0.20, ""),
 "spacer_ring": ("PETG-CF", 5, 50, "gyroid", 0.20, "print flat; clamp pads are compression loaded"),
 "transfer_frame": ("PETG-CF", 4, 30, "gyroid", 0.20, "print top flange down, tree supports only in the gate window"),
 "transfer_funnel": ("PETG HF", 3, 15, "gyroid", 0.24, "print upright; low load"),
 "lift_frame": ("PETG-CF", 4, 40, "gyroid", 0.20, ""),
 "lift_platform": ("PETG HF", 3, 25, "gyroid", 0.20, "cradle face up for a smooth contact surface"),
 "lift_bar": ("PAHT-CF", 4, 60, "gyroid", 0.16, "dry 80 C 12 h; print on edge so pin holes are in-plane"),
 "lift_sync_collar": ("PAHT-CF", 4, 60, "gyroid", 0.16, "dry 80 C 12 h"),
 "gate_crank": ("PAHT-CF", 4, 60, "gyroid", 0.16, "dry 80 C 12 h; spline bore reamed"),
 "gate_link": ("PAHT-CF", 4, 60, "gyroid", 0.16, "dry 80 C 12 h; print flat"),
 "gate_slab": ("PETG-CF", 4, 40, "gyroid", 0.20, "wear face up"),
 "gate_servo_bracket": ("PETG-CF", 4, 40, "gyroid", 0.20, ""),
 "floating_ramp": ("PETG-CF", 4, 30, "gyroid", 0.20, "ramp face up (layer lines across feed direction)"),
 "shooter_guard": ("PAHT-CF", 4, 40, "gyroid", 0.20, "containment part: impact"),
 "pinion_guard": ("PETG-CF", 3, 30, "gyroid", 0.20, ""),
 "belt_cover": ("PETG HF", 3, 15, "gyroid", 0.20, "open side down"),
 "brace": ("PETG-CF", 4, 40, "gyroid", 0.20, ""),
 "cable_anchor": ("PETG HF", 3, 25, "gyroid", 0.20, ""),
}
NOZ = {"PETG-CF": (250, 70, "0.4 hardened steel"), "PAHT-CF": (290, 100, "0.4 hardened steel; textured PEI + glue"),
       "PETG HF": (240, 70, "0.4"), }
rows = []
for f in sorted(glob.glob(f"{src}/*.stl")):
    n = os.path.basename(f)[:-4]; key = next((k for k in MAT if n.startswith(k)), None)
    m = trimesh.load(f); ext = m.extents
    mat, w, inf, pat, lh, note = MAT.get(key, ("PETG-CF", 4, 35, "gyroid", 0.20, "UNMAPPED - check"))
    tn, tb, nz = NOZ[mat]
    rows.append(dict(part=n, material=mat, nozzle=nz, nozzle_C=tn, bed_C=tb, layer_mm=lh, walls=w, top_bottom_layers=5,
        infill_pct=inf, infill=pat, bbox_mm="%.0f x %.0f x %.0f" % tuple(ext), fits_P2S=all(e <= 254 for e in ext),
        watertight=m.is_watertight, volume_cm3=round(m.volume/1000, 1), mass_est_g=round(m.volume/1000*(1.30 if 'CF' in mat else 1.27)*0.6, 0), notes=note))
with open(out, "w", newline="") as fh:
    wr = csv.DictWriter(fh, rows[0].keys()); wr.writeheader(); wr.writerows(rows)
print(len(rows), "parts;", sum(not r["fits_P2S"] for r in rows), "too big;", sum(not r["watertight"] for r in rows), "not watertight;",
      "UNMAPPED:", [r["part"] for r in rows if "UNMAPPED" in r["notes"]])
