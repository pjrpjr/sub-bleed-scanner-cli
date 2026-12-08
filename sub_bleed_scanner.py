#!/usr/bin/env python3
"""Sub-Bleed Scanner CLI — 100% Local Bank/Card CSV Subscription Bleed & Quiet Price-Hike Detector.

Free open-source consumer personal-finance CLI (zero network calls, zero uploads, Python 3.10+ stdlib).
Header-aware CSV support for Chase, Amex, Bank of America, Capital One, Apple Card, and standard bank CSVs.

Optional companion browser app for FTC ROSCA / CFPB Reg E / California ARL / EU 2011/83/EU
cancellation & refund demand letters:
  https://zerobox.fastmesh.dev/app/sub-bleed-killer
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import io
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

__version__ = "1.1.0"

WEB_APP_URL = "https://zerobox.fastmesh.dev/app/sub-bleed-killer"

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

_DATE_HEADERS = (
    "transaction date",
    "trans. date",
    "trans date",
    "date",
    "posted date",
    "posting date",
    "post date",
    "clearing date",
)
_MERCHANT_HEADERS = (
    "merchant",
    "merchant name",
)
_DESC_HEADERS = (
    "payee",
    "description",
    "appears on your statement as",
    "name",
    "memo",
)
_AMOUNT_HEADERS = (
    "amount (usd)",
    "amount usd",
    "transaction amount",
    "amount",
    "amt",
)
_DEBIT_HEADERS = ("debit", "debits", "withdrawal", "withdrawals", "outflow")
_CREDIT_HEADERS = ("credit", "credits", "deposit", "deposits", "inflow")
_TYPE_HEADERS = ("type", "transaction type", "details", "category")

_SKIP_TYPES = frozenset({
    "payment",
    "payment/credit",
    "credit",
    "ach_credit",
    "ach credit",
    "refund",
    "return",
    "adjustment",
    "deposit",
    "ach deposit",
    "direct deposit",
    "transfer",
    "interest",
    "fee reversal",
    "dslip",
})

_SKIP_MERCHANT_PREFIXES = (
    "BEGINNING BALANCE",
    "ENDING BALANCE",
    "PAYMENT THANK YOU",
    "AUTOPAY PAYMENT",
    "ONLINE PAYMENT",
    "ACH DEPOSIT",
    "CAPITAL ONE AUTOPAY",
    "AUTOMATIC PAYMENT",
    "MOBILE PAYMENT",
)

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%m/%d/%y",
    "%Y/%m/%d",
    "%b %d, %Y",
    "%d-%b-%Y",
    "%d/%m/%Y",
)


def normalize_merchant(raw: str) -> str:
    txt = str(raw or "").strip().strip('"').strip("'").upper()
    txt = txt.replace(",", " ")
    txt = re.sub(r"\*[0-9A-Z]*\d[0-9A-Z]*", "", txt)
    txt = re.sub(r"\b\d{3,}\b", "", txt)
    txt = re.sub(r"[^A-Z0-9 ./+-]", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()[:36]


def _clean_header(cell: str) -> str:
    return re.sub(r"\s+", " ", str(cell or "").lstrip("\ufeff").strip().lower())


def _parse_amount(raw: str) -> Optional[float]:
    s = str(raw or "").strip().strip('"').strip("'")
    if not s:
        return None
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1].strip()
    if s.endswith("-"):
        negative = True
        s = s[:-1].strip()
    s = re.sub(r"\b(?:USD|EUR|GBP|CAD|AUD)\b", "", s, flags=re.IGNORECASE)
    s = s.replace("$", "").replace("€", "").replace("£", "").replace(",", "").replace(" ", "")
    if not s:
        return None
    try:
        val = float(s)
    except ValueError:
        return None
    if negative and val > 0:
        val = -val
    return val


def _parse_date_key(dt_str: str) -> str:
    s = str(dt_str or "").strip().strip('"')
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return s


def _find_first(header_map: Dict[str, int], candidates: Tuple[str, ...]) -> Optional[int]:
    for name in candidates:
        if name in header_map:
            return header_map[name]
    return None


def _detect_header(rows: List[List[str]]) -> Optional[Dict[str, Any]]:
    """Detect header row & column schema across Chase, Amex, BofA, Capital One, Apple Card, and generic CSVs."""
    scanned = 0
    for row_idx, row in enumerate(rows):
        if not any(c.strip() for c in row):
            continue
        scanned += 1
        if scanned > 30:
            break
        cleaned = [_clean_header(c) for c in row]
        header_map: Dict[str, int] = {}
        for idx, col in enumerate(cleaned):
            if col and col not in header_map:
                header_map[col] = idx

        date_idx = _find_first(header_map, _DATE_HEADERS)
        merchant_idx = _find_first(header_map, _MERCHANT_HEADERS)
        desc_idx = _find_first(header_map, _DESC_HEADERS)
        amount_idx = _find_first(header_map, _AMOUNT_HEADERS)
        debit_idx = _find_first(header_map, _DEBIT_HEADERS)
        credit_idx = _find_first(header_map, _CREDIT_HEADERS)

        has_label = merchant_idx is not None or desc_idx is not None
        has_money = amount_idx is not None or debit_idx is not None
        if date_idx is None or not has_label or not has_money:
            continue

        type_indices = [header_map[k] for k in _TYPE_HEADERS if k in header_map]
        keys = set(header_map.keys())

        if debit_idx is not None:
            sign_mode = "split_debit"
        elif {"amount (usd)", "clearing date", "purchased by"} & keys:
            sign_mode = "positive_charges"
        elif {"card member", "appears on your statement as", "account #"} & keys:
            sign_mode = "positive_charges"
        elif (
            "running bal." in keys
            or "balance" in keys
            or ("posted date" in keys and "payee" in keys)
            or ("post date" in keys and "amount" in keys)
            or ("posting date" in keys and "amount" in keys)
        ):
            sign_mode = "negative_charges"
        else:
            sign_mode = "auto"

        return {
            "header_row_idx": row_idx,
            "date_idx": date_idx,
            "merchant_idx": merchant_idx,
            "desc_idx": desc_idx,
            "amount_idx": amount_idx,
            "debit_idx": debit_idx,
            "credit_idx": credit_idx,
            "type_indices": type_indices,
            "sign_mode": sign_mode,
        }
    return None


def _cell(row: List[str], idx: Optional[int]) -> str:
    if idx is None or idx < 0 or idx >= len(row):
        return ""
    return row[idx].strip()


def _is_non_charge_row(merchant: str, type_values: List[str]) -> bool:
    for tv in type_values:
        if tv.strip().lower() in _SKIP_TYPES:
            return True
    for prefix in _SKIP_MERCHANT_PREFIXES:
        if merchant.startswith(prefix):
            return True
    return False


def scan_csv_text(csv_text: str, *, comp_apy: float = 0.04) -> Dict[str, Any]:
    """Detect recurring charges (>= 2 occurrences) & silent price hikes (>5%) completely locally."""
    text = str(csv_text or "").lstrip("\ufeff")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    schema = _detect_header(rows)

    parsed_rows: List[Dict[str, Any]] = []
    if schema is not None:
        data_rows = rows[schema["header_row_idx"] + 1 :]
        sign_mode = schema["sign_mode"]
        for row in data_rows:
            if not any(c.strip() for c in row):
                continue
            dt = _cell(row, schema["date_idx"])
            if not dt or dt.lower().startswith("date"):
                continue
            raw_merchant = _cell(row, schema["merchant_idx"]) or _cell(row, schema["desc_idx"])
            desc = normalize_merchant(raw_merchant)
            if not desc:
                continue
            type_vals = [_cell(row, i) for i in schema["type_indices"]]
            if _is_non_charge_row(desc, type_vals):
                continue

            if sign_mode == "split_debit":
                debit_val = _parse_amount(_cell(row, schema["debit_idx"]))
                if debit_val is None or debit_val == 0:
                    continue
                signed_amt = abs(debit_val)
            else:
                amt_val = _parse_amount(_cell(row, schema["amount_idx"]))
                if amt_val is None or amt_val == 0:
                    continue
                signed_amt = amt_val

            parsed_rows.append({
                "date": dt,
                "date_key": _parse_date_key(dt),
                "merchant": desc,
                "signed_amount": signed_amt,
            })
    else:
        sign_mode = "auto"
        for row in rows:
            if len(row) < 3:
                continue
            dt = row[0].strip()
            if not dt or dt.lower().startswith("date"):
                continue
            desc = normalize_merchant(row[1])
            if not desc or _is_non_charge_row(desc, []):
                continue
            amt_val = _parse_amount(row[-1])
            if amt_val is None or amt_val == 0:
                continue
            parsed_rows.append({
                "date": dt,
                "date_key": _parse_date_key(dt),
                "merchant": desc,
                "signed_amount": amt_val,
            })

    if sign_mode == "auto" and parsed_rows:
        pos_count = sum(1 for r in parsed_rows if r["signed_amount"] > 0)
        neg_count = sum(1 for r in parsed_rows if r["signed_amount"] < 0)
        if neg_count == 0:
            sign_mode = "positive_charges"
        elif pos_count == 0:
            sign_mode = "negative_charges"
        elif pos_count > neg_count:
            sign_mode = "positive_charges"
        else:
            sign_mode = "negative_charges"

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for r in parsed_rows:
        s_amt = r["signed_amount"]
        if sign_mode == "negative_charges" and s_amt >= 0:
            continue
        if sign_mode == "positive_charges" and s_amt <= 0:
            continue
        amt = abs(s_amt)
        if amt <= 0:
            continue
        grouped.setdefault(r["merchant"], []).append({
            "date": r["date"],
            "date_key": r["date_key"],
            "amount": amt,
        })

    subs: List[Dict[str, Any]] = []
    for merchant, items in grouped.items():
        if len(items) < 2:
            continue
        items.sort(key=lambda x: x["date_key"])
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
        "version": __version__,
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
    lines.append(
        f"Optional companion web app (browser scanner + optional statutory cancellation/refund letters): {WEB_APP_URL}"
    )
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="sub-bleed",
        description="100% local privacy-first bank CSV subscription bleed & price-hike scanner.",
    )
    ap.add_argument(
        "csv_file",
        nargs="?",
        help="Path to bank/card CSV statement (Chase, Amex, BofA, Capital One, Apple Card, or generic CSV)",
    )
    ap.add_argument("--sample", action="store_true", help="Run on built-in 4-month sample bank statement")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args(argv)

    if args.sample or not args.csv_file:
        text = SAMPLE_CSV
    else:
        path = Path(args.csv_file)
        if not path.is_file():
            print(f"Error: CSV file not found: {args.csv_file}", file=sys.stderr)
            return 1
        text = path.read_text(encoding="utf-8", errors="replace")

    res = scan_csv_text(text)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_report(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
