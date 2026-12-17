"""v0.3 vs v0.4 printed-part metrics from the exported STEP files (volume, mass at PETG-CF 1.30 g/cm3 solid-equivalent, bbox, faces)."""
import glob, os, csv, sys
from build123d import import_step
v3 = "/home/claude/v2/v3/pkg/CAD/parts"; v4 = sys.argv[1]; out = sys.argv[2]
rows = []
names = sorted(set(os.path.basename(p)[:-5] for p in glob.glob(f"{v3}/*.step") + glob.glob(f"{v4}/*.step")))
def m(path):
    if not os.path.exists(path): return None
    s = import_step(path); b = s.bounding_box()
    return s.volume, len(s.faces()), f"{b.size.X:.0f}x{b.size.Y:.0f}x{b.size.Z:.0f}"
for n in names:
    a, b = m(f"{v3}/{n}.step"), m(f"{v4}/{n}.step")
    rows.append([n, *(("%.0f" % a[0], a[1], a[2]) if a else ("", "", "")), *(("%.0f" % b[0], b[1], b[2]) if b else ("", "", "")),
                 ("%+.1f %%" % (100*(b[0]/a[0]-1))) if a and b else ("new in v0.4" if b else "removed")])
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["part", "v03_volume_mm3", "v03_faces", "v03_bbox", "v04_volume_mm3", "v04_faces", "v04_bbox", "volume_change"]); w.writerows(rows)
for r in rows: print(r)
