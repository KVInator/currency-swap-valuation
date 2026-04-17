from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.analytics import extract_key_sensitivity_result, summarize_vol_sensitivity
from src.config import (
    CORR_RD_FX,
    CORR_RD_RF,
    CORR_RF_FX,
    DOMESTIC_CURRENCY,
    DOMESTIC_FIXED_RATE,
    DOMESTIC_RISK_FREE_RATE,
    EUR_VASICEK_KAPPA,
    EUR_VASICEK_SIGMA,
    EUR_VASICEK_THETA,
    FOREIGN_CURRENCY,
    FOREIGN_FIXED_RATE,
    FOREIGN_RISK_FREE_RATE,
    FX_SERIES_NAME,
    MONTE_CARLO_PATHS,
    NOTIONAL_DOMESTIC,
    RANDOM_SEED,
    RISK_QUANTILE,
    RATE_SEARCH_MAX,
    RATE_SEARCH_MAX_ITER,
    RATE_SEARCH_MIN,
    RATE_SEARCH_TOL,
    SIMULATION_STEPS_PER_YEAR,
    SWAP_MATURITY_YEARS,
    PAYMENTS_PER_YEAR,
    TABLES_DIR,
    USD_VASICEK_KAPPA,
    USD_VASICEK_SIGMA,
    USD_VASICEK_THETA,
    VOL_BUMP_ABSOLUTE,
    ensure_directories,
)
from src.market_data import build_fx_dataset
from src.stochastic_model import VasicekParams
from src.swap import create_currency_swap
from src.valuation import value_swap_across_vol_scenarios_stochastic


def main() -> None:
    ensure_directories()

    fx_df, annualized_vol = build_fx_dataset(series_name=FX_SERIES_NAME)
    spot_fx = float(fx_df["fx_rate"].iloc[-1])

    notional_foreign = NOTIONAL_DOMESTIC / spot_fx

    swap = create_currency_swap(
        domestic_currency=DOMESTIC_CURRENCY,
        foreign_currency=FOREIGN_CURRENCY,
        notional_domestic=NOTIONAL_DOMESTIC,
        notional_foreign=notional_foreign,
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

    vol_df = value_swap_across_vol_scenarios_stochastic(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate_0=DOMESTIC_RISK_FREE_RATE,
        foreign_rate_0=FOREIGN_RISK_FREE_RATE,
        volatilities=vol_grid,
        n_paths=MONTE_CARLO_PATHS,
        steps_per_year=SIMULATION_STEPS_PER_YEAR,
        domestic_vasicek=VasicekParams(
            kappa=USD_VASICEK_KAPPA,
            theta=USD_VASICEK_THETA,
            sigma=USD_VASICEK_SIGMA,
        ),
        foreign_vasicek=VasicekParams(
            kappa=EUR_VASICEK_KAPPA,
            theta=EUR_VASICEK_THETA,
            sigma=EUR_VASICEK_SIGMA,
        ),
        corr_rd_rf=CORR_RD_RF,
        corr_rd_fx=CORR_RD_FX,
        corr_rf_fx=CORR_RF_FX,
        risk_quantile=RISK_QUANTILE,
        search_min=RATE_SEARCH_MIN,
        search_max=RATE_SEARCH_MAX,
        search_tol=RATE_SEARCH_TOL,
        search_max_iter=RATE_SEARCH_MAX_ITER,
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