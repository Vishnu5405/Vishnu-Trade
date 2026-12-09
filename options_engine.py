# options_engine.py
from dataclasses import dataclass
from math import floor
from datetime import datetime
from typing import Literal

IndexName = Literal["NIFTY", "BANKNIFTY"]

@dataclass
class OptionPlan:
    index: IndexName
    direction: Literal["BUY","SELL"]
    strike: int
    opt_type: Literal["CE","PE"]
    lots: int
    entry_premium: float
    sl_premium: float
    tp_premium: float
    confidence: int
    reasons: list[str]
    symbol_hint: str  # human-friendly symbol text

def round_to_step(price: float, step: int) -> int:
    # ATM = nearest step
    return int(round(price / step) * step)

def pick_option(index: IndexName, ltp: float, signal: str, strike_step: int) -> tuple[int, str]:
    strike = round_to_step(ltp, strike_step)
    if signal == "BUY":
        return strike, "CE"
    elif signal == "SELL":
        return strike, "PE"
    return strike, "CE"  # default, though No Trade will be filtered earlier

def plan_option_trade(
    index: IndexName,
    signal: str,
    underlying_ltp: float,
    confidence: int,
    reasons: list[str],
    entry_premium: float,
    lot_size: int,
    sl_pct: float,
    tp_pct: float,
    strike_step: int,
) -> OptionPlan:
    strike, opt_type = pick_option(index, underlying_ltp, signal, strike_step)
    sl_prem = entry_premium * (1 - sl_pct)
    tp_prem = entry_premium * (1 + tp_pct)

    # lots will be computed outside using capital risk if needed; default 1
    lots = 1

    # Very simple human-friendly symbol hint (for weekly/current expiry)
    # Example: BANKNIFTY 46500 CE (current week)
    symbol_hint = f"{index} {strike} {opt_type} (ATM)"

    return OptionPlan(
        index=index,
        direction=signal,
        strike=strike,
        opt_type=opt_type,
        lots=lots,
        entry_premium=round(entry_premium, 2),
        sl_premium=round(sl_prem, 2),
        tp_premium=round(tp_prem, 2),
        confidence=int(confidence),
        reasons=reasons,
        symbol_hint=symbol_hint,
    )

def lots_by_risk(account_risk_rs: float, entry_premium: float, lot_size: int, sl_pct: float) -> int:
    # Risk per lot = entry_premium * sl_pct * lot_size
    risk_per_lot = entry_premium * sl_pct * lot_size
    if risk_per_lot <= 0:
        return 0
    return max(0, floor(account_risk_rs / risk_per_lot))
