# O-Ring Parametric Groove & AutoCAD `.DXF` / `.STEP` CAD Generator

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25460954.svg)](https://doi.org/10.5281/zenodo.25460954)

**Free, zero-dependency, MIT-licensed engineering toolkit** that turns any of the **394 SAE AS568D** dash sizes or custom **ISO 3601** metric O-rings into a **1:1 AutoCAD R12 `.DXF` groove cross-section**, a **FreeCAD parametric 3D solid macro**, and a **coupled thermal-expansion + swell groove-lock check**.

## Four Ways to Use It (Zero Paid CAD License Needed)

1. **Install from PyPI (`pip` or `uvx`)**:
   ```bash
   pip install oxxring-groove-dxf
   oxxring-groove-dxf --dash 214 --service static_radial --backup-rings 1 --polymer FKM --delta-t 100 --swell 10 --out-dxf as568_214_gland.dxf
   ```
   Or zero-install run via `uvx`:
   ```bash
   uvx oxxring-groove-dxf --dash 214 --backup-rings 1 --out-dxf as568_214_gland.dxf
   ```
2. **Offline Browser App (`web/index.html`)** — Live on [`oxxring.github.io/tools/groove-dxf/`](https://oxxring.github.io/tools/groove-dxf/): pick any AS568 size, add 0/1/2 PTFE backup rings, preview the scaled cutaway, and click **Download `.DXF`**.
3. **Python 3 Script (`scripts/oring_cad_generator.py`)**:
   ```bash
   python scripts/oring_cad_generator.py --dash 214 --service static_radial --backup-rings 1 --polymer FKM --delta-t 100 --swell 10 --out-dxf examples/as568_214_gland.dxf
   ```
   *(Pass `--out-step model.step` when `build123d` / OpenCASCADE is installed for direct ISO 10303-21 3D STEP output.)*
4. **FreeCAD Parametric Macro (`freecad/OXXRING_ORing_Gland_Macro.FCMacro`)**: drop into your FreeCAD Macro folder to generate parametric O-ring + cutaway piston gland solids directly inside FreeCAD.

## Companion OXXRING Open Engineering References
- [Interactive Groove & Thermal Fill Calculator](https://oxxring.com/pages/o-ring-groove-design-calculator)
- [AS568 & ISO 3601 Size Guide](https://oxxring.com/pages/size-guide)
- [30-File Verified 3D STEP O-Ring & Cutaway Gland Library](https://github.com/oxxring/as568-iso3601-oring-3d-cad-step-library) (`DOI: 10.5281/zenodo.25460466`)
