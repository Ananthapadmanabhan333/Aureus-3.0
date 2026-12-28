# MCX Bhavcopy Data & Conversion Pipeline

This directory documents the data acquisition, conversion, and validation pipeline for Multi Commodity Exchange of India (MCX) Gold futures historical datasets.

> **Zero Silent Imputation Policy:** Raw exchange CSVs are **never committed** to the repository (enforced via `.gitignore`). The converter and validator enforce strict data quarantine with machine-readable `ReasonCode` classifications for every rejected or malformed row.

---

## 1. Raw MCX Bhavcopy Format (15 Columns)

Official end-of-day MCX commodity bhavcopy CSV files typically include the following columns:

| Column | Example | Description |
|---|---|---|
| `Date` | `01 Apr 2025` | Trade observation date |
| `Instrument Name` | `FUTCOM` | Instrument classification |
| `Symbol` | `GOLD      ` | Contract symbol (may contain trailing spaces) |
| `Expiry Date` | `04APR2025` | Contract maturity date |
| `Option Type` | `-` | Call/Put indicator (futures: `-` or blank) |
| `Strike Price` | `0` | Strike price (futures: `0`) |
| `Open` | `71450.00` | Session open quoted price |
| `High` | `71800.00` | Session high quoted price |
| `Low` | `71300.00` | Session low quoted price |
| `Close` | `71620.00` | Official daily settlement/closing price |
| `Previous Close` | `71400.00` | Previous session close |
| `Volume(Lots)` | `12450` | Executed volume in contract lots |
| `Value(Lakhs)` | `89150.25` | Total traded value in Lakhs INR |
| `Open Interest(Lots)` | `28400` | Open interest in contract lots |
| `Change in OI` | `450` | Day-over-day change in open interest |

---

## 2. Target AUREUS-RV 3.0 Engine Schema (17 Columns)

The AUREUS-RV quantitative engine requires 17 strictly typed columns:

1. `timestamp` (ISO 8601 UTC timestamp, e.g. `2025-04-01T23:59:00Z`)
2. `symbol` (Stripped, uppercase symbol: `GOLD`, `GOLDM`, `GOLDTEN`, `GOLDPETAL`, `GOLDGUINEA`)
3. `expiry_date` (ISO date `YYYY-MM-DD`, e.g. `2025-04-04`)
4. `open` (Float INR quoted price)
5. `high` (Float INR quoted price)
6. `low` (Float INR quoted price)
7. `close` (Float INR quoted price)
8. `bid` (Float INR proxy bid)
9. `ask` (Float INR proxy ask)
10. `volume_lots` (Float traded volume in lots)
11. `open_interest_lots` (Float open interest in lots)
12. `quotation_unit` (Enriched from `ContractRegistry`: e.g. `INR_PER_10G`, `INR_PER_8G`, `INR_PER_1G`)
13. `purity_fineness` (Enriched from `ContractRegistry`: `995` or `999`)
14. `lot_size_grams` (Enriched from `ContractRegistry`: `1000.0`, `100.0`, `10.0`, `8.0`, `1.0`)
15. `quote_age_seconds` (`0.0` for daily EOD observations)
16. `source_provenance` (`MCX_HISTORICAL_VERIFIED` for real exchange data, `SYNTHETIC_DEMO` for synthetic)
17. `is_synthetic` (`False` for converted bhavcopy)

---

## 3. Bid/Ask Proxy for EOD Bhavcopy (Issue #3)

Daily bhavcopy files represent end-of-day traded summaries and do not capture real-time orderbook depth or tick-by-tick bid/ask quotes.

To enable executable transaction cost modeling (Gate G5) and liquidity screening (Gate G3) without fabricating fake orderbook data, AUREUS-RV applies an explicit, documented **minimum tick-size spread proxy**:
$$\text{half\_tick} = 0.5 \times \text{spec.tick\_size\_inr}$$
$$\text{bid} = \text{close} - \text{half\_tick}$$
$$\text{ask} = \text{close} + \text{half\_tick}$$

For MCX Gold (`tick_size_inr = 1.0` INR per quotation unit):
- Quoted Close: ₹71,620.00 / 10g
- Proxy Bid: ₹71,619.50 / 10g
- Proxy Ask: ₹71,620.50 / 10g
- Implied Spread: 1.0 INR per 10g (~0.14 bps)

This guarantees a non-zero, realistic bid-ask bounce cost in the two-leg waterfall without silent imputation.

---

## 4. Quarantine Rules & Reason Codes (Issue #2)

Any row violating data integrity is routed to `quarantined_observations.parquet` and logged in the conversion report:

| Anomaly | ReasonCode | Treatment |
|---|---|---|
| Duplicate `(date, symbol, expiry)` | `ERR_DUPLICATE_OBSERVATION` | Quarantined; first occurrence preserved |
| Empty / null / NaN `Open`, `High`, `Low`, `Close` | `ERR_MISSING_REQUIRED_FIELD` | Quarantined; **never** filled forward or interpolated |
| Non-positive price (`<= 0`) | `ERR_NON_POSITIVE_PRICE` | Quarantined |
| Inverted OHLC (`High < Low`, etc.) | `ERR_HIGH_LOW_INVERTED` | Quarantined |
| Expired contract (`Expiry < Trade Date`) | `ERR_EXPIRED_AT_OBSERVATION` | Quarantined |
| Symbol not in `ContractRegistry` | `ERR_UNKNOWN_CONTRACT_SYMBOL` | Quarantined |

---

## 5. Running the Converter

Using the CLI script:
```bash
uv run python scripts/convert_bhavcopy.py --input /path/to/mcx_bhavcopy.csv --output-dir artifacts/converted_data
```

Or via package console script:
```bash
uv run aureus-convert-bhavcopy --input /path/to/mcx_bhavcopy.csv --output-dir artifacts/converted_data
```

The output contains:
- `<filename>_converted.parquet`: Clean dataset ready for `aureus-research` and dashboard ingestion.
- `<filename>_converted.csv`: CSV export of the clean dataset.
- `<filename>_conversion_report.json`: Full audit trail of converted rows, quarantine counts, and reason codes.
