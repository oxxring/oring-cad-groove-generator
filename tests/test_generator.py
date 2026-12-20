import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import oring_cad_generator as gen


class TestORingCadGenerator(unittest.TestCase):
    def test_as568_214_lookup_and_gland(self):
        row = gen.lookup_as568("214")
        self.assertAlmostEqual(row["id_mm"], 24.99, places=2)
        self.assertAlmostEqual(row["cs_mm"], 3.53, places=2)
        spec = gen.recommend_gland(row["id_mm"], row["cs_mm"], service="static_radial", polymer="FKM", delta_t_k=100, swell_pct=10)
        self.assertAlmostEqual(spec["gland"]["groove_depth_H_mm"], 2.82, delta=0.05)
        self.assertAlmostEqual(spec["gland"]["groove_width_G_mm"], 4.80, delta=0.05)
        self.assertLess(spec["mechanics"]["hot_swell_fill_pct"], 95.0)

    def test_backup_rings_widen_groove(self):
        s0 = gen.recommend_gland(24.99, 3.53, backup_rings=0)
        s1 = gen.recommend_gland(24.99, 3.53, backup_rings=1)
        s2 = gen.recommend_gland(24.99, 3.53, backup_rings=2)
        self.assertGreater(s1["gland"]["groove_width_G_mm"], s0["gland"]["groove_width_G_mm"])
        self.assertGreater(s2["gland"]["groove_width_G_mm"], s1["gland"]["groove_width_G_mm"])

    def test_dxf_generation_valid_structure(self):
        spec = gen.recommend_gland(24.99, 3.53, backup_rings=1)
        dxf = gen.generate_gland_dxf(spec)
        self.assertIn("SECTION", dxf)
        self.assertIn("ENTITIES", dxf)
        self.assertIn("GROOVE", dxf)
        self.assertIn("ORING", dxf)
        self.assertIn("BACKUP_RING", dxf)
        self.assertTrue(dxf.strip().endswith("EOF"))

    def test_single_backup_dxf_oring_centered_no_overlap(self):
        spec = gen.recommend_gland(24.99, 3.53, backup_rings=1)
        dxf = gen.generate_gland_dxf(spec)
        lines = dxf.splitlines()
        bu_left = spec["gland"]["groove_width_G_mm"] / 2.0 - spec["gland"]["backup_ring_thickness_mm"]
        # Extract ARC centers & radii on ORING layer and confirm rightmost point stays strictly left of backup ring
        max_oring_x = -1e9
        for i, tok in enumerate(lines):
            if tok == "ARC" and i + 2 < len(lines) and lines[i + 2] == "ORING":
                # find group codes 10 (cx) and 40 (r)
                cx = r = None
                for j in range(i + 3, min(i + 20, len(lines) - 1), 2):
                    if lines[j] == "0":
                        break
                    if lines[j] == "10":
                        cx = float(lines[j + 1])
                    elif lines[j] == "40":
                        r = float(lines[j + 1])
                self.assertIsNotNone(cx)
                self.assertIsNotNone(r)
                max_oring_x = max(max_oring_x, cx + r)
        self.assertLess(max_oring_x, bu_left, f"O-ring ({max_oring_x}) overlapped backup ring ({bu_left})")


if __name__ == "__main__":
    unittest.main()
