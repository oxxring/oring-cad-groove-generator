#!/usr/bin/env python3
"""OXXRING Parametric O-Ring & Hydraulic Gland CAD/DXF/STEP Generator (MIT License).

Zero-dependency Python 3 library & CLI:
  - Looks up all 394 SAE AS568D dash sizes or custom ISO 3601 metric ID x CS
  - Computes ISO 3601-2 radial/axial groove depth H, width G (with 0/1/2 PTFE backup rings),
    corner radius R1, installation stretch %, squeeze %, and coupled multiplicative hot+swell groove fill %
  - Exports real AutoCAD R12 .DXF 2D groove cross-sections (opens in SolidWorks, AutoCAD, Fusion, FreeCAD, LibreCAD)
  - Optionally exports 3D ISO 10303-21 .STEP via OpenCASCADE/build123d when --export-step is supplied

Reference: https://oxxring.com/pages/o-ring-groove-design-calculator
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Linear thermal expansion coefficients (1/K) — conservative engineering screening values (aligned with SAE/Parker ORD 5700)
ALPHA_K = {
    "NBR": 1.12e-4,
    "HNBR": 1.15e-4,
    "EPDM": 1.6e-4,
    "FKM": 1.8e-4,
    "VMQ": 2.5e-4,
    "FFKM": 2.4e-4,
}

# Standard ISO 3601-2 / AS568 static radial groove ratios by cross-section band
def recommend_gland(
    id_mm: float,
    cs_mm: float,
    service: str = "static_radial",
    backup_rings: int = 0,
    polymer: str = "FKM",
    delta_t_k: float = 0.0,
    swell_pct: float = 0.0,
    radial_clearance_mm: float = 0.05,
) -> dict[str, Any]:
    if id_mm <= 0 or cs_mm <= 0:
        raise ValueError("id_mm and cs_mm must be positive")
    if backup_rings not in (0, 1, 2):
        raise ValueError("backup_rings must be 0, 1, or 2")
    poly = polymer.upper()
    if poly not in ALPHA_K:
        raise ValueError(f"Unsupported polymer {polymer!r}; choose from {sorted(ALPHA_K)}")

    # Target nominal squeeze based on service
    squeeze_target = {"static_radial": 0.20, "dynamic_radial": 0.14, "axial_face": 0.24}.get(service)
    if squeeze_target is None:
        raise ValueError("service must be static_radial, dynamic_radial, or axial_face")

    # Groove depth H (radial or axial)
    h_mm = round(cs_mm * (1.0 - squeeze_target), 2)
    # Standard groove width G without backup rings (~1.36x CS for safe thermal+swell margin, matching 4.80 mm for CS=3.53)
    base_g_mm = round(cs_mm * 1.36, 2)
    # Typical contoured PTFE anti-extrusion backup ring thickness scales with cross-section
    bu_t = round(max(1.15, min(2.60, cs_mm * 0.42)), 2)
    g_mm = round(base_g_mm + backup_rings * (bu_t + 0.10), 2)
    r1_mm = round(max(0.20, min(0.80, cs_mm * 0.12)), 2)

    # Piston groove floor diameter dg (approx 2% nominal ID stretch for static piston)
    stretch_frac = 0.02 if service != "axial_face" else 0.0
    dg_mm = round(id_mm * (1.0 + stretch_frac), 2)
    bore_id_mm = round(dg_mm + 2.0 * h_mm, 2)
    piston_od_mm = round(bore_id_mm - 2.0 * radial_clearance_mm, 2)

    # Effective stretched CS (volume-conserving approximation d2_eff = d2 / sqrt(1 + eps))
    cs_eff = cs_mm / math.sqrt(1.0 + stretch_frac)
    actual_squeeze_pct = (cs_eff - h_mm) / cs_eff * 100.0

    # Stretched cross-section area (volume-conserving A_str = A_nom / (1 + eps)) & coupled multiplicative thermal + swell fill
    area_ring_nom = math.pi * (cs_mm / 2.0) ** 2
    area_ring = area_ring_nom / (1.0 + stretch_frac)
    eff_g_elastomer = g_mm - backup_rings * bu_t
    area_groove = h_mm * eff_g_elastomer - (4.0 - math.pi) * (r1_mm ** 2)
    f0_pct = (area_ring / area_groove) * 100.0

    thermal_dv = 3.0 * ALPHA_K[poly] * max(0.0, delta_t_k)
    f_hot_swell_pct = f0_pct * (1.0 + thermal_dv) * (1.0 + max(0.0, swell_pct) / 100.0)

    # Volume-conserving compressed stadium width at ambient
    comp_w_mm = (area_ring + (h_mm ** 2) * (1.0 - math.pi / 4.0)) / h_mm
    axial_margin_per_side_mm = (eff_g_elastomer - comp_w_mm) / 2.0

    limit_pct = 85.0 if service != "dynamic_radial" else 80.0
    if f_hot_swell_pct >= 100.0:
        status = "GROOVE_LOCK_RISK"
    elif f_hot_swell_pct > limit_pct:
        status = "TIGHT_MARGIN_VERIFY_TOLERANCES"
    else:
        status = "PASS"

    return {
        "inputs": {
            "id_mm": round(id_mm, 3),
            "cs_mm": round(cs_mm, 3),
            "od_mm": round(id_mm + 2.0 * cs_mm, 3),
            "service": service,
            "backup_rings": backup_rings,
            "polymer": poly,
            "delta_t_k": delta_t_k,
            "swell_pct": swell_pct,
            "radial_clearance_mm": radial_clearance_mm,
        },
        "gland": {
            "groove_depth_H_mm": h_mm,
            "groove_width_G_mm": g_mm,
            "backup_ring_thickness_mm": bu_t if backup_rings else 0.0,
            "corner_radius_R1_mm": r1_mm,
            "groove_floor_dia_dg_mm": dg_mm,
            "piston_od_mm": piston_od_mm,
            "bore_id_mm": bore_id_mm,
        },
        "mechanics": {
            "installation_stretch_pct": round(stretch_frac * 100.0, 2),
            "effective_cs_mm": round(cs_eff, 3),
            "radial_squeeze_pct": round(actual_squeeze_pct, 1),
            "ambient_fill_pct": round(f0_pct, 1),
            "thermal_dv_pct": round(thermal_dv * 100.0, 2),
            "hot_swell_fill_pct": round(f_hot_swell_pct, 1),
            "compressed_oring_width_mm": round(comp_w_mm, 3),
            "ambient_axial_margin_per_side_mm": round(axial_margin_per_side_mm, 3),
            "status": status,
        },
    }


def lookup_as568(dash: str) -> dict[str, Any]:
    clean = dash.upper().replace("AS568-", "").replace("-", "").zfill(3)
    data = json.loads((DATA_DIR / "as568_dimensions_si.json").read_text(encoding="utf-8"))
    for row in data["rows"]:
        if str(row["dash"]).zfill(3) == clean:
            return row
    raise KeyError(f"AS568 dash {dash!r} not found in 394-size table")


def generate_gland_dxf(spec: dict[str, Any]) -> str:
    """Generate a clean, standards-compliant AutoCAD R12 ASCII .DXF 2D cutaway piston gland cross-section."""
    g = spec["gland"]
    m = spec["mechanics"]
    H = g["groove_depth_H_mm"]
    G = g["groove_width_G_mm"]
    clr = spec["inputs"]["radial_clearance_mm"]
    r_floor = g["groove_floor_dia_dg_mm"] / 2.0
    r_piston = g["piston_od_mm"] / 2.0
    r_bore = g["bore_id_mm"] / 2.0
    w_ring = m["compressed_oring_width_mm"]
    half_g = G / 2.0
    land = max(4.0, G * 0.9)

    entities: list[str] = []

    def add_line(layer: str, x1: float, y1: float, x2: float, y2: float) -> None:
        entities.append(
            f"0\nLINE\n8\n{layer}\n10\n{x1:.4f}\n20\n{y1:.4f}\n30\n0.0\n11\n{x2:.4f}\n21\n{y2:.4f}\n31\n0.0"
        )

    def add_arc(layer: str, cx: float, cy: float, r: float, a1: float, a2: float) -> None:
        entities.append(
            f"0\nARC\n8\n{layer}\n10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n40\n{r:.4f}\n50\n{a1:.2f}\n51\n{a2:.2f}"
        )

    # Piston outer land + rectangular groove profile (X = axial Z, Y = radial R)
    add_line("GROOVE", -half_g - land, r_piston, -half_g, r_piston)
    add_line("GROOVE", -half_g, r_piston, -half_g, r_floor)
    add_line("GROOVE", -half_g, r_floor, half_g, r_floor)
    add_line("GROOVE", half_g, r_floor, half_g, r_piston)
    add_line("GROOVE", half_g, r_piston, half_g + land, r_piston)

    # Bore wall (clearance = clr above piston OD)
    add_line("BORE", -half_g - land, r_bore, half_g + land, r_bore)

    # Axis centerline
    add_line("CENTERLINE", -half_g - land, 0.0, half_g + land, 0.0)

    # Compressed stadium O-ring profile centered inside the available elastomer pocket (avoids overlap with 1 backup ring)
    bu_n = spec["inputs"]["backup_rings"]
    bu_t = g["backup_ring_thickness_mm"]
    ring_cx = (-bu_t / 2.0) if (bu_n == 1 and bu_t > 0) else 0.0
    r_rad = H / 2.0
    cy = r_floor + r_rad
    flat_half = max(0.05, (w_ring - H) / 2.0)
    add_line("ORING", ring_cx - flat_half, r_floor, ring_cx + flat_half, r_floor)
    add_line("ORING", ring_cx - flat_half, r_bore, ring_cx + flat_half, r_bore)
    add_arc("ORING", ring_cx - flat_half, cy, r_rad, 90.0, 270.0)
    add_arc("ORING", ring_cx + flat_half, cy, r_rad, 270.0, 90.0)

    # Optional PTFE backup ring rectangles
    if bu_n >= 1 and bu_t > 0:
        bx1, bx2 = half_g - bu_t, half_g
        add_line("BACKUP_RING", bx1, r_floor, bx2, r_floor)
        add_line("BACKUP_RING", bx2, r_floor, bx2, r_bore)
        add_line("BACKUP_RING", bx2, r_bore, bx1, r_bore)
        add_line("BACKUP_RING", bx1, r_bore, bx1, r_floor)
    if bu_n == 2 and bu_t > 0:
        bx1, bx2 = -half_g, -half_g + bu_t
        add_line("BACKUP_RING", bx1, r_floor, bx2, r_floor)
        add_line("BACKUP_RING", bx2, r_floor, bx2, r_bore)
        add_line("BACKUP_RING", bx2, r_bore, bx1, r_bore)
        add_line("BACKUP_RING", bx1, r_bore, bx1, r_floor)

    body = "\n".join(entities)
    return (
        "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n"
        f"0\nSECTION\n2\nENTITIES\n{body}\n0\nENDSEC\n0\nEOF\n"
    )


def export_step_if_available(spec: dict[str, Any], out_step: Path) -> bool:
    try:
        from build123d import BuildPart, Torus, export_step
    except ImportError:
        return False
    id_mm = spec["inputs"]["id_mm"]
    cs_mm = spec["inputs"]["cs_mm"]
    with BuildPart() as bp:
        Torus(major_radius=(id_mm + cs_mm) / 2.0, minor_radius=cs_mm / 2.0)
    export_step(bp.part, str(out_step))
    return out_step.exists() and out_step.stat().st_size > 500


def main() -> int:
    ap = argparse.ArgumentParser(description="OXXRING Parametric O-Ring & Hydraulic Gland DXF/STEP Generator")
    ap.add_argument("--dash", help="SAE AS568D dash number (e.g. 214, AS568-114)")
    ap.add_argument("--id", type=float, dest="id_mm", help="Custom inside diameter (mm)")
    ap.add_argument("--cs", type=float, dest="cs_mm", help="Custom cross-section (mm)")
    ap.add_argument("--service", default="static_radial", choices=["static_radial", "dynamic_radial", "axial_face"])
    ap.add_argument("--backup-rings", type=int, default=0, choices=[0, 1, 2])
    ap.add_argument("--polymer", default="FKM", choices=sorted(ALPHA_K))
    ap.add_argument("--delta-t", type=float, default=0.0, help="Operating temperature rise delta-T (K)")
    ap.add_argument("--swell", type=float, default=0.0, help="Expected volumetric fluid swell (%)")
    ap.add_argument("--out-dxf", help="Output .DXF file path for 2D groove cross-section")
    ap.add_argument("--out-step", help="Optional output .STEP file path (requires build123d)")
    args = ap.parse_args()

    label = "CUSTOM"
    if args.dash:
        row = lookup_as568(args.dash)
        id_mm, cs_mm, label = row["id_mm"], row["cs_mm"], row["designation"]
    elif args.id_mm and args.cs_mm:
        id_mm, cs_mm = args.id_mm, args.cs_mm
        label = f"ISO_{id_mm:.2f}x{cs_mm:.2f}"
    else:
        ap.error("Specify --dash <AS568> OR both --id and --cs")

    spec = recommend_gland(
        id_mm=id_mm, cs_mm=cs_mm, service=args.service, backup_rings=args.backup_rings,
        polymer=args.polymer, delta_t_k=args.delta_t, swell_pct=args.swell,
    )
    spec["designation"] = label

    if args.out_dxf:
        p = Path(args.out_dxf)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(generate_gland_dxf(spec), encoding="ascii")
        spec["exported_dxf"] = str(p)

    if args.out_step:
        p = Path(args.out_step)
        p.parent.mkdir(parents=True, exist_ok=True)
        spec["exported_step_ok"] = export_step_if_available(spec, p)

    print(json.dumps(spec, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
