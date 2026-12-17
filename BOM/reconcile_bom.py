"""v0.5 BOM reconciliation: CAD hardware registry (per bearing mode) vs MANUFACTURERS/sku_db.csv.
usage: python reconcile_bom.py <gobilda BOM csv> <roller BOM csv> <sku_db.csv> <print_profiles.csv> <out dir>"""
import csv, re, sys
gb, rl, dbp, pp, out = sys.argv[1:6]
db = {r["sku"]: r for r in csv.DictReader(open(dbp))}
def load(p):
    d = {}
    for r in csv.DictReader(open(p)):
        pn = r["part_number"].strip()
        if pn.startswith("PRINTED"): continue
        pn = ALIAS.get(pn, pn)
        q = int(float(r["qty"] or 0)); pl = r.get("qty_placed_in_FULL_DETAIL_step") or ""
        if pn in d: d[pn]["qty"] += q
        else: d[pn] = dict(desc=r["description"], qty=q, placed=pl, note=r.get("note", ""), price=r.get("unit_price", ""))
    return d
ALIAS = {"insert M4 heat-set (McMaster 94459A170 or ruthex M4x8.1)": "94459A170",
         "M3 x 16 SHCS + M3 nut (generic, supplier TBD)": "M3 SHCS + M3 nut", "M3 x 8 SHCS (generic, supplier TBD)": "M3 SHCS + M3 nut",
         "M3 x 4 set screw": "M3 set screw", "M4 (length after M1/M2)": "M4 robot-mount screws"}
G, R = load(gb), load(rl)
def usd(s):
    m = re.match(r"\s*(?:US)?\$([\d.]+)(?:/(\d+))?", s or "")
    return (float(m.group(1)), int(m.group(2)) if m.group(2) else 1) if m else (None, 1)
rows, issues = [], []
keys = list(dict.fromkeys(list(G) + list(R)))
tot = {"gobilda": 0.0, "printed_roller": 0.0}; unpriced = {"gobilda": [], "printed_roller": []}
for pn in keys:
    k = ALIAS.get(pn, pn); s = db.get(k)
    g, r = G.get(pn, {}), R.get(pn, {})
    qg, qr = g.get("qty", 0), r.get("qty", 0)
    desc = (g or r)["desc"]
    price, pack = usd(s["price"]) if s else (None, 1)
    reverified = bool(s and s.get("verified_date") and "v0.3" not in s["price"] and "reseller" not in s["price"] and price is not None)
    if s is None: status = "Unavailable (no sku_db row)"
    elif k in ("M3 SHCS + M3 nut", "M3 set screw", "M4 robot-mount screws"): status = "Awaiting selection"
    elif reverified and s["cad_filename"]: status = "Confirmed"
    elif s["cad_filename"]: status = "Documented"
    else: status = "Assumed"
    def ext(q):
        if price is None or q == 0: return None
        return round(price*(-(-q//pack) if pack > 1 else q), 2)
    eg, er = ext(qg), ext(qr)
    for m, q, e in (("gobilda", qg, eg), ("printed_roller", qr, er)):
        if q and e is not None: tot[m] += e
        elif q: unpriced[m].append(k)
    rows.append(dict(manufacturer=s["manufacturer"] if s else "", sku=k, name=s["product_name"] if s else desc, cad_desc=desc,
        url=s["official_url"] if s else "", cad_file=s["cad_filename"] if s else "", cad_source=s["cad_source"] if s else "",
        qty_gobilda=qg, qty_roller=qr, placed_gobilda=g.get("placed", ""), unit_price=s["price"] if s else "",
        price_verified=s["verified_date"] if reverified else "not re-verified", ext_gobilda_usd=eg if eg is not None else "",
        ext_roller_usd=er if er is not None else "", availability=s["availability"] if s else "", status=status))
    rp = (g or r).get("price", "")
    if s and rp and usd(rp)[0] is not None and price is not None and abs(usd(rp)[0] - price) > 0.01:
        issues.append(f"- **{k}**: CAD registry price {rp} vs sku_db {s['price']} (sku_db used).")
    if s and "SOLD OUT" in s["availability"].upper(): issues.append(f"- **{k}**: {s['availability']} — order lead time risk; the printed-roller mode avoids it.")
    if s is None: issues.append(f"- **{pn}**: in the CAD registry but not in sku_db.csv.")
    elif s and str(s["qty_v04"]).split()[0].isdigit() and int(str(s["qty_v04"]).split()[0]) != qg and qg:
        issues.append(f"- **{k}**: sku_db qty_v04 = {s['qty_v04']}, v0.5 CAD (goBILDA) = {qg}.")
    if s and not s["cad_filename"]: issues.append(f"- **{k}**: no manufacturer CAD ({s['cad_source'] or 'none listed'}).")
    if s and s["price"] and ("v0.3" in s["price"] or "reseller" in s["price"]): issues.append(f"- **{k}**: price {s['price']} is not from a fresh official-page check.")
    if s and not s["price"] and qg + qr: issues.append(f"- **{k}**: no price in sku_db.")
    if g and g.get("placed") in ("0", 0) and k not in ("M3 SHCS + M3 nut", "M3 set screw", "M4 robot-mount screws", "94459A170"):
        issues.append(f"- **{k}**: 0 placed in the goBILDA FULL_DETAIL STEP (counted in BOM only).")
for pn in db:
    if pn not in [ALIAS.get(k, k) for k in keys]: issues.append(f"- **{pn}**: in sku_db.csv but not used by the v0.5 CAD in either mode.")
# printed parts
pr = list(csv.DictReader(open(pp)))
w = csv.DictWriter(open(f"{out}/BOM_v0.5.csv", "w", newline=""), list(rows[0].keys()) + ["material", "est_mass_g"])
w.writeheader()
for r_ in rows: w.writerow(r_)
mass = 0
for p_ in pr:
    n = p_["part"]; q = 12 if n.endswith("_x12") else 2 if n.endswith("_x2") else 1
    mass += float(p_["mass_est_g"])*q
    w.writerow(dict(manufacturer="printed (team)", sku="PRINTED " + n, name=n, qty_gobilda=q, qty_roller="see roller PRINT/parts",
                    cad_file=f"PRINT/parts/{n}.stl", cad_source="Firefly v0.5 build123d", status="Tested (CAD checks only)",
                    material=p_["material"], est_mass_g=p_["mass_est_g"]))
md = [f"# Firefly v0.5 BOM reconciliation (CAD registry vs MANUFACTURERS/sku_db.csv)", "",
      "Prices are as listed in sku_db.csv. Lines whose price is from v0.3 or a reseller are not re-verified. No SKU or price was invented.", "",
      "## Totals (priced lines only, USD)", f"- goBILDA bearing mode: **${tot['gobilda']:.2f}** — unpriced: {', '.join(unpriced['gobilda']) or 'none'}",
      f"- Printed-roller mode: **${tot['printed_roller']:.2f}** — unpriced: {', '.join(unpriced['printed_roller']) or 'none'}",
      f"- Printed parts (goBILDA mode): estimated {mass/1000:.2f} kg filament (ASSUMED fill factor 0.6).", "",
      "## Mismatches and gaps"] + sorted(set(issues))
open(f"{out}/BOM_RECONCILIATION_v0.5.md", "w").write("\n".join(md) + "\n")
print(tot, len(rows), "hardware lines", len(set(issues)), "issues")
