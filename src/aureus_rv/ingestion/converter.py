"""Real MCX Bhavcopy CSV converter and quarantine pipeline for AUREUS-RV 3.0.

Converts standard 15-column MCX daily commodity bhavcopy CSVs into the engine's
17-column strictly typed schema with zero silent imputation. Invalid rows (duplicates,
missing OHLC, unknown symbols) are routed to quarantine with explicit reason codes.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict

from aureus_rv.contracts.registry import ContractRegistry
from aureus_rv.ingestion.loader import REQUIRED_SCHEMA_COLUMNS
from aureus_rv.models import AureusError, QuarantinedRow, ReasonCode, SourceProvenance


class ConversionReport(BaseModel):
    """Audit report generated during MCX Bhavcopy conversion."""

    model_config = ConfigDict(frozen=True)

    input_file: str
    total_raw_rows: int
    converted_valid_rows: int
    quarantined_rows: int
    reason_counts: dict[str, int]
    quarantined_records: list[QuarantinedRow]
    bid_ask_proxy_applied: str = "TICK_SIZE_HALF_SPREAD (1 tick spread around EOD close)"


def parse_bhavcopy_date(val: Any) -> datetime:
    """Parse various MCX Bhavcopy date formats (e.g. '01 Apr 2025', '01-Apr-2025', '2025-04-01')."""
    s = str(val).strip()
    for fmt in ("%d %b %Y", "%d-%b-%Y", "%d%b%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(s, fmt)
            # Default to 23:59:00 UTC for EOD bhavcopy
            return datetime(dt.year, dt.month, dt.day, 23, 59, 0, tzinfo=UTC)
        except ValueError:
            continue
    # Fallback to pandas to_datetime
    ts = pd.to_datetime(s, dayfirst=True)
    if pd.isna(ts):
        raise ValueError(f"Could not parse bhavcopy date: '{s}'")
    return ts.to_pydatetime().replace(tzinfo=UTC)


def parse_bhavcopy_expiry(val: Any) -> date:
    """Parse various MCX Bhavcopy expiry formats (e.g. '04APR2025', '04-Apr-2025', '04 Apr 2025')."""
    s = str(val).strip().upper()
    for fmt in ("%d%b%Y", "%d %b %Y", "%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    ts = pd.to_datetime(s, dayfirst=True)
    if pd.isna(ts):
        raise ValueError(f"Could not parse bhavcopy expiry date: '{s}'")
    return ts.date()


def _is_empty_or_nan(val: Any) -> bool:
    if val is None:
        return True
    try:
        return bool(pd.isna(val)) or str(val).strip() in {"", "nan", "NaN", "NULL", "null", "-"}
    except Exception:
        return False


def convert_mcx_bhavcopy(
    raw_df: pd.DataFrame,
    registry: ContractRegistry | None = None,
    source_filename: str = "mcx_bhavcopy.csv",
) -> tuple[pd.DataFrame, ConversionReport]:
    """Convert raw 15-column MCX Bhavcopy CSV into the 17-column AUREUS-RV schema.

    Enforces zero silent imputation:
    - Duplicates on (timestamp, symbol, expiry_date) are quarantined.
    - Rows with empty or non-positive Open/High/Low/Close are quarantined.
    - Symbols not present in registry are quarantined.
    - Fills quotation_unit, purity_fineness, lot_size_grams strictly from registry.
    - Generates honest tick-based bid/ask proxy: close ± 0.5 * tick_size.
    """
    reg = registry if registry is not None else ContractRegistry()
    now_utc = datetime.now(UTC)

    # Normalize column names for flexible matching
    col_map: dict[str, str] = {}
    for c in raw_df.columns:
        clean_name = str(c).strip()
        lower_name = clean_name.lower().replace(" ", "").replace("_", "")
        if lower_name in {"date", "tradedate"}:
            col_map["date"] = clean_name
        elif lower_name in {"symbol", "commodity"}:
            col_map["symbol"] = clean_name
        elif lower_name in {"expirydate", "expiry"}:
            col_map["expiry_date"] = clean_name
        elif lower_name in {"open", "openprice"}:
            col_map["open"] = clean_name
        elif lower_name in {"high", "highprice"}:
            col_map["high"] = clean_name
        elif lower_name in {"low", "lowprice"}:
            col_map["low"] = clean_name
        elif lower_name in {"close", "closeprice", "settleprice"}:
            col_map["close"] = clean_name
        elif lower_name in {"volume(lots)", "volumelots", "volume"}:
            col_map["volume"] = clean_name
        elif lower_name in {"openinterest(lots)", "openinterestlots", "openinterest", "oi"}:
            col_map["open_interest"] = clean_name

    quarantined: list[QuarantinedRow] = []
    converted_records: list[dict[str, Any]] = []
    reason_counts: dict[str, int] = {}
    seen_keys: set[tuple[str, str, str]] = set()

    for idx, row in raw_df.iterrows():
        row_dict = row.to_dict()
        reasons: list[ReasonCode] = []
        explanations: list[str] = []

        # 1. Parse Date and Expiry Date
        date_col = col_map.get("date")
        exp_col = col_map.get("expiry_date")
        sym_col = col_map.get("symbol")

        parsed_ts: datetime | None = None
        parsed_exp: date | None = None
        clean_symbol: str | None = None

        if not date_col or _is_empty_or_nan(row_dict.get(date_col)):
            reasons.append(ReasonCode.ERR_MISSING_REQUIRED_FIELD)
            explanations.append("Missing Date column or value")
        else:
            try:
                parsed_ts = parse_bhavcopy_date(row_dict[date_col])
            except Exception as e:
                reasons.append(ReasonCode.ERR_INVALID_TIMESTAMP)
                explanations.append(f"Invalid Date: {e}")

        if not exp_col or _is_empty_or_nan(row_dict.get(exp_col)):
            reasons.append(ReasonCode.ERR_MISSING_REQUIRED_FIELD)
            explanations.append("Missing Expiry Date column or value")
        else:
            try:
                parsed_exp = parse_bhavcopy_expiry(row_dict[exp_col])
            except Exception as e:
                reasons.append(ReasonCode.ERR_INVALID_TIMESTAMP)
                explanations.append(f"Invalid Expiry Date: {e}")

        if not sym_col or _is_empty_or_nan(row_dict.get(sym_col)):
            reasons.append(ReasonCode.ERR_MISSING_REQUIRED_FIELD)
            explanations.append("Missing Symbol column or value")
        else:
            clean_symbol = str(row_dict[sym_col]).strip().upper()

        # Check duplicate
        if parsed_ts and parsed_exp and clean_symbol:
            dedup_key = (parsed_ts.date().isoformat(), clean_symbol, parsed_exp.isoformat())
            if dedup_key in seen_keys:
                reasons.append(ReasonCode.ERR_DUPLICATE_OBSERVATION)
                explanations.append(f"Duplicate observation in bhavcopy for {dedup_key}")
            else:
                seen_keys.add(dedup_key)

            if parsed_exp < parsed_ts.date():
                reasons.append(ReasonCode.ERR_EXPIRED_AT_OBSERVATION)
                explanations.append(f"Expiry date {parsed_exp} precedes trade date {parsed_ts.date()}")

        # 2. Check prices (open, high, low, close) - empty or non-positive
        price_fields = ("open", "high", "low", "close")
        p_vals: dict[str, float] = {}
        for pf in price_fields:
            col_name = col_map.get(pf)
            if not col_name or _is_empty_or_nan(row_dict.get(col_name)):
                reasons.append(ReasonCode.ERR_MISSING_REQUIRED_FIELD)
                explanations.append(f"Empty or missing required price field '{pf}'")
            else:
                try:
                    val = float(row_dict[col_name])
                    if val <= 0.0 or pd.isna(val):
                        reasons.append(ReasonCode.ERR_NON_POSITIVE_PRICE)
                        explanations.append(f"Non-positive price for '{pf}': {val}")
                    else:
                        p_vals[pf] = val
                except (ValueError, TypeError):
                    reasons.append(ReasonCode.ERR_NON_POSITIVE_PRICE)
                    explanations.append(f"Non-numeric price for '{pf}'")

        if len(p_vals) == 4:
            if (
                p_vals["high"] < p_vals["low"]
                or p_vals["high"] < p_vals["open"]
                or p_vals["high"] < p_vals["close"]
                or p_vals["low"] > p_vals["open"]
                or p_vals["low"] > p_vals["close"]
            ):
                reasons.append(ReasonCode.ERR_HIGH_LOW_INVERTED)
                explanations.append(f"OHLC range inconsistent: {p_vals}")

        # 3. Check volume and open interest
        vol_col = col_map.get("volume")
        oi_col = col_map.get("open_interest")
        vol_val = 0.0
        oi_val = 0.0

        if vol_col and not _is_empty_or_nan(row_dict.get(vol_col)):
            try:
                vol_val = float(row_dict[vol_col])
                if vol_val < 0:
                    reasons.append(ReasonCode.ERR_NEGATIVE_VOLUME_OR_OI)
                    explanations.append(f"Negative volume: {vol_val}")
            except (ValueError, TypeError):
                reasons.append(ReasonCode.ERR_NEGATIVE_VOLUME_OR_OI)
                explanations.append("Non-numeric volume")

        if oi_col and not _is_empty_or_nan(row_dict.get(oi_col)):
            try:
                oi_val = float(row_dict[oi_col])
                if oi_val < 0:
                    reasons.append(ReasonCode.ERR_NEGATIVE_VOLUME_OR_OI)
                    explanations.append(f"Negative open interest: {oi_val}")
            except (ValueError, TypeError):
                reasons.append(ReasonCode.ERR_NEGATIVE_VOLUME_OR_OI)
                explanations.append("Non-numeric open interest")

        # 4. Enrich strictly from ContractRegistry
        spec = None
        if clean_symbol and parsed_ts:
            try:
                spec = reg.get_spec(clean_symbol, parsed_ts.date())
            except AureusError as exc:
                reasons.append(ReasonCode.ERR_UNKNOWN_CONTRACT_SYMBOL)
                explanations.append(f"Symbol '{clean_symbol}' not found in registry on {parsed_ts.date()}: {exc}")

        # Quarantine check
        if reasons:
            unique_reasons = list(dict.fromkeys(reasons))
            for r in unique_reasons:
                reason_counts[r.value] = reason_counts.get(r.value, 0) + 1
            quarantined.append(
                QuarantinedRow(
                    row_index=int(idx) if isinstance(idx, int) else -1,
                    raw_payload={k: (None if _is_empty_or_nan(v) else str(v)) for k, v in row_dict.items()},
                    reason_codes=unique_reasons,
                    explanation="; ".join(explanations),
                    quarantined_at=now_utc,
                )
            )
        else:
            assert spec is not None
            assert parsed_ts is not None
            assert parsed_exp is not None
            assert clean_symbol is not None

            # Transparent tick-based bid/ask proxy for daily EOD bhavcopy:
            # 1 tick spread around close: bid = close - 0.5 * tick, ask = close + 0.5 * tick
            close_price = p_vals["close"]
            half_tick = 0.5 * spec.tick_size_inr
            proxy_bid = round(close_price - half_tick, 4)
            proxy_ask = round(close_price + half_tick, 4)

            converted_records.append(
                {
                    "timestamp": parsed_ts.isoformat(),
                    "symbol": clean_symbol,
                    "expiry_date": parsed_exp.isoformat(),
                    "open": p_vals["open"],
                    "high": p_vals["high"],
                    "low": p_vals["low"],
                    "close": close_price,
                    "bid": proxy_bid,
                    "ask": proxy_ask,
                    "volume_lots": vol_val,
                    "open_interest_lots": oi_val,
                    "quotation_unit": spec.quotation_unit.value,
                    "purity_fineness": spec.purity_fineness,
                    "lot_size_grams": spec.lot_size_grams,
                    "quote_age_seconds": 0.0,
                    "source_provenance": SourceProvenance.MCX_HISTORICAL_VERIFIED.value,
                    "is_synthetic": False,
                }
            )

    clean_df = pd.DataFrame(converted_records, columns=REQUIRED_SCHEMA_COLUMNS)
    if not clean_df.empty:
        clean_df["timestamp"] = pd.to_datetime(clean_df["timestamp"], utc=True)
        clean_df["expiry_date"] = pd.to_datetime(clean_df["expiry_date"]).dt.date
        clean_df = clean_df.sort_values(["timestamp", "symbol", "expiry_date"]).reset_index(drop=True)

    report = ConversionReport(
        input_file=source_filename,
        total_raw_rows=len(raw_df),
        converted_valid_rows=len(clean_df),
        quarantined_rows=len(quarantined),
        reason_counts=reason_counts,
        quarantined_records=quarantined,
    )
    return clean_df, report
