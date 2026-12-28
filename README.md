# AUREUS-RV 3.0

**Lifecycle-Aware MCX Gold Futures Relative-Value Research Instrument**  
*Developed by **Global Focus Innovators***

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/Storage-DuckDB%20%2B%20Parquet-FFF000.svg)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit%20%2B%20Plotly-FF4B4B.svg)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/Pytest-35%20Passed-10B981.svg)](#9-automated-testing--verification)
[![License: MIT](https://img.shields.io/badge/License-MIT-D4AF37.svg)](LICENSE)

> **Core Engineering Principle:** `NORMALIZE → VALIDATE → PAIR → COST → ABSTAIN → PROVE`

---

## What AUREUS-RV 3.0 Is vs. What It Is Not

| What It **IS** | What It **IS NOT** |
|---|---|
| **A fail-closed quantitative research workbench** for statistical relative-value analysis across MCX gold futures. | **NOT an automated live trading bot or execution broker**: it emits research signals, not market orders. |
| **A physical normalization engine** converting all contract variants (`GOLD`, `GOLDM`, `GOLDTEN`, `GOLDPETAL`, `GOLDGUINEA`) to **INR/1g @ 999 fineness**. | **NOT a naive spread tracker** that subtracts raw prices with mismatched weights (e.g. 1,000g vs 100g vs 10g vs 8g vs 1g). |
| **A realistic 2-leg Indian derivatives cost model** (4 executions per round-trip: Brokerage, MCX fee, SEBI fee, GST, CTT, Stamp Duty, bid-ask spread & slippage). | **NOT a friction-blind backtester** claiming paper profits on paper edges erased by real-world costs. |
| **A zero-imputation quarantine pipeline** that routes duplicates and malformed rows to audit tables with explicit `ReasonCode` tags. | **NOT a silent data imputation script** that forward-fills missing prices or conceals data gaps. |
| **A chronological walk-forward validator** that enforces `INSUFFICIENT_EVIDENCE` abstention when sample requirements are unmet. | **NOT an overfitted curve-fitter** with lookahead leakage across train/validation splits. |
| **A dual-mode engine** running either deterministic synthetic demo data (`SYNTHETIC_DEMO`) or converted real exchange bhavcopy (`MCX_HISTORICAL_VERIFIED`). | **NOT a misleading demo** claiming synthetic data represents live exchange liquidity. |

---

**AUREUS-RV 3.0** is an institutional-grade, fail-closed quantitative research and validation engine for relative-value (calendar and cross-variant spread) opportunities across Indian Multi Commodity Exchange (MCX) gold futures (`GOLD`, `GOLDM`, `GOLDTEN`, `GOLDPETAL`, `GOLDGUINEA`).

Unlike naive spread trackers that compare raw unadjusted prices or ignore transaction costs, AUREUS-RV 3.0 enforces:
1. **Zero-Imputation Data Quarantine (Gate G0):** Rejects missing fields, inverted bid-ask quotes, OHLC inconsistencies, duplicates, and unmarked synthetic rows with explicit machine-readable `ReasonCode` audit trails.
2. **Physical Purity & Unit Normalization (Gate G1):** Normalizes all comparable gold quotations to **INR per 1 gram at 999 fineness** while keeping contract lot sizes (`1,000g`, `100g`, `10g`, `8g`, `1g`) and multipliers strictly separate.
3. **Expiry-Aware Pairing & Tender-Period Freeze (Gate G2):** Enforces minimum/maximum calendar expiry distance limits and automatically freezes near-month legs prior to physical delivery tender windows.
4. **Historical Liquidity Screening (Gate G3):** Screens volume, open interest, bid-ask spread (bps), quote freshness, and rolling bar counts using strictly historical data available at the decision timestamp.
5. **Leakage-Free Statistical Spread Diagnostics (Gate G4):** Computes strictly past-only ($\le T$) normalized spreads, rolling means, volatilities, z-scores, OLS regressions ($\alpha, \beta, R^2$), standardized residuals, and optional Augmented Dickey-Fuller (ADF) stationarity diagnostics.
6. **Two-Leg Indian Derivatives Transaction-Cost Waterfall (Gate G5):** Accounts for 4 leg executions per round-trip across **Base**, **Conservative**, and **Stress** scenarios (Brokerage, MCX Exchange charge, SEBI turnover fee, 18% GST on applicable services, sell-side-only CTT, buy-side-only Stamp Duty, bid-ask spread crossing, and execution slippage).
7. **Chronological Walk-Forward Backtesting & Evidence Sufficiency (Gate G6):** Partitioned into chronological `TRAIN` / `VALIDATION` / `FROZEN_TEST` splits with non-overlapping trade controls, naive baseline comparison, and automatic fail-closed abstention (`INSUFFICIENT_EVIDENCE`) when sample requirements are unmet.
8. **Cryptographically Sealed Evidence & Institutional Dashboard:** Persists runs, decisions, and backtests to **DuckDB** and **Parquet**, seals outputs in a **SHA-256 `run_manifest.json`**, and exposes a 9-page dark-charcoal & gold **Streamlit** research workbench.

> **Governance & Research Disclaimer:** A `TRADE SIGNAL` emitted by AUREUS-RV 3.0 is a quantitative research classification only—not an automated execution order, brokerage recommendation, or guarantee of profitability. Built-in synthetic demonstration datasets are explicitly labeled (`SYNTHETIC_DEMO`) and are never conflated with verified live MCX exchange feeds.

---

## Table of Contents

1. [System Architecture & Diagrams](#1-system-architecture--diagrams)
2. [System Design & Module Responsibilities](#2-system-design--module-responsibilities)
3. [Quantitative Methodology & Normalization Math](#3-quantitative-methodology--normalization-math)
4. [Two-Leg Indian Transaction-Cost Waterfall Model](#4-two-leg-indian-transaction-cost-waterfall-model)
5. [Deterministic Decision Engine (Gates G0–G6)](#5-deterministic-decision-engine-gates-g0g6)
6. [Chronological Backtesting & Walk-Forward Validation](#6-chronological-backtesting--walk-forward-validation)
7. [Data Dictionary & DuckDB Schema](#7-data-dictionary--duckdb-schema)
8. [Institutional Streamlit Dashboard (Pages A–I)](#8-institutional-streamlit-dashboard-pages-ai)
9. [MCX Bhavcopy Converter & Real Data Readiness](#9-mcx-bhavcopy-converter--real-data-readiness)
10. [Quick Start, CLI Workflow & Single-Command Launch](#10-quick-start-cli-workflow--single-command-launch)
11. [Three-Minute Fast-Track Demo Script (Page-by-Page)](#11-three-minute-fast-track-demo-script-page-by-page)
12. [Judge Q&A: Hard Questions & Quantitative Answers](#12-judge-qa-hard-questions--quantitative-answers)
13. [Repository Structure & Documentation Suite](#13-repository-structure--documentation-suite)
14. [Known Limitations & Honest Scope](#14-known-limitations--honest-scope)

---

## 1. System Architecture & Diagrams

### 1.1 End-to-End System Architecture

```mermaid
flowchart TD
    subgraph Input["1. Ingestion & Provenance"]
        CSV["CSV / Parquet Dataset"] --> Loader["ingestion/loader.py\n(SHA-256 Input Hashing)"]
        Synth["Deterministic Demo Generator\n(SYNTHETIC_DEMO)"] --> Loader
    end

    subgraph QuarantineGate["2. Validation & Normalization (Gates G0 & G1)"]
        Loader --> Validator["validation/validator.py\n(Zero Silent Imputation)"]
        Registry["contracts/registry.py\n(Versioned MCX Specs)"] --> Validator
        Validator -- "Invalid / Malformed Rows" --> Quarantine["Quarantine Store\n(quarantined_observations.parquet)"]
        Validator -- "Valid Rows" --> Normalizer["normalization/normalizer.py\n(INR / 1g @ 999 Fineness)"]
        Registry --> Normalizer
    end

    subgraph QuantEngine["3. Lifecycle, Liquidity, Stats & Costs (Gates G2–G5)"]
        Normalizer --> Pairing["pairing/engine.py\n(DTE, Tender Freeze, Gap Bounds)"]
        Pairing --> Liquidity["liquidity/screener.py\n(Volume, OI, Spread, Quote Age)"]
        Pairing --> Stats["statistics/spread.py\n(Past-Only Z-Score, OLS Beta, ADF)"]
        Stats --> Costs["costs/waterfall.py\n(2-Leg CTT, Stamp, Exchange, SEBI, GST, Slippage)"]
    end

    subgraph Governance["4. Decision Gates, Walk-Forward & Evidence (Gate G6)"]
        Pairing --> Gates["decisions/gates.py\n(Fail-Closed G0–G6 State Machine)"]
        Liquidity --> Gates
        Stats --> Gates
        Costs --> Gates
        Backtest["backtesting/engine.py\n(Train / Validation / Frozen-Test)"] --> Gates
        Gates --> DuckDB["storage/duckdb_store.py\n(DuckDB + Parquet)"]
        Gates --> Manifest["evidence/manifest.py\n(SHA-256 Sealed RunManifest)"]
        Manifest --> Reports["reporting/generator.py\n(JSON, Markdown, HTML, CSV)"]
    end

    subgraph UI["5. Institutional Streamlit Interface"]
        DuckDB --> Dashboard["dashboard/app.py\n(Pages A–I via dashboard/view_models.py)"]
        Reports --> Dashboard
    end
```

### 1.2 Data Ingestion & Quarantine Sequence

```mermaid
sequenceDiagram
    participant User as Researcher / CLI / UI
    participant Loader as ingestion.loader
    participant Val as validation.validator
    participant Reg as contracts.registry
    participant Norm as normalization.normalizer
    participant Store as storage.duckdb_store

    User->>Loader: load_raw_dataset(path)
    Loader->>Loader: Compute file SHA-256 & verify 17 required columns
    Loader-->>Val: raw_df + IngestionManifest
    loop Every Row in raw_df
        Val->>Val: Check nulls, timestamps, OHLC, bid <= ask, vol/OI >= 0
        Val->>Val: Verify synthetic provenance honesty (SYNTHETIC_DEMO vs is_synthetic)
        Val->>Reg: validate_observation_against_spec(symbol, date, unit, fineness, lot)
        alt Row has >= 1 ReasonCode violation
            Val->>Store: Record QuarantinedRow with explicit ReasonCode & explanation
        else Row is valid
            Val->>Norm: Pass to normalize_dataframe_observations()
        end
    end
    Norm->>Store: Write normalized_observations.parquet + SHA-256 digest
```

### 1.3 Deterministic Decision Gate State Machine (G0–G6)

```mermaid
stateDiagram-v2
    [*] --> G0_DataQuality
    G0_DataQuality --> REJECTED: Fail (Invalid / Missing / Unmarked Synthetic)
    G0_DataQuality --> G1_SpecValidity: Pass (VALID_OK)

    G1_SpecValidity --> REJECTED: Fail (Unknown Unit / Purity / Lot Mismatch)
    G1_SpecValidity --> G2_PairingEligibility: Pass (VALID_OK)

    G2_PairingEligibility --> REJECTED: Fail (Tender Period / DTE / Expiry Gap)
    G2_PairingEligibility --> G3_LiquidityScreen: Pass (PAIR_OK)

    G3_LiquidityScreen --> REJECTED: Fail (Low Vol / Low OI / Wide Bid-Ask / Stale)
    G3_LiquidityScreen --> G4_SpreadStatistics: Pass (LIQUIDITY_OK)

    G4_SpreadStatistics --> REJECTED: Fail (Insufficient History / Zero Var / |Z| >= Stop)
    G4_SpreadStatistics --> QUIET: Normal Band (|Z| < Entry Threshold)
    G4_SpreadStatistics --> G5_CostWaterfall: Anomaly Detected (|Z| >= Entry Threshold)

    G5_CostWaterfall --> NO_EDGE: Fail (Round-Trip Costs >= Gross Edge or Below Min Net bps)
    G5_CostWaterfall --> G6_EvidenceSufficiency: Pass (COST_VIABLE)

    G6_EvidenceSufficiency --> REJECTED: Fail (INSUFFICIENT_EVIDENCE in Walk-Forward)
    G6_EvidenceSufficiency --> TRADE_SIGNAL: Pass (EVIDENCE_SUFFICIENT)
```

---

## 2. System Design & Module Responsibilities

| Module | File Path | Core Responsibilities |
| :--- | :--- | :--- |
| **Domain Models & Reason Codes** | `src/aureus_rv/models.py` | Immutable `ContractInstanceId`, `PairId`, `DecisionState`, `SpreadDirection`, `CostScenarioName`, `ReasonCode` (36 explicit reason codes), `GateEvaluation`, `DecisionRecord`, `QuarantinedRow`, and structured `AureusError`. |
| **Configuration & Hashing** | `src/aureus_rv/config/settings.py` | Validated Pydantic v2 configuration models (`AureusConfig`, `PairingConfig`, `LiquidityConfig`, `StatisticsConfig`, `CostsConfig`, `BacktestConfig`), YAML serialization, and canonical SHA-256 config hashing. |
| **Contract Registry** | `src/aureus_rv/contracts/registry.py` | Effective-dated specification registry (`ContractRegistry`, `ContractSpec`) for `GOLD`, `GOLDM`, `GOLDPETAL`, and `GOLDGUINEA`, including quotation units, purity fineness, lot sizes, multipliers, and tender-period rules. |
| **Ingestion Loader** | `src/aureus_rv/ingestion/loader.py` | CSV and Parquet ingestion, schema column verification, and SHA-256 file digest computation (`IngestionManifest`). |
| **Data-Quality Validator** | `src/aureus_rv/validation/validator.py` | Row-by-row validation without silent imputation; quarantines invalid prices, inverted quotes, duplicates, dishonest provenance flags, and spec mismatches. |
| **Price Normalizer** | `src/aureus_rv/normalization/normalizer.py` | Converts raw gold quotations to **INR per 1g at 999 fineness** while maintaining strict separation from contract lot size and notional value. |
| **Expiry-Aware Pairing** | `src/aureus_rv/pairing/engine.py` | Evaluates DTE, calendar expiry gap bounds, and near-leg tender/rollover freezes; aligns two-leg histories strictly up to $t \le T$ (`align_pair_history_up_to`). |
| **Liquidity Screener** | `src/aureus_rv/liquidity/screener.py` | Screens trailing observation counts, traded volume, open interest, bid-ask spread (bps), and quote staleness (`PROXY_BAR_VOLUME_OI_BIDASK`). |
| **Statistical Research Engine** | `src/aureus_rv/statistics/spread.py` | Computes past-only normalized spreads, percentage/bps spreads, rolling mean/std, z-scores, OLS regressions ($\alpha, \beta, R^2$), standardized residuals, correlation, and optional ADF stationarity tests. |
| **Transaction-Cost Engine** | `src/aureus_rv/costs/waterfall.py` | Computes exact two-leg round-trip cost waterfalls across `base`, `conservative`, and `stress` scenarios, gross vs. net convergence, breakeven bps, and scenario sensitivity. |
| **Decision Gate Engine** | `src/aureus_rv/decisions/gates.py` | Evaluates Gates `G0`–`G6` with fail-closed semantics and emits auditable `DecisionRecord` instances (`QUIET`, `REJECTED`, `NO-EDGE`, `TRADE SIGNAL`). |
| **Walk-Forward Backtester** | `src/aureus_rv/backtesting/engine.py` | Executes chronological `TRAIN` / `VALIDATION` / `FROZEN_TEST` walk-forward evaluation with non-overlapping position limits, rollover forced exits, naive hold baselines, and `INSUFFICIENT_EVIDENCE` detection. |
| **Evidence & Manifests** | `src/aureus_rv/evidence/manifest.py` | Generates self-sealing SHA-256 `RunManifest` files and verifies post-run artifact integrity on disk (`verify_run_manifest`). |
| **DuckDB & Parquet Storage** | `src/aureus_rv/storage/duckdb_store.py` | Persists `research_runs`, `decisions`, `backtest_summaries`, and `quarantined_rows` in DuckDB and time-series artifacts in Parquet. |
| **Report Generator** | `src/aureus_rv/reporting/generator.py` | Generates `research_report.json`, `research_report.md`, standalone `research_report.html`, and `decisions_export.csv`. |
| **Streamlit Dashboard** | `src/aureus_rv/dashboard/` | 9-page dark-charcoal & gold institutional interface (`app.py`, `view_models.py`, `theme.py`) backed 100% by real engine outputs. |

---

## 3. Quantitative Methodology & Normalization Math

### 3.1 Versioned MCX Gold Contract Specifications

| Symbol | Variant Description | Quotation Unit | Quoted Grams ($g_i$) | Purity Fineness | Lot Size (Grams) | Lot Price Multiplier | Tender Period |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `GOLD` | MCX Standard Gold (1 kg) | `INR_PER_10G` | `10.0 g` | `995` | `1,000.0 g` | `100.0x` | `5 days` |
| `GOLDM` | MCX Gold Mini (100 g) | `INR_PER_10G` | `10.0 g` | `999` | `100.0 g` | `10.0x` | `5 days` |
| `GOLDGUINEA` | MCX Gold Guinea (8 g) | `INR_PER_8G` | `8.0 g` | `999` | `8.0 g` | `1.0x` | `5 days` |
| `GOLDPETAL` | MCX Gold Petal (1 g) | `INR_PER_1G` | `1.0 g` | `999` | `1.0 g` | `1.0x` | `5 days` |

### 3.2 Physical Normalization Formula

All valid observations are converted to **INR per 1 gram at 999 fineness**:

$$\text{Normalized INR/g (999)} = P^{\text{raw}}_{i,t} \times \left(\frac{999}{\text{purity\_fineness}_i}\right) \times \frac{1}{\text{quotation\_grams}_i}$$

For an input quoted in **INR per 10 grams at 995 fineness** (`GOLD`):

$$\text{Normalized INR/g (999)} = \text{Quoted INR per 10 g} \times \left(\frac{999}{995}\right) \Big/ 10$$

Contract lot notional is kept strictly separate from normalized unit price:

$$\text{Contract Lot Notional (INR)} = P^{\text{raw}}_{i,t} \times \left(\frac{\text{lot\_size\_grams}_i}{\text{quotation\_grams}_i}\right)$$

---

## 4. Two-Leg Indian Transaction-Cost Waterfall Model

Every spread trade requires **4 executions** across a complete round-trip: Entry + Exit on Near Leg $A$ (1 Buy + 1 Sell) and Entry + Exit on Far Leg $B$ (1 Buy + 1 Sell).

For each leg with normalized price $P$ (INR/g @ 999) and bid-ask spread $s_{\text{ba}}$ (bps):
- **Brokerage (2 executions):** $C_{\text{brok}} = 2 \cdot P \cdot (r_{\text{brok, bps}} \times 10^{-4})$
- **MCX Exchange Transaction Fee (2 executions):** $C_{\text{exch}} = 2 \cdot P \cdot (r_{\text{exch, bps}} \times 10^{-4})$
- **SEBI Turnover Fee (2 executions):** $C_{\text{sebi}} = 2 \cdot P \cdot (r_{\text{sebi, bps}} \times 10^{-4})$
- **GST (18% on Brokerage + Exchange + SEBI only):** $C_{\text{gst}} = 0.18 \times (C_{\text{brok}} + C_{\text{exch}} + C_{\text{sebi}})$
- **CTT — Commodity Transaction Tax (1 Sell execution ONLY):** $C_{\text{ctt}} = 1 \cdot P \cdot (r_{\text{ctt, bps}} \times 10^{-4})$ (`0.01% = 1.00 bps`)
- **Stamp Duty (1 Buy execution ONLY):** $C_{\text{stamp}} = 1 \cdot P \cdot (r_{\text{stamp, bps}} \times 10^{-4})$ (`0.002% = 0.20 bps`)
- **Bid-Ask Spread Crossing:** $C_{\text{spread}} = P \cdot (s_{\text{ba}} \times 10^{-4}) \cdot m_{\text{spread}}$
- **Execution Slippage (2 executions):** $C_{\text{slip}} = 2 \cdot P \cdot (r_{\text{slip, bps}} \times 10^{-4})$

| Cost Component | Base (`base`) | Conservative (`conservative`) | Stress (`stress`) |
| :--- | ---: | ---: | ---: |
| **Brokerage (per execution)** | `0.30 bps` | `0.60 bps` | `1.00 bps` |
| **MCX Exchange Fee (per execution)** | `0.26 bps` | `0.26 bps` | `0.26 bps` |
| **SEBI Fee (per execution)** | `0.01 bps` | `0.01 bps` | `0.01 bps` |
| **GST (on Brokerage + Exchange + SEBI)** | `18.0%` | `18.0%` | `18.0%` |
| **CTT (Sell execution only)** | `1.00 bps` | `1.00 bps` | `1.00 bps` |
| **Stamp Duty (Buy execution only)** | `0.20 bps` | `0.20 bps` | `0.20 bps` |
| **Execution Slippage (per execution)** | `0.50 bps` | `1.00 bps` | `2.00 bps` |
| **Half-Spread Multiplier** | `1.00x` | `1.25x` | `1.75x` |

---

## 5. Deterministic Decision Engine (Gates G0–G6)

| Gate | Gate Name | Verification Criteria | Failure State & Reason Codes |
| :--- | :--- | :--- | :--- |
| **G0** | **Data Quality Validation** | Non-null schema, valid timestamps, positive prices, `bid <= ask`, OHLC consistency, non-negative vol/OI, honest provenance. | `REJECTED` (`ERR_NON_POSITIVE_PRICE`, `ERR_BID_ASK_INVERTED`, `ERR_DUPLICATE_OBSERVATION`, `ERR_UNMARKED_SYNTHETIC_SOURCE`) |
| **G1** | **Specification & Normalization** | Symbol exists in `ContractRegistry` on observation date; unit, fineness, and lot size match effective spec. | `REJECTED` (`ERR_UNKNOWN_CONTRACT_SYMBOL`, `ERR_UNKNOWN_QUOTATION_UNIT`, `ERR_SPEC_PURITY_MISMATCH`) |
| **G2** | **Pairing & Expiry Eligibility** | `dte_near >= max(min_dte, tender_period_days)` and `min_gap <= expiry_gap_days <= max_gap`. | `REJECTED` (`ERR_NEAR_LEG_IN_TENDER_OR_ROLLOVER`, `ERR_EXPIRY_DISTANCE_TOO_LARGE`, `ERR_EXPIRY_DISTANCE_TOO_SMALL`) |
| **G3** | **Historical Liquidity Screening** | Trailing bars $\ge W_{\min}$, volume $\ge \text{vol}_{\min}$, OI $\ge \text{OI}_{\min}$, bid-ask spread $\le s_{\max}$, quote age $\le a_{\max}$. | `REJECTED` (`ERR_LOW_VOLUME`, `ERR_LOW_OPEN_INTEREST`, `ERR_WIDE_BID_ASK_SPREAD`, `ERR_INSUFFICIENT_OBSERVATION_COUNT`) |
| **G4** | **Statistical Spread Diagnostics** | Non-zero spread variance, stable OLS $\beta \in [0.2, 5.0]$, correlation $\ge \rho_{\min}$, $|Z| < Z_{\text{stop}}$. If $|Z| < Z_{\text{entry}} \rightarrow$ normal band. | `REJECTED` on invalid stats/stop; **`QUIET`** (`STATS_WITHIN_NORMAL_BAND`) when $|Z| < Z_{\text{entry}}$ |
| **G5** | **Transaction-Cost Viability** | Expected gross convergence exceeds two-leg round-trip costs by at least `min_net_edge_bps` (`1.5 bps`) and `min_gross_to_cost_ratio` (`1.25x`). | **`NO-EDGE`** (`NO_EDGE_COSTS_EXCEED_SPREAD`, `NO_EDGE_BELOW_MIN_NET_BPS`, `NO_EDGE_INSUFFICIENT_NET_RATIO`) |
| **G6** | **Research Evidence Sufficiency** | Walk-forward evaluation meets `min_completed_trades_for_evidence` and `min_bars_for_backtest`. | `REJECTED` (`INSUFFICIENT_EVIDENCE`) if unmet; **`TRADE SIGNAL`** (`STATS_ANOMALY_DETECTED`) when all G0–G6 pass |

---

## 6. Chronological Backtesting & Walk-Forward Validation

- **Chronological Partitioning:** Aligned pair histories are split chronologically into `TRAIN` (default `50%`), `VALIDATION` (`25%`), and `FROZEN_TEST` (`25%`). Model parameters are never tuned on `FROZEN_TEST`.
- **Strict Leakage Prevention:** Every historical bar $t$ is evaluated solely on observations $\le t$.
- **Position Controls & Rollover Guard:** Enforces `max_concurrent_trades_per_pair = 1`, `max_holding_bars = 15`, mean-reversion exit (`|Z| <= exit_z_threshold`), structural stop loss (`|Z| >= stop_z_threshold`), and automatic forced exit if the near leg enters the tender/rollover freeze window.
- **Naive Carry Baseline Comparison:** Reports out-of-sample net P&L alongside a naive unconditional short-spread hold baseline after full two-leg transaction costs.

---

## 7. Data Dictionary & DuckDB Schema

### 7.1 Required Input Columns (`CSV` / `Parquet`)
`timestamp`, `symbol`, `expiry_date`, `open`, `high`, `low`, `close`, `bid`, `ask`, `volume_lots`, `open_interest_lots`, `quotation_unit`, `purity_fineness`, `lot_size_grams`, `quote_age_seconds`, `source_provenance`, `is_synthetic`.

### 7.2 DuckDB Tables (`aureus_rv.duckdb`)
- `research_runs`: Run metadata, `dataset_sha256`, `config_sha256`, row/decision counts, and `manifest_self_sha256`.
- `decisions`: Every emitted `DecisionRecord` (`decision_id`, `run_id`, `pair_id`, `state`, `direction`, `primary_reason_code`, `z_score`, `spread_bps`, `net_expected_bps`, `decision_json`).
- `backtest_summaries`: Walk-forward summaries per `(run_id, pair_id, cost_scenario)` (`evidence_status`, `total_completed_trades`, `gross_pnl_inr`, `total_costs_inr`, `net_pnl_inr`, `max_drawdown_inr`, `baseline_naive_net_pnl_inr`, `report_json`).
- `quarantined_rows`: Every quarantined row (`run_id`, `row_index`, `reason_codes`, `explanation`, `raw_payload_json`).

---

## 8. Institutional Streamlit Dashboard (Pages A–I)

| Page | Title | Key Capabilities |
| :--- | :--- | :--- |
| **Page A** | **Executive Overview** | Run status, verdict banner (`INSUFFICIENT_EVIDENCE` / `NO EDGE AFTER COSTS` / `TRADE SIGNAL`), provenance badge (`SYNTHETIC_DEMO` vs `MCX_HISTORICAL_VERIFIED`), valid/quarantined counts, state distribution chart, and SHA-256 manifest status. |
| **Page B** | **Contract Explorer** | Versioned MCX specification registry for all 5 variants (`GOLD`, `GOLDM`, `GOLDTEN`, `GOLDPETAL`, `GOLDGUINEA`), interactive filters, raw vs. normalized (`INR/g @ 999`) table, dual-panel Before/After normalization comparison chart, and term-structure curve. |
| **Page C** | **Spread Research** | Interactive Near/Far contract pair selector, lookback and entry $|Z|$ sliders, ADF stationarity toggle, normalized price & spread time-series charts, and rolling z-score trajectory. |
| **Page D** | **Transaction-Cost Lab** | Live controls for brokerage, MCX fee, CTT, stamp duty, slippage, and half-spread multiplier across `base`, `conservative`, and `stress` presets, featuring an interactive **Plotly Friction Waterfall Chart** illustrating how gross edge converges down to net edge. |
| **Page E** | **Backtesting Workbench** | Configurable `TRAIN` / `VALIDATION` / `FROZEN_TEST` chronological splits, minimum trade evidence slider (demonstrating live `INSUFFICIENT_EVIDENCE` fail-closed abstention), equity curves, and trade execution ledger. |
| **Page F** | **Decision Audit** | Gate-by-gate (`G0`–`G6`) pass/fail waterfall table and full JSON payload inspector for any evaluated pair with explicit `ReasonCode` diagnostics. |
| **Page G** | **Data Management** | Safe CSV/Parquet file uploader (25 MB limit, extension whitelist, schema/row validation), quarantined-row CSV download with reason codes, and import audit history. |
| **Page H** | **Reports & Evidence** | Live SHA-256 manifest verification and one-click downloads for `run_manifest.json`, `research_report.json`, `decisions.csv`, `validation_report.json`, `.md`, and `.html`. |
| **Page I** | **Contract Lifecycle Calendar** | Comprehensive lifecycle tracking across all active contracts: observed trading window, DTE countdown, 5-day physical delivery tender freeze period, active trading vs. tender/rollover vs. expired status, and interactive Gantt timeline. |

---

## 9. MCX Bhavcopy Converter & Real Data Readiness

Real MCX end-of-day bhavcopy files (`bhavcopy_mcx_YYYYMMDD.csv`) contain 15 raw exchange columns (`Date`, `Symbol`, `Expiry Date`, `Open`, `High`, `Low`, `Close`, `Previous Close`, `Volume(Lots)`, `Value(Lakhs)`, `Open Interest(Lots)`, etc.) without top-of-book bid/ask quotes, quotation units, purity fineness, or lot multipliers.

AUREUS-RV 3.0 provides a production-grade, zero-imputation converter (`convert_mcx_bhavcopy` / `aureus-convert-bhavcopy`) that bridges real exchange bhavcopy into the engine's strict 17-column input schema:

1. **Date & Expiry Parsing:** Safely parses natural date strings (e.g. `01 Apr 2025` $\rightarrow$ `2025-04-01`) and standard exchange expiry formats (e.g. `04APR2025` $\rightarrow$ `2025-04-04`).
2. **Symbol Normalization & Registry Enrichment:** Strips symbol padding and enriches quotation units (`INR_PER_10G`, `INR_PER_8G`, `INR_PER_1G`), purity fineness (`995`, `999`), and lot size in grams from `ContractRegistry`.
3. **Transparent Bid/Ask Tick-Proxy:** Real bhavcopy does not provide level-1 order book snapshots. Rather than fabricating fictional bid/ask quotes or silently assuming zero friction, the converter computes an honest 1-tick proxy:
   $$\text{bid} = \text{close} - 0.5 \times \text{tick\_size}, \quad \text{ask} = \text{close} + 0.5 \times \text{tick\_size}$$
   This guarantees positive transaction friction at Gate G5 without falsifying market depth.
4. **Zero-Imputation Quarantine Pipeline:** Quarantines duplicate rows (`ERR_DUPLICATE_OBSERVATION`), missing or empty OHLC values (`ERR_MISSING_PRICE_VALUE`), non-positive prices, and unlisted symbols (`ERR_UNKNOWN_CONTRACT_SYMBOL`) into an auditable quarantine dataset with explicit reason codes.
5. **Provenance Integrity:** Sets `source_provenance = "MCX_BHAVCOPY_CONVERTED"` and `is_synthetic = False`.

```bash
# Convert real MCX Bhavcopy CSV to validated Parquet
uv run aureus-convert-bhavcopy \
  --input data/mcx_bhavcopy_raw.csv \
  --output data/mcx_gold_converted.parquet

# Or using the script directly:
uv run python scripts/convert_bhavcopy.py \
  --input data/mcx_bhavcopy_raw.csv \
  --output data/mcx_gold_converted.parquet
```

> See [`data/README.md`](data/README.md) for full column mapping definitions, quarantine reason codes, and exchange data privacy rules.

---

## 10. Quick Start, CLI Workflow & Single-Command Launch

```bash
# 1. Install dependencies (Python 3.11+ with uv)
uv sync --python 3.11

# 2. Run Ruff linter & full 35-test Pytest suite
uv run ruff check src tests scripts
uv run pytest -v

# 3. Generate deterministic synthetic demo dataset (CSV + Parquet)
uv run python scripts/generate_demo_data.py --output-dir artifacts/demo_data

# 4. Optional: Convert real MCX bhavcopy if available
# uv run python scripts/convert_bhavcopy.py --input data/mcx_bhavcopy_raw.csv --output data/mcx_gold_converted.parquet

# 5. Validate dataset & print Gate G0/G1 quarantine summary
uv run python scripts/validate_dataset.py --input artifacts/demo_data/synthetic_mcx_gold.parquet

# 6. Execute full research pipeline, DuckDB persistence & SHA-256 manifest verification
uv run python scripts/run_research.py --input artifacts/demo_data/synthetic_mcx_gold.parquet --output-dir artifacts/research_run

# 7. Launch the Institutional Streamlit Research Instrument
uv run streamlit run scripts/launch_dashboard.py
```

---

## 11. Three-Minute Fast-Track Demo Script (Page-by-Page)

This structured walkthrough allows judges and reviewers to evaluate the core engineering and quantitative principles in exactly 3 minutes:

| Time | Page | Core Focus & Talking Points |
| :--- | :--- | :--- |
| **0:00–0:25** | **Page A: Executive Overview** | Point to the **Run Verdict Banner** at the top (`INSUFFICIENT_EVIDENCE` / `NO EDGE AFTER COSTS` / `TRADE SIGNAL`). Emphasize data honesty: the `SYNTHETIC_DEMO` badge is prominently displayed, showing valid rows alongside quarantined rows. Point out the cryptographic SHA-256 manifest hash confirming tamper-evident storage. |
| **0:25–0:50** | **Page B: Contract Explorer** | Show all 5 MCX gold contracts (`GOLD`, `GOLDM`, `GOLDTEN`, `GOLDPETAL`, `GOLDGUINEA`). Walk through the **Before/After Normalization Chart**: raw quotes range from ₹6,900 (`GOLDPETAL`) to ₹55,000 (`GOLDGUINEA`) and ₹72,000 (`GOLD`/`GOLDM`), but the engine mathematically transforms them into a unified **INR/1g @ 999 fineness** basis. |
| **0:50–1:15** | **Page C: Spread Research** | Select a contract pair (e.g. `GOLD` near vs. far month). Explain past-only time alignment ($t \le T$): no future data leaks into the rolling mean, volatility, or OLS hedge ratio $\beta$. Toggle the Augmented Dickey-Fuller (ADF) stationarity test to confirm mean-reverting statistical properties. |
| **1:15–1:40** | **Page D: Transaction-Cost Lab** | Walk through the **Plotly Friction Waterfall Chart**. Explain that 1 spread round-trip requires **4 executions**. Show the realistic Indian statutory waterfall: Brokerage, MCX fee, SEBI fee, 18% GST, sell-side CTT (0.01%), buy-side Stamp Duty (0.002%), and bid-ask crossing. Show how an apparent 2.09 bps gross edge collapses into negative net territory (-7.50 bps net), proving why naive models fail. |
| **1:40–2:05** | **Page E: Backtesting Workbench** | Review the walk-forward evaluation across `TRAIN` (50%), `VALIDATION` (25%), and `FROZEN_TEST` (25%). Move the **Min Completed Trades for Evidence** slider from 3 to 6: demonstrate how Gate G6 instantly refuses to generate buy/sell signals and switches the verdict to **`INSUFFICIENT_EVIDENCE`**, proving fail-closed governance. |
| **2:05–2:25** | **Page I & Page F: Lifecycle & Audit** | Switch to **Page I (Contract Lifecycle Calendar)** to view the Gantt chart showing DTE and the 5-day physical delivery tender freeze window where trading is blocked to avoid compulsory delivery. Then switch to **Page F (Decision Audit)** to show the complete `G0`–`G6` audit trail and JSON payload for any pair. |
| **2:25–3:00** | **Page G & Page H: Data & Evidence** | On **Page G**, highlight safe CSV/Parquet uploads and download the quarantined rows CSV to inspect explicit `ReasonCode` tags. On **Page H**, run the live SHA-256 verification and download `run_manifest.json`, `research_report.html`, and `decisions.csv`. |

---

## 12. Judge Q&A: Hard Questions & Quantitative Answers

### Q1: Why not simply trade raw price differences? Why is physical purity and unit normalization necessary?
> **Answer:** MCX gold contracts trade in completely disparate contract multipliers, lot sizes, and metal purities:
> - `GOLD`: 1 kg lot, quoted in INR/10g at **995 fineness** (0.995 gold purity).
> - `GOLDM`: 100 g lot, quoted in INR/10g at **999 fineness**.
> - `GOLDTEN`: 10 g lot, quoted in INR/10g at **999 fineness**.
> - `GOLDGUINEA`: 8 g lot, quoted in INR/8g at **999 fineness**.
> - `GOLDPETAL`: 1 g lot, quoted in INR/1g at **999 fineness**.
> 
> Subtracting raw prices subtracts apples from oranges: ₹72,000 for 10g of 995 gold is ₹7,200/g raw, but ₹7,228.94/g in pure 999 terms ($7200 \times \frac{999}{995}$). Without physical normalization, perceived spreads are pure artifact of contractual specification differences. AUREUS-RV 3.0 normalizes all series to **INR per 1g at 999 fineness** while keeping lot notional and quotation multipliers mathematically decoupled.

### Q2: Why do most theoretical spread models fail when deployed on Indian commodity exchanges?
> **Answer:** They ignore the multi-leg Indian derivatives statutory friction structure. Entering and exiting a relative-value spread requires **4 executions** per complete round-trip (Leg A Buy + Leg B Sell at entry; Leg A Sell + Leg B Buy at exit).
> 
> Under Indian regulations, each leg incurs:
> - MCX Exchange Transaction Charges (`0.26 bps`)
> - SEBI Turnover Fees (`0.01 bps`)
> - Brokerage (`0.30–1.00 bps`)
> - 18% GST levied on Brokerage + Exchange + SEBI fees
> - Commodity Transaction Tax (CTT) of `1.00 bps` (0.01%) levied **only on sell transactions**
> - Stamp Duty of `0.20 bps` (0.002%) levied **only on buy transactions**
> - Bid-ask spread crossing and execution slippage on both legs
> 
> Across Base (`8.1 bps`), Conservative (`11.5 bps`), and Stress (`17.8 bps`) scenarios, a gross edge below 8–10 bps is completely erased. AUREUS-RV 3.0 halts at Gate G5 and classifies such pairs as `NO-EDGE` rather than emitting losing signals.

### Q3: How do you mitigate physical delivery risk during contract expiry?
> **Answer:** All MCX gold futures feature a compulsory physical delivery mechanism with a **5-trading-day tender window** preceding the expiry date. Holding positions into the tender window exposes market participants to physical delivery obligations, delivery margins, warehouse assaying charges, and GST invoice liabilities.
> 
> Gate G2 calculates Days-to-Expiry (DTE) for both legs at every observation timestamp. If `dte_near < tender_period_days`, Gate G2 triggers an immediate fail-closed state (`ERR_NEAR_LEG_IN_TENDER_OR_ROLLOVER`). In backtesting, active positions are automatically rolled or liquidated before the tender period begins.

### Q4: How is lookahead bias and statistical data mining prevented in the backtest?
> **Answer:** We enforce three structural layers of leakage prevention:
> 1. **Strict Past-Only Time Alignment:** Every statistical rolling window ($z$-score, mean, variance, OLS hedge ratio $\beta$) is computed strictly using observations $t \le T$ available at the decision timestamp.
> 2. **Chronological Walk-Forward Splits:** The aligned time series is chronologically split into `TRAIN` (50%), `VALIDATION` (25%), and `FROZEN_TEST` (25%). Hyperparameters are frozen before evaluating the out-of-sample test set.
> 3. **Gate G6 Evidence Sufficiency Abstention:** If the backtest does not register the minimum required number of completed round-trip trades or historical bars, Gate G6 rejects the setup with `INSUFFICIENT_EVIDENCE`. The system abstains rather than curve-fitting on inadequate samples.

### Q5: Real MCX bhavcopy does not include bid and ask quotes. How can you screen liquidity or evaluate costs without faking data?
> **Answer:** We practice strict zero silent imputation:
> 1. Traded volume and open interest come directly from the official exchange bhavcopy.
> 2. Rather than fabricating fictitious order-book depth, the converter enriches each contract with its official MCX minimum tick size (e.g. ₹1.00 for `GOLD`/`GOLDM`/`GOLDTEN`, ₹0.25 for `GOLDGUINEA`, ₹0.05 for `GOLDPETAL`) and sets a transparent 1-tick proxy: $\text{close} \pm 0.5 \times \text{tick\_size}$.
> 3. This guarantees positive transaction friction at Gate G5 without falsely claiming order-book verification.
> 4. All converted rows are stamped with `is_synthetic = False` and `source_provenance = "MCX_BHAVCOPY_CONVERTED"`.

---

## 13. Repository Structure & Documentation Suite

Full technical documentation is located in [`docs/`](docs/):
- [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) — End-to-end architecture, ingestion sequence, and G0–G6 state machine diagrams.
- [`docs/SYSTEM_DESIGN.md`](docs/SYSTEM_DESIGN.md) — Design principles and module responsibility matrix.
- [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md) — Input schema, derived normalized columns, and DuckDB tables.
- [`docs/QUANTITATIVE_METHODOLOGY.md`](docs/QUANTITATIVE_METHODOLOGY.md) — Physical normalization equations, pairing rules, and rolling statistical diagnostics.
- [`docs/TRANSACTION_COST_MODEL.md`](docs/TRANSACTION_COST_MODEL.md) — Two-leg Indian derivatives round-trip cost equations and scenario tables.
- [`docs/BACKTESTING_AND_VALIDATION.md`](docs/BACKTESTING_AND_VALIDATION.md) — Chronological splits, leakage prevention proof, and exit triggers.
- [`docs/SECURITY.md`](docs/SECURITY.md) — Safe upload validation and SHA-256 manifest scope.
- [`docs/API_AND_MODULE_REFERENCE.md`](docs/API_AND_MODULE_REFERENCE.md) — CLI and Python public function signatures.
- [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md) — 10-step reproducible demonstration script.
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) — Honest limitations and future work.
- [`docs/JUDGE_WALKTHROUGH.md`](docs/JUDGE_WALKTHROUGH.md) — Judge verification checklist and technical Q&A.

---

## 14. Known Limitations & Honest Scope

- **Synthetic Demo Default:** The repository ships with a deterministic synthetic dataset (`SYNTHETIC_DEMO`) to enable offline reproducibility without paid exchange data subscriptions. The system has not been independently validated on live tick-by-tick MCX order-book feeds.
- **Proxy Liquidity Measures:** Liquidity screening uses bar-level volume, open interest, top-of-book bid-ask spread, and quote age (`PROXY_BAR_VOLUME_OI_BIDASK`), not full L2/L3 order-book depth.
- **Hash Scope:** SHA-256 digests in `run_manifest.json` verify computational reproducibility and post-run artifact immutability; they do not prove the external authenticity of an uploaded dataset.

