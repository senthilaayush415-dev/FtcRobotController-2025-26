import os, sys
src = open("firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("# %% CELL 7")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
exec(src[src.index("BAR_W, BAR_T = "):src.index("TH_LO = LIFT_TH0")])
out = sys.argv[1]; os.makedirs(out + "/CAD/parts", exist_ok=True); os.makedirs(out + "/PRINT/parts", exist_ok=True)
L = LIFT_L
parts = {"lift_bar_plain_x7": bar((0, 0), (L, 0), 0, BAR_T), "lift_bar_hub_A0near_x1": bar((0, 0), (L, 0), 0, BAR_T, hub=True),
         "lift_bar_hex_A1_x2": bar((0, 0), (L, 0), 0, BAR_T, sync="hex"), "lift_bar_round_B1_x2": bar((0, 0), (L, 0), 0, BAR_T, sync="round")}
for k, v in parts.items():
    print(k, v.is_valid, len(v.solids()), round(v.volume))
    export_step(v, f"{out}/CAD/parts/{k}.step"); export_stl(Rot(90, 0, 0)*v, f"{out}/PRINT/parts/{k}.stl", tolerance=0.03)
