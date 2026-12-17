# Firefly v0.5 materials (Bambu Lab technical data sheets; typical values, printed test bars)

| Material | E X-Y / Z (MPa) | Tensile X-Y / Z (MPa) | Notes | Used for |
|---|---|---|---|---|
| PETG-CF | 2460 / 1340 | 59 / 38 | stiff, low warp, easy; abrasive: hardened nozzle (P2S standard) | structure: side plates, rotating plate, base, rails, transfer housing, lift frame, gate servo bracket, brace, spacer ring, ramp |
| PAHT-CF | 3860 / 2180 | 88-92 / 47-64 (TDS V2 vs V3 differ) | dry 80 C 12 h before printing; best Z strength and impact; HDT 194 C | small high-stress / wear parts: lift bars, gate crank and link, sync collars, shooter guard (containment), printed gears (roller mode) |
| PETG HF | 1810 / 1540 | 34 / 23 | cheapest, smooth, fast | low-load: funnel, belt cover, cable anchor, lift platform cradle |
| PETG Basic | 1460 / 1120 | 48 / 39 | alternative to PETG HF | same as PETG HF |

Assumptions: the FEA uses PETG-CF with an allowable of 0.4 x tensile strength (infill, notches, layer defects, creep near 40 C).
PETG-CF, PAHT-CF and PETG are NOT interchangeable: changing material requires re-running the FEA (ENGINEERING/FEA) and re-checking
insert and bearing fits (different shrinkage). Printer: Bambu Lab P2S, 256 x 256 x 256 mm, 0.4 mm hardened nozzle.
Sources: Bambu PETG-CF / PAHT-CF / PETG HF / PETG Basic technical data sheets.

Print settings in print_profiles_*.csv: nozzle/bed temperatures are mid-range starting points (ASSUMED) — start from the Bambu Studio
system filament profile for the same material and only change walls / infill / layer height as listed. Mass is an estimate
(solid volume x density x 0.6 fill factor, ASSUMED); weigh the first prints.
