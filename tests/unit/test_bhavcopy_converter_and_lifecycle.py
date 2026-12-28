"""Unit and integration tests for MCX Bhavcopy conversion, quarantine rules, and contract lifecycle calendar."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from aureus_rv.config.settings import AureusConfig, PairingConfig
from aureus_rv.contracts.registry import ContractRegistry
from aureus_rv.dashboard.view_models import build_contract_lifecycle_calendar_vm
from aureus_rv.ingestion.converter import convert_mcx_bhavcopy
from aureus_rv.models import (
    ContractInstanceId,
    QuotationUnit,
    ReasonCode,
    SourceProvenance,
)
from aureus_rv.normalization.normalizer import normalize_dataframe_observations
from aureus_rv.pairing.engine import evaluate_pair_eligibility


def test_goldten_spec_in_registry() -> None:
    """Verify GOLDTEN specification is registered with 10g lot, 999 purity, and correct multiplier (Issue #3)."""
    registry = ContractRegistry()
    spec = registry.get_spec("GOLDTEN", date(2026, 6, 1))

    assert spec.symbol == "GOLDTEN"
    assert spec.purity_fineness == 999
    assert spec.lot_size_grams == 10.0
    assert spec.quotation_grams == 10.0
    assert spec.quotation_unit == QuotationUnit.INR_PER_10G
    assert spec.price_multiplier_per_lot == 1.0  # 10 / 10
    assert spec.tick_size_inr == 1.0
    assert spec.tender_period_days == 5


def test_bhavcopy_converter_clean_row_conversion() -> None:
    """Verify valid 15-column MCX Bhavcopy rows are converted to 17-column engine schema with tick proxy (Issue #2)."""
    raw_data = {
        "Date": ["01 Apr 2025", "01 Apr 2025"],
        "Instrument Name": ["FUTCOM", "FUTCOM"],
        "Symbol": ["GOLD   ", "GOLDM "],
        "Expiry Date": ["04APR2025", "04APR2025"],
        "Option Type": ["-", "-"],
        "Strike Price": [0, 0],
        "Open": [71500.0, 71520.0],
        "High": [71900.0, 71910.0],
        "Low": [71400.0, 71410.0],
        "Close": [71600.0, 71610.0],
        "Previous Close": [71450.0, 71460.0],
        "Volume(Lots)": [1500, 3200],
        "Value(Lakhs)": [10740.0, 2291.5],
        "Open Interest(Lots)": [4200, 8900],
        "Change in OI": [120, -45],
    }
    raw_df = pd.DataFrame(raw_data)
    registry = ContractRegistry()

    clean_df, report = convert_mcx_bhavcopy(raw_df, registry, source_filename="test_bhav.csv")

    assert report.total_raw_rows == 2
    assert report.converted_valid_rows == 2
    assert report.quarantined_rows == 0
    assert len(clean_df) == 2

    # Check symbol stripping
    assert list(clean_df["symbol"]) == ["GOLD", "GOLDM"]
    # Check expiry parsing
    assert list(clean_df["expiry_date"]) == [date(2025, 4, 4), date(2025, 4, 4)]
    # Check enriched specs
    gold_row = clean_df[clean_df["symbol"] == "GOLD"].iloc[0]
    assert gold_row["purity_fineness"] == 995
    assert gold_row["lot_size_grams"] == 1000.0
    assert gold_row["quotation_unit"] == "INR_PER_10G"
    assert gold_row["source_provenance"] == SourceProvenance.MCX_HISTORICAL_VERIFIED.value
    assert bool(gold_row["is_synthetic"]) is False

    goldm_row = clean_df[clean_df["symbol"] == "GOLDM"].iloc[0]
    assert goldm_row["purity_fineness"] == 999
    assert goldm_row["lot_size_grams"] == 100.0

    # Check tick-size proxy for bid and ask (1 tick = 1.0 INR spread)
    assert gold_row["bid"] == 71599.5
    assert gold_row["ask"] == 71600.5
    assert gold_row["quote_age_seconds"] == 0.0


def test_bhavcopy_converter_quarantines_duplicates() -> None:
    """Verify duplicate (date, symbol, expiry) observations are quarantined with ERR_DUPLICATE_OBSERVATION (Issue #2)."""
    raw_data = {
        "Date": ["01-Apr-2025", "01-Apr-2025"],
        "Instrument Name": ["FUTCOM", "FUTCOM"],
        "Symbol": ["GOLD", "GOLD"],
        "Expiry Date": ["04APR2025", "04APR2025"],
        "Open": [71500.0, 71500.0],
        "High": [71900.0, 71900.0],
        "Low": [71400.0, 71400.0],
        "Close": [71600.0, 71600.0],
        "Volume(Lots)": [1500, 1500],
        "Open Interest(Lots)": [4200, 4200],
    }
    raw_df = pd.DataFrame(raw_data)
    clean_df, report = convert_mcx_bhavcopy(raw_df)

    assert report.total_raw_rows == 2
    assert report.converted_valid_rows == 1
    assert report.quarantined_rows == 1
    assert ReasonCode.ERR_DUPLICATE_OBSERVATION.value in report.reason_counts
    assert report.quarantined_records[0].reason_codes == [ReasonCode.ERR_DUPLICATE_OBSERVATION]


def test_bhavcopy_converter_quarantines_empty_ohlc() -> None:
    """Verify rows with missing, null, or empty OHLC values are quarantined without silent imputation (Issue #2)."""
    raw_data = {
        "Date": ["01 Apr 2025", "01 Apr 2025", "01 Apr 2025"],
        "Symbol": ["GOLD", "GOLDM", "GOLDPETAL"],
        "Expiry Date": ["04APR2025", "04APR2025", "04APR2025"],
        "Open": [None, 71500.0, 71600.0],
        "High": [71800.0, None, 71800.0],
        "Low": [71400.0, 71300.0, "-"],
        "Close": [71600.0, 71550.0, 0.0],
        "Volume(Lots)": [100, 200, 300],
        "Open Interest(Lots)": [500, 600, 700],
    }
    raw_df = pd.DataFrame(raw_data)
    clean_df, report = convert_mcx_bhavcopy(raw_df)

    assert report.total_raw_rows == 3
    assert report.converted_valid_rows == 0
    assert report.quarantined_rows == 3
    assert ReasonCode.ERR_MISSING_REQUIRED_FIELD.value in report.reason_counts or ReasonCode.ERR_NON_POSITIVE_PRICE.value in report.reason_counts


def test_bhavcopy_converter_quarantines_unknown_symbol() -> None:
    """Verify unknown commodity symbols are quarantined with ERR_UNKNOWN_CONTRACT_SYMBOL."""
    raw_data = {
        "Date": ["01 Apr 2025"],
        "Symbol": ["UNKNOWN_COMMODITY"],
        "Expiry Date": ["04APR2025"],
        "Open": [1000.0],
        "High": [1100.0],
        "Low": [950.0],
        "Close": [1050.0],
        "Volume(Lots)": [50],
        "Open Interest(Lots)": [100],
    }
    raw_df = pd.DataFrame(raw_data)
    clean_df, report = convert_mcx_bhavcopy(raw_df)

    assert report.converted_valid_rows == 0
    assert report.quarantined_rows == 1
    assert ReasonCode.ERR_UNKNOWN_CONTRACT_SYMBOL.value in report.reason_counts


def test_missing_symbol_tender_window_fails_closed() -> None:
    """Verify that pairing evaluation fails closed and warns on missing symbol rather than assuming 0 days (Issue #4)."""
    registry = ContractRegistry()
    config = PairingConfig(min_days_to_expiry_near=6)

    near_unknown = ContractInstanceId(symbol="MYSTERY_SYMBOL", expiry_date=date(2026, 6, 4))
    far_known = ContractInstanceId(symbol="GOLD", expiry_date=date(2026, 8, 5))
    as_of = date(2026, 6, 1)

    res = evaluate_pair_eligibility(near_unknown, far_known, as_of, config, registry)

    assert res.eligible is False
    assert ReasonCode.ERR_UNKNOWN_CONTRACT_SYMBOL in res.reason_codes
    assert "not found in registry" in res.explanation


def test_contract_lifecycle_calendar_vm_computation() -> None:
    """Verify ContractLifecycleCalendarVM accurately partitions contracts by maturity and tender freeze (Issue #4)."""
    # Create sample normalized rows for 3 contracts
    registry = ContractRegistry()
    config = AureusConfig()

    records = [
        # Contract 1: Active trading (DTE = 60d >= 6)
        {
            "timestamp": "2026-06-01T23:59:00Z",
            "symbol": "GOLD",
            "expiry_date": "2026-08-05",
            "open": 72000.0,
            "high": 72500.0,
            "low": 71800.0,
            "close": 72100.0,
            "bid": 72099.5,
            "ask": 72100.5,
            "volume_lots": 1000.0,
            "open_interest_lots": 5000.0,
            "quotation_unit": "INR_PER_10G",
            "purity_fineness": 995,
            "lot_size_grams": 1000.0,
            "quote_age_seconds": 0.0,
            "source_provenance": "MCX_HISTORICAL_VERIFIED",
            "is_synthetic": False,
        },
        # Contract 2: Tender Freeze (DTE = 3d < 6)
        {
            "timestamp": "2026-06-01T23:59:00Z",
            "symbol": "GOLD",
            "expiry_date": "2026-06-04",
            "open": 71900.0,
            "high": 72200.0,
            "low": 71800.0,
            "close": 72000.0,
            "bid": 71999.5,
            "ask": 72000.5,
            "volume_lots": 800.0,
            "open_interest_lots": 3000.0,
            "quotation_unit": "INR_PER_10G",
            "purity_fineness": 995,
            "lot_size_grams": 1000.0,
            "quote_age_seconds": 0.0,
            "source_provenance": "MCX_HISTORICAL_VERIFIED",
            "is_synthetic": False,
        },
    ]
    df_raw = pd.DataFrame(records)
    norm_df = normalize_dataframe_observations(df_raw, registry)

    vm = build_contract_lifecycle_calendar_vm(norm_df, registry, config)

    assert vm.active_contracts_count == 1
    assert vm.tender_freeze_count == 1
    assert vm.expired_count == 0
    assert len(vm.contracts) == 2

    c_active = [c for c in vm.contracts if c["contract_id"] == "GOLD_2026-08-05"][0]
    assert c_active["status"] == "ACTIVE_TRADING"
    assert c_active["days_to_expiry"] == 65
    assert c_active["tender_period_days"] == 5

    c_freeze = [c for c in vm.contracts if c["contract_id"] == "GOLD_2026-06-04"][0]
    assert c_freeze["status"] == "TENDER_FREEZE / ROLLOVER"
    assert c_freeze["days_to_expiry"] == 3


def test_converter_cli_e2e(tmp_path: Path) -> None:
    """Verify CLI end-to-end conversion generates clean Parquet, CSV, and JSON audit files."""
    from aureus_rv.cli import main_convert_bhavcopy

    csv_in = tmp_path / "sample_bhavcopy.csv"
    raw_df = pd.DataFrame(
        {
            "Date": ["01 Apr 2025"],
            "Symbol": ["GOLDTEN"],
            "Expiry Date": ["28APR2025"],
            "Open": [72000.0],
            "High": [72400.0],
            "Low": [71900.0],
            "Close": [72200.0],
            "Volume(Lots)": [500],
            "Open Interest(Lots)": [1200],
        }
    )
    raw_df.to_csv(csv_in, index=False)
    out_dir = tmp_path / "converted_out"

    rc = main_convert_bhavcopy(["--input", str(csv_in), "--output-dir", str(out_dir)])
    assert rc == 0

    assert (out_dir / "sample_bhavcopy_converted.parquet").exists()
    assert (out_dir / "sample_bhavcopy_converted.csv").exists()
    assert (out_dir / "sample_bhavcopy_conversion_report.json").exists()
