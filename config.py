# Underlying + options config
INDICES = {
    "NIFTY":     {"strike_step": 50,  "lot_size": 50},
    "BANKNIFTY": {"strike_step": 100, "lot_size": 15},
}
DEFAULT_INDEX = "BANKNIFTY"   # or "NIFTY"

# Options risk model
OPT_SL_PCT = 0.20   # 20% stop
OPT_TP_PCT = 0.35   # 35% target

# Strategy gate
MIN_CONF = 35

# (Optional) capital mgmt
ACCOUNT_RISK_PER_TRADE = 1000  # ₹ you’re willing to risk per trade
