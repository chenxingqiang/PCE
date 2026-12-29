import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from pce.generic_eda import generate_coupons

@unittest.skipUnless(importlib.util.find_spec("gdsfactory") is not None,"optional EDA dependency absent")
class GenericCouponTests(unittest.TestCase):
    def test_export_readback_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            actual=generate_coupons(out)
            self.assertEqual(actual["record_count"],4)
            self.assertEqual(actual["evidence_class"],"generic_pdk_coupon_geometry_not_foundry_ready")
            self.assertEqual(actual,json.loads((out/"manifest.json").read_text()))
            for c in actual["coupons"]:
                self.assertTrue((out/c["gds_file"]).is_file())
                self.assertTrue(all(x>0 for x in c["bbox_um"]))
