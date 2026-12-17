# Firefly resource audit and connection matrix (checked 2026-12-17)

Status labels: **Confirmed**: used successfully this session. **Tested**: ran with a result. **Documented**: from vendor docs only. **Assumed**. **Unavailable**.

| Resource | Status | What works | Limits / what you would do |
|---|---|---|---|
| build123d 0.14 / OCCT 8.0.1 | Confirmed | All CAD, STEP/STL export, both modes run end-to-end | Some 2D offsets fail on arc-blended outlines (polygon fallback added) |
| CalculiX 2.21 + gmsh 4.15 | Confirmed | Rail and rotating-plate FEA, v0.4 vs v0.5 | Braced full frame ran out of memory in v0.4 (2 cores, 7 GB) |
| PyVista (Xvfb) + Plotly | Confirmed | RENDERS/render5.py: 15 views + HTML viewer | — |
| Onshape FeatureScript MCP | Confirmed | Feature Studios **Firefly Features** (side plate) and **Firefly Mount Rail** in your Firefly document; `test_feature` returns the solid | Cannot insert library parts, make assemblies or mates, or make drawings. Each call uses your Onshape API allocation |
| FTC Robotics Parts Users library | Documented | Plain STEP imports, view-only | Needs a versioned (`/v/`) link for FeatureScript import. Insert library parts by hand in an Onshape assembly |
| goBILDA product pages + STEP | Tested (v0.4) | STEP by SKU, placed in FULL_DETAIL | SKU database agent is waiting for your WebFetch approval |
| REV sensor docs | Documented | Switch trigger distance, active-low | Board dimensions only in the drawing image → MEASURE M16–M18 |
| GitHub (senthilaayush415-dev/FtcRobotController-2025-26) | Confirmed | Push to `main` | Local `gh` token is invalid; uses the session's GitHub access |
| FTC SDK 12.0 jars | Confirmed | Generated Java compiles with javac (exit 0) | Gradle build and OpMode registration on a real hub are not checked |
| Bambu Studio | Unavailable | — | Release downloads blocked here. Import STLs and apply `print_profiles_*.csv` by hand |
| SimScale | Unavailable | — | No connector. CalculiX is used instead |
| Your Mac (device bridge) | Confirmed link, no folders | — | Add a folder in the desktop app if you want files written there |

## Prioritised plan
- **P0 (blocking build):** measurements M1–M4, M11, M16–M19; approve the SKU agent's WebFetch.
- **P1:** print coupons; check the switch and magnet trigger on the bench; set the ramp spring from M12.
- **P2:** decide the compliant gate link (M19); retry the braced-frame FEA on a larger machine or in Colab.
- **P3:** move the remaining parts to native FeatureScript in Onshape.
