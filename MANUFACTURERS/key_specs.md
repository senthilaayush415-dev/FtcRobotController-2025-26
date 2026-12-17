# Key manufacturer specs for Firefly (verified 2026-12-17)

The CAD sources are the manufacturer STEP files, cached by `fetch_sku.py` into `cad_cache/`. The full list is in `sku_db.csv`, which records each file's sha256, solid count and bounding box. The goBILDA SKU download pattern `https://www.gobilda.com/content/step_files/<SKU>.zip` was verified for 29 SKUs. REV publishes its STEP files at `https://www.revrobotics.com/content/cad/<SKU>.STEP` (uppercase `.STEP`; lowercase and `.zip` return 404).

## Motors (12 V figures from the manufacturer spec sheets)
| SKU | No-load speed | Stall torque | Stall current | Encoder at output | Source |
|---|---|---|---|---|---|
| 5203-2402-0019 (19.2:1) | 312 rpm | 24.3 kg·cm | 9.2 A | **537.7 PPR** (28 at the motor) | servocity.com/content/spec_sheets/5203-2402-0019_spec_sheet.pdf |
| 5203-2402-0001 (1:1) | 6000 rpm | 1.47 kg·cm (0.144 N·m) | 9.2 A | **28 PPR** | servocity.com/content/spec_sheets/5203-2402-0001_spec_sheet.pdf ; gobilda.com/5203-series-yellow-jacket-motor-1-1-ratio-24mm-length-8mm-rex-shaft-6000-rpm-3-3-5v-encoder |

The turret ticks per degree follow from these numbers, taking the 2.75:1 ratio from the 3208 product page: 537.7 × 2.75 / 360 = **4.107 ticks/deg**. This matches v0.4's `FireflyTurret.java`.

The official price of 5203-2402-0001 is $54.99. The v0.4 BOM listed US$85.98, which was a reseller's price.

## Servos
2000-0025-0002 (25-2 Torque), from gobilda.com/2000-series-dual-mode-servo-25-2/:
- Stall torque: 17.2 / **21.6** / 25.2 kg·cm at 4.8 / 6.0 / 7.4 V.
- Speed: 0.25 / **0.20** / 0.17 s per 60°.
- Stall current: 2.0 / **2.5** / 3.0 A.
- **Maximum PWM range: 500–2500 µs, at 0.150° per µs.** That gives 300°; the page also states "300° maximum rotation".
- Continuous-rotation mode: 900–2100 µs.
- 25-tooth spline. Price $36.99.

2000-0025-0003 (25-3 Speed): the goBILDA page fetch failed (client_error).
- 9.3 kg·cm and 2.5 A stall at 6 V come from v0.3 research.
- The PWM range and 300° travel are **assumed** to be the same as the 25-2 (same family). **VERIFY before relying on them in the Java code.**

## Turret 3208-0004-0001
Product page: gobilda.com/gear-driven-turret-2-75-1-ratio-105mm-id/
- Gear-Driven Turret, 2.75:1 ratio, 105 mm ID.
- $169.99, **SOLD OUT** as of 2026-12-17.
- Includes a 1-side 2-post motor mount and a 64T hub-mount gear. Weighs 438 g.

STEP frame (82 solids), measured with build123d:
- **Axis = Z through the origin.** Bounding box x −72..122.38, y ±72, **z 0..20**.
- **z = 0 is the underside of the outer race.** It is a square solid, x/y ±72, z 0..10. This matches the Firefly turret frame (z = 0 is the base-plate top and the race underside), so the STEP drops in with **no transform** in goBILDA mode.
- Other solids:
  - Inner race: r ≈ 62, z 1..14.
  - Rotating ring/gear: r 71.2, **z 13..20 (top at z = 20 = RING_TOP)**.
  - Bearing elements: r 63–68, z 2..10.
- Motor mount plate: x 72..115, y ±28, z 0..8.
- Pinion gear: centred at **x = 96, y = 0**, z 13..19 (bbox x 69.6..122.4).
- Motor-face holes: Ø4.0 on circles r ≈ 10.3 and 13 around (96, 0), z 2.6..4.4.

