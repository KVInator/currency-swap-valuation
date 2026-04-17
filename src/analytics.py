import pandas as pd

from src.valuation import premium_change_pct


def summarize_base_valuation(valuation_result: dict, fair_rate: float) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "pv_domestic_leg": valuation_result["pv_domestic_leg"],
                "pv_foreign_leg_in_domestic": valuation_result["pv_foreign_leg_in_domestic"],
                "initial_net_exchange_value": valuation_result["initial_net_exchange_value"],
                "payer_domestic_pv": valuation_result["payer_domestic_pv"],
                "receiver_domestic_pv": valuation_result["receiver_domestic_pv"],
                "fair_domestic_fixed_rate": fair_rate,
            }
        ]
    )


def summarize_vol_sensitivity(vol_df: pd.DataFrame) -> pd.DataFrame:
    if vol_df.shape[0] < 2:
        raise ValueError("vol_df must contain at least two rows.")

    out = vol_df.copy().sort_values("fx_volatility").reset_index(drop=True)
    base_rate = float(out.loc[0, "fair_domestic_fixed_rate"])

    out["premium_change_pct_vs_base"] = out["fair_domestic_fixed_rate"].apply(
        lambda x: premium_change_pct(base_rate, float(x))
    )
    out["premium_change_bps_vs_base"] = (out["fair_domestic_fixed_rate"] - base_rate) * 10_000.0

    return out


def extract_key_sensitivity_result(vol_df: pd.DataFrame) -> dict:
    if vol_df.shape[0] < 2:
        raise ValueError("vol_df must contain at least two rows.")

    ordered = vol_df.sort_values("fx_volatility").reset_index(drop=True)

    base_vol = float(ordered.loc[0, "fx_volatility"])
    shocked_vol = float(ordered.loc[ordered.index[-1], "fx_volatility"])

    base_rate = float(ordered.loc[0, "fair_domestic_fixed_rate"])
    shocked_rate = float(ordered.loc[ordered.index[-1], "fair_domestic_fixed_rate"])

    return {
        "base_volatility": base_vol,
        "shocked_volatility": shocked_vol,
        "base_fair_rate": base_rate,
        "shocked_fair_rate": shocked_rate,
        "premium_change_pct": premium_change_pct(base_rate, shocked_rate),
        "premium_change_bps": (shocked_rate - base_rate) * 10_000.0,
    }