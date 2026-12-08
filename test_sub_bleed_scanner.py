#!/usr/bin/env python3
import unittest
from sub_bleed_scanner import SAMPLE_CSV, format_report, scan_csv_text


class TestSubBleedScannerCli(unittest.TestCase):
    def test_scan_detects_recurring_and_hikes(self) -> None:
        res = scan_csv_text(SAMPLE_CSV)
        self.assertEqual(res["subscriptions_found"], 4)
        self.assertEqual(res["price_hikes_detected"], 2)
        self.assertGreater(res["annual_bleed_usd"], 1500.0)
        rep = format_report(res)
        self.assertIn("PRICE HIKE", rep)
        self.assertIn("zerobox.fastmesh.dev/app/sub-bleed-killer", rep)


if __name__ == "__main__":
    unittest.main()
