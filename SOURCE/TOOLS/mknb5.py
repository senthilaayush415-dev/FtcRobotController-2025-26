import nbformat as nbf, re
src = open('../BUILD123D/firefly5.py').read()
chunks = re.split(r'(?m)^# %% (CELL \d+.*)\n', src)[1:]
nb = nbf.v4.new_notebook()
nb.cells.append(nbf.v4.new_markdown_cell("""# Project Firefly v0.5 (FTC 25756) - build123d CAD pipeline for Google Colab
**Runtime > Run all.** Cell 1 checks Python/build123d/OCP/trimesh and runs a smoke test; if anything is incompatible it stops with the exact fix.
The same source (`../BUILD123D/firefly5.py`) was executed end to end here in about 25 minutes per bearing mode on a 2-core Linux machine (this .ipynb itself was not executed; Colab not yet timed). Cell 13 downloads the ZIP.

Switches in cell 2: `MOUNT_MODE`, `BEARING_MODE` ("gobilda" or "printed_roller"), `USE_VENDOR_CAD` (downloads goBILDA STEP files, cached in vendor_cad/).
v0.5 adds: redesigned base, spacer, rotating plate, rails (closed box + REV home-switch pocket), transfer housing (revolved), lofted funnel,
lift cradle/frame, guard and belt enclosure; REV limit switch + colour sensor placed from REV STEP (downloaded from revrobotics.com/content/cad);
lift torque checked from the feed simulation of the real ramp outline. **No check here is physical validation.**"""))
for title, body in zip(chunks[::2], chunks[1::2]):
    nb.cells.append(nbf.v4.new_code_cell(f"# {title}\n" + body.strip()))
nb.metadata["colab"] = {"provenance": []}; nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3"}
nbf.write(nb, '../BUILD123D/Firefly_v0_5.ipynb'); print(len(nb.cells)-1, "code cells")
