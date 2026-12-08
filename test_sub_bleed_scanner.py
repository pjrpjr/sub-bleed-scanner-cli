#!/usr/bin/env python3
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

from sub_bleed_scanner import SAMPLE_CSV, format_report, main, scan_csv_text


class TestSubBleedScannerCli(unittest.TestCase):
    def test_scan_detects_recurring_and_hikes(self) -> None:
        res = scan_csv_text(SAMPLE_CSV)
        self.assertEqual(res["subscriptions_found"], 4)
        self.assertEqual(res["price_hikes_detected"], 2)
        self.assertGreater(res["annual_bleed_usd"], 1500.0)
        rep = format_report(res)
        self.assertIn("PRICE HIKE", rep)
        self.assertIn("https://zerobox.fastmesh.dev/app/sub-bleed-killer", rep)
        self.assertNotIn("?ref=", rep)

    def test_chase_credit_card_csv_with_year_rollover_and_quoted_commas(self) -> None:
        chase_csv = """Transaction Date,Post Date,Description,Category,Type,Amount,Memo
12/04/2025,12/05/2025,"NETFLIX, INC. *8812",Entertainment,Sale,-15.49,
01/04/2026,01/05/2026,"NETFLIX, INC. *8812",Entertainment,Sale,-22.99,
12/15/2025,12/16/2025,"EQUINOX FITNESS, LLC",Health & Wellness,Sale,"-1,250.00",
01/15/2026,01/16/2026,"EQUINOX FITNESS, LLC",Health & Wellness,Sale,"-1,250.00",
12/20/2025,12/20/2025,"Payment Thank You - Web",,Payment,1500.00,
01/20/2026,01/20/2026,"Payment Thank You - Web",,Payment,1500.00,
"""
        res = scan_csv_text(chase_csv)
        self.assertEqual(res["subscriptions_found"], 2)
        self.assertEqual(res["price_hikes_detected"], 1)
        by_name = {s["merchant"]: s for s in res["subscriptions"]}
        self.assertIn("EQUINOX FITNESS LLC", by_name)
        self.assertEqual(by_name["EQUINOX FITNESS LLC"]["monthly_usd"], 1250.0)
        self.assertIn("NETFLIX INC.", by_name)
        self.assertTrue(by_name["NETFLIX INC."]["price_hiked"])
        self.assertEqual(by_name["NETFLIX INC."]["first_usd"], 15.49)
        self.assertEqual(by_name["NETFLIX INC."]["monthly_usd"], 22.99)

    def test_chase_checking_csv(self) -> None:
        chase_chk = """Details,Posting Date,Description,Amount,Type,Balance,Check or Slip #
DEBIT,06/04/2026,"SPOTIFY USA, INC.",-11.99,ACH_DEBIT,4988.01,
DEBIT,07/04/2026,"SPOTIFY USA, INC.",-11.99,ACH_DEBIT,4976.02,
CREDIT,06/15/2026,"PAYROLL DEPOSIT",3000.00,ACH_CREDIT,7988.01,
CREDIT,07/15/2026,"PAYROLL DEPOSIT",3000.00,ACH_CREDIT,10976.02,
"""
        res = scan_csv_text(chase_chk)
        self.assertEqual(res["subscriptions_found"], 1)
        self.assertEqual(res["subscriptions"][0]["merchant"], "SPOTIFY USA INC.")
        self.assertEqual(res["subscriptions"][0]["monthly_usd"], 11.99)

    def test_amex_csv_positive_charges_and_quoted_commas(self) -> None:
        amex_csv = """\ufeffDate,Description,Card Member,Account #,Amount
06/04/2026,"HULU, LLC",JANE DOE,-12345,17.99
07/04/2026,"HULU, LLC",JANE DOE,-12345,19.99
06/10/2026,"CONCIERGE CLUB, NYC",JANE DOE,-12345,"1,100.00"
07/10/2026,"CONCIERGE CLUB, NYC",JANE DOE,-12345,"1,100.00"
06/25/2026,"AUTOPAY PAYMENT - THANK YOU",JANE DOE,-12345,"-1,500.00"
07/25/2026,"AUTOPAY PAYMENT - THANK YOU",JANE DOE,-12345,"-1,500.00"
"""
        res = scan_csv_text(amex_csv)
        self.assertEqual(res["subscriptions_found"], 2)
        self.assertEqual(res["price_hikes_detected"], 1)
        self.assertAlmostEqual(res["monthly_bleed_usd"], 1119.99, places=2)

    def test_bofa_checking_preamble_and_credit_card(self) -> None:
        bofa_chk = """Description,,Summary Amt.
Beginning balance as of 06/01/2026,,"5,000.00"
Total credits,,"3,000.00"
Total debits,,"-1,200.00"
Ending balance as of 06/30/2026,,"6,800.00"

Date,Description,Amount,Running Bal.
06/01/2026,Beginning balance as of 06/01/2026,,"5,000.00"
06/04/2026,"NYTIMES, DIGITAL SUB","-17.00","4,983.00"
07/04/2026,"NYTIMES, DIGITAL SUB","-25.00","4,958.00"
06/15/2026,"EMPLOYER DIRECT DEP","2,500.00","7,483.00"
07/15/2026,"EMPLOYER DIRECT DEP","2,500.00","9,958.00"
"""
        res_chk = scan_csv_text(bofa_chk)
        self.assertEqual(res_chk["subscriptions_found"], 1)
        self.assertEqual(res_chk["price_hikes_detected"], 1)
        self.assertEqual(res_chk["subscriptions"][0]["monthly_usd"], 25.0)

        bofa_cc = """Posted Date,Reference Number,Payee,Address,Amount
06/04/2026,11111111111111111,"NETFLIX.COM, LOS GATOS","LOS GATOS CA",-15.49
07/04/2026,22222222222222222,"NETFLIX.COM, LOS GATOS","LOS GATOS CA",-22.99
"""
        res_cc = scan_csv_text(bofa_cc)
        self.assertEqual(res_cc["subscriptions_found"], 1)
        self.assertEqual(res_cc["price_hikes_detected"], 1)

    def test_capital_one_split_debit_credit_csv(self) -> None:
        cap1_csv = """Transaction Date,Posted Date,Card No.,Description,Category,Debit,Credit
2026-06-04,2026-06-05,4321,"ADOBE *CREATIVE CLOUD",Merchandise,59.99,
2026-07-04,2026-07-05,4321,"ADOBE *CREATIVE CLOUD",Merchandise,69.99,
2026-06-20,2026-06-20,4321,"CAPITAL ONE AUTOPAY PYMT",Payment/Credit,,500.00
2026-07-20,2026-07-20,4321,"CAPITAL ONE AUTOPAY PYMT",Payment/Credit,,500.00
"""
        res = scan_csv_text(cap1_csv)
        self.assertEqual(res["subscriptions_found"], 1)
        self.assertEqual(res["price_hikes_detected"], 1)
        self.assertEqual(res["subscriptions"][0]["merchant"], "ADOBE CREATIVE CLOUD")
        self.assertEqual(res["subscriptions"][0]["monthly_usd"], 69.99)

    def test_apple_card_csv(self) -> None:
        apple_csv = """Transaction Date,Clearing Date,Description,Merchant,Category,Type,Amount (USD),Purchased By
06/04/2026,06/05/2026,"APPLE.COM/BILL ONE APPLE PARK WAY","Apple Services",Other,Purchase,14.99,Jane Doe
07/04/2026,07/05/2026,"APPLE.COM/BILL ONE APPLE PARK WAY","Apple Services",Other,Purchase,19.99,Jane Doe
06/28/2026,06/28/2026,"ACH DEPOSIT INTERNET TRANSFER","ACH Deposit",Payment,Payment,-500.00,Jane Doe
07/28/2026,07/28/2026,"ACH DEPOSIT INTERNET TRANSFER","ACH Deposit",Payment,Payment,-500.00,Jane Doe
"""
        res = scan_csv_text(apple_csv)
        self.assertEqual(res["subscriptions_found"], 1)
        self.assertEqual(res["price_hikes_detected"], 1)
        self.assertEqual(res["subscriptions"][0]["merchant"], "APPLE SERVICES")
        self.assertEqual(res["subscriptions"][0]["monthly_usd"], 19.99)

    def test_cli_sample_json_and_node_wrapper(self) -> None:
        buf = io.StringIO()
        with patch("sys.stdout", buf):
            rc = main(["--sample", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["subscriptions_found"], 4)
        self.assertEqual(payload["statutory_refund_kit_url"], "https://zerobox.fastmesh.dev/app/sub-bleed-killer")
        self.assertNotIn("?ref=", buf.getvalue())

        node = shutil.which("node")
        if node:
            wrapper = Path(__file__).resolve().parent / "bin" / "sub-bleed.mjs"
            proc = subprocess.run([node, str(wrapper), "--help"], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("sub-bleed", proc.stdout)
            self.assertIn("--sample", proc.stdout)


if __name__ == "__main__":
    unittest.main()
