# Sub-Bleed Scanner CLI

100% local, zero-upload command-line utility that scans your bank or credit-card CSV statement to expose **hidden recurring subscriptions**, **quiet price hikes**, and your **5-year compounded waste** — without a single byte leaving your computer.

## 1-Line Zero-Install Run

Run immediately with **`uvx`** (Python) or **`npx`** (Node.js + Python 3.10+):

```bash
# Try on the built-in 4-month sample statement via uvx (zero install)
uvx --from git+https://github.com/pjrpjr/sub-bleed-scanner-cli sub-bleed --sample

# Scan your own CSV statement via npx (zero registry, zero npm dependencies)
npx github:pjrpjr/sub-bleed-scanner-cli ~/Downloads/card-statement.csv
```

## Common Examples

```bash
# Scan your local Chase / Amex / BofA / Capital One / Apple Card CSV via uvx
uvx --from git+https://github.com/pjrpjr/sub-bleed-scanner-cli sub-bleed ~/Downloads/card-statement.csv

# Run the built-in sample statement via npx
npx github:pjrpjr/sub-bleed-scanner-cli --sample

# Export JSON for personal budgeting spreadsheets
npx github:pjrpjr/sub-bleed-scanner-cli ~/Downloads/card-statement.csv --json
```

### Local Install (Optional)

```bash
pip install git+https://github.com/pjrpjr/sub-bleed-scanner-cli
sub-bleed ~/Downloads/card-statement.csv
```

## Supported Bank & Card CSV Formats

Header-aware parser with automatic quoted-comma stripping and sign normalization:

- **Chase** (Credit Card & Checking exports)
- **American Express** (3-column & extended statement CSVs)
- **Bank of America** (Credit Card & Checking exports with balance preambles)
- **Capital One** (split `Debit` / `Credit` columns)
- **Apple Card** (`Merchant`, `Type`, `Amount (USD)`)
- **Any standard CSV** (`Date,Description,Amount`, with or without headers)

## Sample Output

```text
Recurring Subscriptions Found : 4
Monthly Subscription Bleed    : $132.97/mo
Annual Subscription Bleed     : $1,595.64/yr
5-Year Compounded Waste (4%)  : $8,642.50
Silent Price Hikes Flagged    : 2

Merchant                             Monthly     Annual      Total  Flag
------------------------------------------------------------------------------
ADOBE CREATIVE CLOUD INDIV         $   59.99 $   719.88 $   239.96  Recurring
NYTIMES DIGITAL SUB                $   25.00 $   300.00 $    92.00  PRICE HIKE
PLANET FITNESS CLUB                $   24.99 $   299.88 $    99.96  Recurring
NETFLIX.COM                        $   22.99 $   275.88 $    76.96  PRICE HIKE
```

## Free Local CLI vs. Optional Companion Web App

| Capability | This CLI (MIT · Free) | Companion Web App |
| --- | --- | --- |
| 100% local CSV scan & silent price-hike detection | Unlimited, free, offline | Free in-browser scan |
| 5-year compounded bleed calculation & JSON export | Unlimited, free, offline | Included in browser |
| Statutory FTC ROSCA / CFPB Reg E / Cal. ARL / EU 2011/83/EU cancellation & refund letters | Not included | Optional paid dispatch kit |

- **Optional Companion Web App:** [https://zerobox.fastmesh.dev/app/sub-bleed-killer](https://zerobox.fastmesh.dev/app/sub-bleed-killer)

## License

MIT — see [LICENSE](LICENSE). Personal open-source consumer finance utility.
