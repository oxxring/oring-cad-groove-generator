"""OXXRING Parametric O-Ring & Hydraulic Gland AutoCAD .DXF Generator (MIT License)."""
__version__ = "1.0.0"

from .generator import (
    ALPHA_K,
    export_step_if_available,
    generate_gland_dxf,
    lookup_as568,
    recommend_gland,
)

__all__ = [
    "__version__",
    "ALPHA_K",
    "lookup_as568",
    "recommend_gland",
    "generate_gland_dxf",
    "export_step_if_available",
]
