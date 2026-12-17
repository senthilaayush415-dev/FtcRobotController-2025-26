"""Firefly manufacturer CAD fetch + verification.

usage:  python -I fetch_sku.py goBILDA 5203-2402-0001 [--url URL] [--name "product name"]
        python -I fetch_sku.py --measure-all        (re-measure every cached STEP into sku_db.csv)

- goBILDA: https://www.gobilda.com/content/step_files/<SKU>.zip  (official pattern; a 200 is not proof: the zip must hold a STEP)
- REV / others: pass --url with the STEP or ZIP link taken from the official product page.
Downloads go to dl/<SKU>/ (untrusted, never executed); the verified STEP is cached as cad_cache/<SKU>.step.
The row in sku_db.csv is updated in place (keyed by manufacturer+sku); other columns are preserved.
"""
import sys, os, io, csv, zipfile, hashlib, argparse, urllib.request, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "sku_db.csv")
CACHE = os.path.join(HERE, "cad_cache"); DL = os.path.join(HERE, "dl")
COLS = ["manufacturer", "sku", "product_name", "official_url", "cad_filename", "cad_source", "sha256", "bbox_mm",
        "solids", "main_axes", "mounting_pattern", "shaft_interface", "qty_v04", "price", "availability", "verified_date", "notes"]

def load():
    if not os.path.exists(DB): return []
    with open(DB, newline="") as f: return list(csv.DictReader(f))
def save(rows):
    with open(DB, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for r in rows: w.writerow({c: r.get(c, "") for c in COLS})
def upsert(rows, row):
    for r in rows:
        if r["manufacturer"] == row["manufacturer"] and r["sku"] == row["sku"]:
            r.update({k: v for k, v in row.items() if v not in (None, "")}); return rows
    rows.append(row); return rows

def download(manufacturer, sku, url=None):
    url = url or (f"https://www.gobilda.com/content/step_files/{sku}.zip" if manufacturer.lower() == "gobilda" else None)
    if not url: raise SystemExit("no CAD URL: pass --url from the official product page")
    d = os.path.join(DL, sku); os.makedirs(d, exist_ok=True)
    data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read()
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        names = [n for n in z.namelist() if n.lower().endswith((".step", ".stp")) and not n.startswith("__MACOSX")]
        if not names: raise SystemExit(f"{url}: zip has no STEP ({z.namelist()[:5]})")
        name = names[0]; step = z.read(name)
    else:
        name = os.path.basename(url.split("?")[0]); step = data
    if b"ISO-10303-21" not in step[:200]: raise SystemExit(f"{url}: not a STEP file")
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, f"{sku}.step"); open(out, "wb").write(step)
    return out, name, url

def measure(path):
    from build123d import import_step, GeomType
    s = import_step(path); b = s.bounding_box()
    axes = {}
    for f in s.faces().filter_by(GeomType.CYLINDER):
        try:
            d = f.axis_of_rotation.direction if hasattr(f, "axis_of_rotation") else None
        except Exception: d = None
        if d is None: continue
        key = max(("X", abs(d.X)), ("Y", abs(d.Y)), ("Z", abs(d.Z)), key=lambda t: t[1])[0]
        axes[key] = axes.get(key, 0) + f.area
    main = ",".join(k for k, _ in sorted(axes.items(), key=lambda t: -t[1])[:2])
    return dict(sha256=hashlib.sha256(open(path, "rb").read()).hexdigest()[:16],
                bbox_mm=f"{b.size.X:.2f}x{b.size.Y:.2f}x{b.size.Z:.2f} min({b.min.X:.2f},{b.min.Y:.2f},{b.min.Z:.2f})",
                solids=str(len(s.solids())), main_axes=main)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("manufacturer", nargs="?"); ap.add_argument("sku", nargs="?")
    ap.add_argument("--url"); ap.add_argument("--name", default=""); ap.add_argument("--measure-all", action="store_true")
    a = ap.parse_args(); rows = load(); today = datetime.date.today().isoformat()
    if a.measure_all:
        for r in rows:
            p = os.path.join(CACHE, f"{r['sku']}.step")
            if os.path.exists(p): r.update(measure(p)); print("measured", r["sku"])
        save(rows); sys.exit()
    path, name, url = download(a.manufacturer, a.sku, a.url)
    row = dict(manufacturer=a.manufacturer, sku=a.sku, product_name=a.name, cad_filename=name,
               cad_source=f"manufacturer STEP ({url})", verified_date=today, **measure(path))
    save(upsert(rows, row)); print(row)
