import os
src = open("/home/claude/v2/v4/firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("RAMPS = {")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
for tag, lt in (("v04_truss", True), ("v03_solid", False)):
    f = make_side_plate(1, lighten=lt) + make_side_plate(-1, lighten=lt) + make_brace(0) + make_brace(1) + make_guard()
    f = single(f) if len(f.solids()) > 1 else f
    print(tag, f.is_valid, len(f.solids()), round(f.volume))
    export_step(f, f"parts/shooter_frame_{tag}.step")
