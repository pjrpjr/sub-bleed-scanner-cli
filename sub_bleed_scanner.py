#!/usr/bin/env python3
"""Sub-Bleed Scanner CLI — 100% Local Bank/Card CSV Subscription Bleed & Quiet Price-Hike Detector.

Pure consumer personal-finance CLI (zero network calls, zero uploads, Python 3.10+ stdlib).
Need 1-click FTC ROSCA / CFPB Reg E / California ARL / EU 2011/83/EU cancellation & refund demand
letters dispatched via email or exported as formal PDF/EML?
  https://zerobox.fastmesh.dev/app/sub-bleed-killer?ref=gh_sub_cli
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import re
import json
from typing import Any, Dict, List, Optional

WEB_APP_URL = "https://zerobox.fastmesh.dev/app/sub-bleed-killer?ref=gh_sub_cli"

SAMPLE_CSV = """Date,Description,Amount
2026-06-04,NETFLIX.COM*8812,-15.49
2026-07-04,NETFLIX.COM*8812,-15.49
2026-08-04,NETFLIX.COM*8812,-22.99
2026-09-04,NETFLIX.COM*8812,-22.99
2026-06-07,PLANET FITNESS CLUB 0412,-24.99
2026-07-07,PLANET FITNESS CLUB 0412,-24.99
2026-08-07,PLANET FITNESS CLUB 0412,-24.99
2026-09-07,PLANET FITNESS CLUB 0412,-24.99
2026-06-15,ADOBE CREATIVE CLOUD INDIV,-59.99
2026-07-15,ADOBE CREATIVE CLOUD INDIV,-59.99
2026-08-15,ADOBE CREATIVE CLOUD INDIV,-59.99
2026-09-15,ADOBE CREATIVE CLOUD INDIV,-59.99
2026-06-19,NYTIMES DIGITAL SUB,-17.00
2026-07-19,NYTIMES DIGITAL SUB,-25.00
2026-08-19,NYTIMES DIGITAL SUB,-25.00
2026-09-19,NYTIMES DIGITAL SUB,-25.00
"""


def normalize_merchant(raw: str) -> str:
    txt = str(raw or "").upper()
    txt = re.sub(r"\*[0-9A-Z]+", "", txt)
    txt = re.sub(r"\b\d{3,}\b", "", txt)
    txt = re.sub(r"[^A-Z0-9 ./+-]", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()[:36]


def scan_csv_text(csv_text: str, *, comp_apy: float = 0.04) -> Dict[str, Any]:
    """Detect recurring charges (>= 2 occurrences) & silent price hikes (>5%) completely locally."""
    reader = csv.reader(csv_text.splitlines())
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for row in reader:
        if len(row) < 3:
            continue
        dt = row[0].strip()
        if dt.lower().startswith("date"):
            continue
        desc = normalize_merchant(row[1])
        raw_amt = row[-1].replace("$", "").replace(",", "").strip()
        try:
            amt = abs(float(raw_amt))
        except ValueError:
            continue
        if not desc or amt <= 0:
            continue
        grouped.setdefault(desc, []).append({"date": dt, "amount": amt})

    subs: List[Dict[str, Any]] = []
    for merchant, items in grouped.items():
        if len(items) < 2:
            continue
        items.sort(key=lambda x: x["date"])
        first_amt = items[0]["amount"]
        latest_amt = items[-1]["amount"]
        total = round(sum(x["amount"] for x in items), 2)
        annual = round(latest_amt * 12.0, 2)
        hiked = latest_amt > first_amt * 1.05
        subs.append({
            "merchant": merchant,
            "charges_count": len(items),
            "first_usd": round(first_amt, 2),
            "monthly_usd": round(latest_amt, 2),
            "annual_usd": annual,
            "total_charged_usd": total,
            "last_date": items[-1]["date"],
            "price_hiked": hiked,
        })

    subs.sort(key=lambda s: s["annual_usd"], reverse=True)
    monthly_bleed = round(sum(s["monthly_usd"] for s in subs), 2)
    annual_bleed = round(monthly_bleed * 12.0, 2)
    rate = max(0.001, float(comp_apy))
    five_yr = round(annual_bleed * (((1.0 + rate) ** 5 - 1.0) / rate), 2)

    return {
        "subscriptions_found": len(subs),
        "monthly_bleed_usd": monthly_bleed,
        "annual_bleed_usd": annual_bleed,
        "five_year_compounded_usd": five_yr,
        "price_hikes_detected": sum(1 for s in subs if s["price_hiked"]),
        "subscriptions": subs,
        "statutory_refund_kit_url": WEB_APP_URL,
    }


def format_report(res: Dict[str, Any]) -> str:
    lines = [
        f"Recurring Subscriptions Found : {res['subscriptions_found']}",
        f"Monthly Subscription Bleed    : ${res['monthly_bleed_usd']:,.2f}/mo",
        f"Annual Subscription Bleed     : ${res['annual_bleed_usd']:,.2f}/yr",
        f"5-Year Compounded Waste (4%)  : ${res['five_year_compounded_usd']:,.2f}",
        f"Silent Price Hikes Flagged    : {res['price_hikes_detected']}",
        "",
        f"{'Merchant':<34} {'Monthly':>9} {'Annual':>10} {'Total':>10}  Flag",
        "-" * 78,
    ]
    for s in res["subscriptions"]:
        flag = "PRICE HIKE" if s["price_hiked"] else "Recurring"
        lines.append(
            f"{s['merchant'][:33]:<34} ${s['monthly_usd']:>8.2f} ${s['annual_usd']:>9.2f} ${s['total_charged_usd']:>9.2f}  {flag}"
        )
    lines.append("")
    lines.append("Generate & dispatch FTC ROSCA / CFPB Reg E / EU 2011/83/EU refund demand letters (PDF/EML/Live Email):")
    lines.append(f"  -> {WEB_APP_URL}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="100% local privacy-first bank CSV subscription bleed & price-hike scanner.")
    ap.add_argument("csv_file", nargs="?", help="Path to bank/card CSV statement (Date,Description,Amount)")
    ap.add_argument("--sample", action="store_true", help="Run on built-in 4-month sample bank statement")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args(argv)

    if args.sample or not args.csv_file:
        text = SAMPLE_CSV
    else:
        text = Path(args.csv_file).read_text(encoding="utf-8", errors="replace")

    res = scan_csv_text(text)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_report(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