Hole patterns (thread-like helical faces make the exact z ranges noisy; positions are exact):
- **Outer race, underside:** 8 × M4 tapped (Ø3.3 tap drill), z 0 upward, at **(±24, ±68) and (±68, ±24)**. These are the base-plate screws.
- **Rotating ring, top face:** M4 tapped on the goBILDA 8 mm grid at **r = 64**: (0, ±64), (±64, 0), (±8, ±64), (±16, ±64), (±64, ±8), (±64, ±16), z 14..19.6. That is 20 holes. The spacer ring and rotating plate bolt here.
- **Inner race:**
  - Tapped Ø3.1 holes (z 8..16) at (±56, 0) and (±28, ±48.5): a 6-hole hex pattern at r = 56.
  - Tapped holes at (±56, ±8), (±8, ±56) and (±56, ±16), (±16, ±56) at z 9–14.
  - 8 × Ø3.5 clearance holes through z 1.1..11 at (±45.16, ±33.42) and (±33.42, ±45.16), on r = 56.2.

Action for the main agent: replace the envelope boxes `gobilda_outer_race`, `gobilda_ring_and_inner_race`, `turret_pinion` and `gobilda_motor_mount` in the full-detail assembly with `cad_cache/3208-0004-0001.step`, placed at the identity transform. Check `RACE_H` and `RING_H` against the patterns above.

## REV sensors (STEP and drawing downloaded and measured)
**REV-31-1462 Magnetic Limit Switch** — $17.50, in stock. Page: revrobotics.com/rev-31-1462. Drawing: revrobotics.com/content/docs/REV-31-1462-DR.pdf (the drawing's title block reads "REV-41-1462", a typo on the drawing).
- **Switch body: 41.5 × 15 × 17 mm.** STEP: x ±20.75, z 12.5..27.5, y 0..17.
  - **2 × M3 clearance holes (Ø3.4), 32 mm pitch**, at x = ±16, z = 20, axis Y. The hole length is about 3 mm, so the mounting ears are 3 mm thick at the y = 0 face.
- **Magnet tab: 22.6 × 9.1 × 6.1 mm.** STEP: x ±11.32, z ±4.57, y 0..6.1.
  - 2 × M3 clearance holes, **16 mm pitch** (x = ±8), axis Y.
  - The magnet is Ø6 × 5 mm at (0, 0.1..5.1, 0).
- Trigger distance with the included magnet: **top 10 mm, side 5 mm**, hysteresis about 5 mm (product page). Supply 3.3–5 V. JST PH 4-pin, REV-31-1407 cable.

**REV-31-1557 Color Sensor V3** — $20.75, in stock. Page: revrobotics.com/rev-31-1557. Drawing: revrobotics.com/content/docs/REV-31-1557-DR.pdf.
- **41.5 × 16.8 × 15 mm** in the STEP and drawing; the page says 41.7 × 17 × 15. STEP: x ±20.75, y 0..16.8, z ±7.5.
- **2 × M3 clearance holes (Ø3.6), 32 mm pitch**, at x = ±16, z = 0, axis Y. Ears are about 3 mm thick at y = 0.
- **The sensing window is the y = 0 face:** a lens solid 15.9 × 7.9 mm at y 0.05..0.25, centred at x 0, z 0.
- Proximity range 1–10 cm. I2C at 0x52, 3.3 V max.

## Not available or not verified
- **3412-0009-0445 belt:** no manufacturer STEP exists (404). It is reconstructed in the CAD.
- **Pages not fetched:** 2000-0025-0003 (fetch failed), 1309, 3417-16, 1611, 1908, the 2106 shafts and the 2800/2812 screws and nuts. Their SKUs exist on the goBILDA STEP server, but their names, prices and stock status were not re-checked today.
- **M3 screws, nuts and set screws:** awaiting selection; no SKU has been chosen.
- **Search tools:** the goBILDA site search is blocked for automated fetches (robots), so product URLs come from search results.
