import nbformat as nbf, re
src = open('firefly4.py').read()
chunks = re.split(r'(?m)^# %% (CELL \d+.*)\n', src)[1:]
nb = nbf.v4.new_notebook()
nb.cells.append(nbf.v4.new_markdown_cell("""# Project Firefly v0.4 (FTC 25756) - build123d CAD pipeline for Google Colab
**Runtime > Run all.** Cell 1 checks Python/build123d/OCP/trimesh and runs a smoke test; if anything is incompatible it stops with the exact fix.
The same source (`firefly4.py`) was executed end to end here in about 25 minutes per bearing mode on a 2-core Linux machine (this .ipynb itself was not executed; Colab not yet timed). Cell 13 downloads the ZIP.

Switches in cell 2: `MOUNT_MODE`, `BEARING_MODE` ("gobilda" or "printed_roller"), `USE_VENDOR_CAD` (downloads goBILDA STEP files, cached in vendor_cad/).
v0.4 adds: triangulated side plates (FEA-tuned), consistent gate linkage with crank and servo bracket, lift sync shaft and slot hard stops,
hardware registry (vendor STEP for every placed fastener; the BOM is counted from it), belt path, contact classification, piece-tolerance study,
torque profile, and verification categories. **No check here is physical validation.**"""))
for title, body in zip(chunks[::2], chunks[1::2]):
    nb.cells.append(nbf.v4.new_code_cell(f"# {title}\n" + body.strip()))
nb.metadata["colab"] = {"provenance": []}; nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3"}
nbf.write(nb, 'Firefly_v0_4.ipynb'); print(len(nb.cells)-1, "code cells")
