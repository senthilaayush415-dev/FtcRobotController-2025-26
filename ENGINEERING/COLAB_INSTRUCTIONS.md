# Running Firefly v0.3 in Google Colab
1. colab.research.google.com > File > Upload notebook > Firefly_v0_3.ipynb > Runtime > Run all.
2. Cell 1 prints versions and runs a smoke test. If it stops, it prints the fix: add a cell `!pip install -q build123d==0.14.0 trimesh`, then Runtime > Restart session, then Run all.
3. Total time measured here: 6.3 min (2-core Linux). Colab not yet timed. Cell 13 downloads `firefly-v0.3-<bearing>-<mount>.zip`.
4. Change modes in cell 2: MOUNT_MODE ("adapter" / "cut_platform"), BEARING_MODE ("gobilda" / "printed_roller"), USE_VENDOR_CAD.
5. Onshape: Create > Import the STEP files. Assemblies are in floor coordinates; single parts in the turret frame (z = 0 at the base-plate top, = goBILDA race underside).
