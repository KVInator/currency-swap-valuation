import numpy as np
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data
from src.analytics import extract_key_sensitivity_result, summarize_vol_sensitivity
from src.config import (
    DOMESTIC_CURRENCY,
    DOMESTIC_FIXED_RATE,
    DOMESTIC_RISK_FREE_RATE,
    FOREIGN_CURRENCY,
    FOREIGN_FIXED_RATE,
    FOREIGN_RISK_FREE_RATE,
    FX_SERIES_NAME,
    MONTE_CARLO_PATHS,
    NOTIONAL_DOMESTIC,
    NOTIONAL_FOREIGN,
    RANDOM_SEED,
    SWAP_MATURITY_YEARS,
    PAYMENTS_PER_YEAR,
    TABLES_DIR,
    VOL_BUMP_ABSOLUTE,
    ensure_directories,
)
from src.market_data import build_fx_dataset
from src.swap import create_currency_swap
from src.valuation import value_swap_across_vol_scenarios




def main() -> None:
    ensure_directories()

    fx_df, annualized_vol = build_fx_dataset(series_name=FX_SERIES_NAME)
    spot_fx = float(fx_df["fx_rate"].iloc[-1])

    swap = create_currency_swap(
        domestic_currency=DOMESTIC_CURRENCY,
        foreign_currency=FOREIGN_CURRENCY,
        notional_domestic=NOTIONAL_DOMESTIC,
        notional_foreign=NOTIONAL_FOREIGN,
        domestic_fixed_rate=DOMESTIC_FIXED_RATE,
        foreign_fixed_rate=FOREIGN_FIXED_RATE,
        maturity_years=SWAP_MATURITY_YEARS,
        payments_per_year=PAYMENTS_PER_YEAR,
        exchange_notionals=True,
    )

    vol_grid = [
        max(0.001, annualized_vol - 0.02),
        annualized_vol,
        annualized_vol + VOL_BUMP_ABSOLUTE,
    ]
    vol_grid = sorted(set(float(v) for v in vol_grid))

    vol_df = value_swap_across_vol_scenarios(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate=DOMESTIC_RISK_FREE_RATE,
        foreign_rate=FOREIGN_RISK_FREE_RATE,
        volatilities=vol_grid,
        n_paths=MONTE_CARLO_PATHS,
        random_seed=RANDOM_SEED,
    )

    summary_df = summarize_vol_sensitivity(vol_df)
    key_result = extract_key_sensitivity_result(summary_df)

    output_path = TABLES_DIR / "vol_sensitivity_summary.csv"
    summary_df.to_csv(output_path, index=False)

    print(summary_df)
    print("\nKey sensitivity result:")
    for key, value in key_result.items():
        if isinstance(value, float):
            print(f"{key}: {value:.6f}")
        else:
            print(f"{key}: {value}")

    print(f"\nSaved sensitivity summary to: {output_path}")


if __name__ == "__main__":
    main()