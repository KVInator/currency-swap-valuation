from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data

from src.analytics import summarize_base_valuation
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
    ensure_directories,
)
from src.market_data import build_fx_dataset
from src.swap import create_currency_swap
from src.valuation import fair_domestic_fixed_rate, value_currency_swap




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

    valuation_result = value_currency_swap(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate=DOMESTIC_RISK_FREE_RATE,
        foreign_rate=FOREIGN_RISK_FREE_RATE,
        fx_volatility=annualized_vol,
        n_paths=MONTE_CARLO_PATHS,
        random_seed=RANDOM_SEED,
    )

    fair_rate = fair_domestic_fixed_rate(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate=DOMESTIC_RISK_FREE_RATE,
        foreign_rate=FOREIGN_RISK_FREE_RATE,
        fx_volatility=annualized_vol,
        n_paths=MONTE_CARLO_PATHS,
        random_seed=RANDOM_SEED,
    )

    summary_df = summarize_base_valuation(valuation_result, fair_rate)

    summary_path = TABLES_DIR / "base_valuation_summary.csv"
    domestic_table_path = TABLES_DIR / "domestic_leg_valuation.csv"
    foreign_table_path = TABLES_DIR / "foreign_leg_valuation.csv"

    summary_df.to_csv(summary_path, index=False)
    valuation_result["domestic_leg_table"].to_csv(domestic_table_path, index=False)
    valuation_result["foreign_leg_table"].to_csv(foreign_table_path, index=False)

    print(summary_df.T)
    print(f"\nSpot FX used: {spot_fx:.6f}")
    print(f"Annualized FX volatility used: {annualized_vol:.6f}")
    print(f"Saved summary to: {summary_path}")


if __name__ == "__main__":
    main()