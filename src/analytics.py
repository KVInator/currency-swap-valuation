import pandas as pd

from src.valuation import summarize_pv_distribution


def premium_change_pct(base_rate: float, shocked_rate: float) -> float:
    if base_rate == 0:
        raise ValueError("base_rate must be non-zero.")
    return float(100.0 * (shocked_rate - base_rate) / base_rate)


def summarize_base_valuation(result: dict) -> pd.DataFrame:
    contract_summary = result["contract_receiver_pv_summary"]
    risk_adjusted_summary = result["risk_adjusted_receiver_pv_summary"]

    return pd.DataFrame(
        [
            {
                "spot_fx": result["spot_fx"],
                "fx_volatility": result["fx_volatility"],
                "contract_domestic_fixed_rate": result["contract_domestic_fixed_rate"],
                "initial_exchange_value_receiver": result["initial_exchange_value_receiver"],
                "contract_pv_mean_receiver": contract_summary["pv_mean"],
                "contract_pv_std_receiver": contract_summary["pv_std"],
                "contract_pv_p05_receiver": contract_summary["pv_p05"],
                "fair_domestic_fixed_rate": result["fair_domestic_fixed_rate"],
                "risk_adjusted_domestic_fixed_rate": result["risk_adjusted_domestic_fixed_rate"],
                "risk_premium_bps": result["risk_premium_bps"],
                "risk_adjusted_pv_mean_receiver": risk_adjusted_summary["pv_mean"],
                "risk_adjusted_pv_p05_receiver": risk_adjusted_summary["pv_p05"],
            }
        ]
    )


def summarize_vol_sensitivity(vol_df: pd.DataFrame) -> pd.DataFrame:
    if vol_df.shape[0] < 2:
        raise ValueError("vol_df must contain at least two rows.")

    out = vol_df.copy().sort_values("fx_volatility").reset_index(drop=True)

    base_fair_rate = float(out.loc[0, "fair_domestic_fixed_rate"])
    base_risk_adjusted_rate = float(out.loc[0, "risk_adjusted_domestic_fixed_rate"])

    out["fair_rate_change_pct_vs_base"] = out["fair_domestic_fixed_rate"].apply(
        lambda x: premium_change_pct(base_fair_rate, float(x))
    )
    out["fair_rate_change_bps_vs_base"] = (
        out["fair_domestic_fixed_rate"] - base_fair_rate
    ) * 10_000.0

    out["risk_adjusted_premium_change_pct_vs_base"] = out["risk_adjusted_domestic_fixed_rate"].apply(
        lambda x: premium_change_pct(base_risk_adjusted_rate, float(x))
    )
    out["risk_adjusted_premium_change_bps_vs_base"] = (
        out["risk_adjusted_domestic_fixed_rate"] - base_risk_adjusted_rate
    ) * 10_000.0

    out["premium_change_pct_vs_base"] = out["risk_adjusted_premium_change_pct_vs_base"]
    out["premium_change_bps_vs_base"] = out["risk_adjusted_premium_change_bps_vs_base"]

    return out


def extract_key_sensitivity_result(vol_df: pd.DataFrame) -> dict:
    if vol_df.shape[0] < 2:
        raise ValueError("vol_df must contain at least two rows.")

    ordered = vol_df.sort_values("fx_volatility").reset_index(drop=True)

    base_vol = float(ordered.loc[0, "fx_volatility"])
    shocked_vol = float(ordered.loc[ordered.index[-1], "fx_volatility"])

    base_rate = float(ordered.loc[0, "risk_adjusted_domestic_fixed_rate"])
    shocked_rate = float(ordered.loc[ordered.index[-1], "risk_adjusted_domestic_fixed_rate"])

    return {
        "base_volatility": base_vol,
        "shocked_volatility": shocked_vol,
        "base_risk_adjusted_rate": base_rate,
        "shocked_risk_adjusted_rate": shocked_rate,
        "premium_change_pct": premium_change_pct(base_rate, shocked_rate),
        "premium_change_bps": (shocked_rate - base_rate) * 10_000.0,
    }