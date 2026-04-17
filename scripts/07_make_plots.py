from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.analytics import summarize_vol_sensitivity
from src.config import FIGURES_DIR, FX_SERIES_NAME, RANDOM_SEED, TABLES_DIR, ensure_directories
from src.gk_model import simulate_single_fx_path
from src.market_data import build_fx_dataset
from src.plots import (
    plot_fair_rate_vs_volatility,
    plot_fx_series,
    plot_log_return_histogram,
    plot_premium_change_pct,
    plot_risk_adjusted_rate_vs_volatility,
    plot_sample_fx_path,
)


def main() -> None:
    ensure_directories()

    fx_df, annualized_vol = build_fx_dataset(series_name=FX_SERIES_NAME)
    spot_fx = float(fx_df["fx_rate"].iloc[-1])

    plot_fx_series(fx_df, FIGURES_DIR / "eurusd_spot_series.png")
    plot_log_return_histogram(fx_df, FIGURES_DIR / "eurusd_log_return_histogram.png")

    times, path = simulate_single_fx_path(
        spot_fx=spot_fx,
        domestic_rate=0.04,
        foreign_rate=0.025,
        volatility=annualized_vol,
        maturity_years=10.0,
        steps_per_year=252,
        random_seed=RANDOM_SEED,
    )
    plot_sample_fx_path(times, path, FIGURES_DIR / "sample_simulated_fx_path.png")

    vol_df_path = TABLES_DIR / "vol_sensitivity_summary.csv"
    if vol_df_path.exists():
        import pandas as pd

        vol_df = pd.read_csv(vol_df_path)
        vol_df = summarize_vol_sensitivity(vol_df)
        plot_fair_rate_vs_volatility(vol_df, FIGURES_DIR / "fair_rate_vs_volatility.png")
        plot_risk_adjusted_rate_vs_volatility(vol_df, FIGURES_DIR / "risk_adjusted_rate_vs_volatility.png")
        plot_premium_change_pct(vol_df, FIGURES_DIR / "premium_change_pct_vs_volatility.png")
        print("All plots generated, including stochastic sensitivity plots.")
    else:
        print("Base plots generated. Run 06_run_vol_sensitivity.py before generating sensitivity plots.")

    print(f"Figures saved to: {FIGURES_DIR}")


if __name__ == "__main__":
    main()