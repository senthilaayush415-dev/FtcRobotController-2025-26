# Manufacturer CAD workflow
1. `python -I fetch_sku.py goBILDA <SKU>`: downloads the official STEP from the goBILDA server, checks it is real STEP data, caches it in `cad_cache/`, and measures it (sha256, bounding box, solids, main axes) into `sku_db.csv`.
2. For REV and other suppliers: `python -I fetch_sku.py REV <SKU> --url https://www.revrobotics.com/content/cad/<SKU>.STEP` (the URL comes from the product page).
3. `python -I fetch_sku.py --measure-all` re-measures every cached file.
4. `key_specs.md` holds the verified electrical and mechanical specs with their source URLs.

`cad_cache/` and `dl/` are gitignored; anyone can rebuild them with the tool.
