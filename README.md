# Sub-Bleed Scanner CLI

100% local, zero-upload Python 3.10+ command-line utility that scans any bank or credit-card CSV statement to expose **hidden recurring subscriptions**, **quiet price hikes**, and your **5-year compounded waste** — without a single byte leaving your laptop.

> **1-Click Statutory FTC ROSCA / CFPB Reg E / Cal. ARL / EU 2011/83/EU Cancellation & Refund Letter Dispatch ($9 Live Kit — Email + Formal PDF + RFC-5322 EML):**
> - Live Web App (runs 100% locally in your browser): [https://zerobox.fastmesh.dev/app/sub-bleed-killer](https://zerobox.fastmesh.dev/app/sub-bleed-killer?ref=gh_sub_cli)

## Quick Start (Zero Dependencies · Zero Server Upload)

```bash
git clone https://github.com/pjrpjr/sub-bleed-scanner-cli.git
cd sub-bleed-scanner-cli

# Test on the built-in 4-month sample statement
python3 sub_bleed_scanner.py --sample

# Scan your own bank / credit card CSV locally
python3 sub_bleed_scanner.py ~/Downloads/card-statement.csv

# Output JSON for budgeting spreadsheets
python3 sub_bleed_scanner.py ~/Downloads/card-statement.csv --json
```

## Installable Console Script

```bash
pip install .
sub-bleed ~/Downloads/card-statement.csv
```

## Want to Cancel & Demand Refunds Automatically?

Finding subscriptions is step 1 — getting merchants to stop auto-renewing and refund silent price hikes takes statutory teeth. Use the companion web kit to generate and send formal notices citing **FTC ROSCA (15 U.S.C. § 8403)**, **CFPB Regulation E (12 C.F.R. § 1005.10)**, **California ARL (§ 17602)**, or **EU 2011/83/EU**:

- **Launch Sub-Bleed Killer:** [https://zerobox.fastmesh.dev/app/sub-bleed-killer](https://zerobox.fastmesh.dev/app/sub-bleed-killer?ref=gh_sub_cli)
- **Compare 0.01% Bank Yield vs Base Aave V3 & Cashback Cards:** [https://zerobox.fastmesh.dev/app/yield-card-arb](https://zerobox.fastmesh.dev/app/yield-card-arb?ref=gh_sub_cli)

## License

MIT — pure open-source consumer personal finance utility.
