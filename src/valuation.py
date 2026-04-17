import numpy as np
import pandas as pd

from src.gk_model import simulate_fx_terminal_rates
from src.rates import build_flat_discount_curve
from src.swap import CurrencySwap


def present_value_deterministic_cashflows(
    cashflows: np.ndarray,
    payment_times: np.ndarray,
    discount_rate: float,
) -> float:
    cashflows = np.asarray(cashflows, dtype=float)
    payment_times = np.asarray(payment_times, dtype=float)

    if len(cashflows) != len(payment_times):
        raise ValueError("cashflows and payment_times must have the same length.")

    discount_factors = np.exp(-discount_rate * payment_times)
    pv = np.sum(cashflows * discount_factors)
    return float(pv)


def present_value_foreign_leg_in_domestic_currency(
    swap: CurrencySwap,
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    fx_volatility: float,
    n_paths: int,
    random_seed: int = 42,
) -> tuple[float, pd.DataFrame]:
    payment_times = swap.payment_times()
    foreign_cashflows = swap.foreign_leg_cashflows()

    simulated_fx = simulate_fx_terminal_rates(
        spot_fx=spot_fx,
        domestic_rate=domestic_rate,
        foreign_rate=foreign_rate,
        volatility=fx_volatility,
        times=payment_times,
        n_paths=n_paths,
        random_seed=random_seed,
    )

    discount_factors = np.exp(-domestic_rate * payment_times)

    pv_contributions = []
    for idx, t in enumerate(payment_times):
        cashflow_foreign = foreign_cashflows[idx]
        fx_at_t = simulated_fx[:, idx]
        domestic_cashflow_paths = cashflow_foreign * fx_at_t
        discounted_paths = domestic_cashflow_paths * discount_factors[idx]

        pv_contributions.append(
            {
                "payment_time_years": float(t),
                "foreign_cashflow": float(cashflow_foreign),
                "mean_fx_at_payment": float(np.mean(fx_at_t)),
                "discount_factor_domestic": float(discount_factors[idx]),
                "expected_discounted_pv_contribution": float(np.mean(discounted_paths)),
            }
        )

    contributions_df = pd.DataFrame(pv_contributions)
    total_pv = float(contributions_df["expected_discounted_pv_contribution"].sum())
    return total_pv, contributions_df


def present_value_domestic_leg(
    swap: CurrencySwap,
    domestic_rate: float,
) -> tuple[float, pd.DataFrame]:
    payment_times = swap.payment_times()
    domestic_cashflows = swap.domestic_leg_cashflows()
    discount_factors = np.exp(-domestic_rate * payment_times)
    discounted_cashflows = domestic_cashflows * discount_factors

    contributions_df = pd.DataFrame(
        {
            "payment_time_years": payment_times,
            "domestic_cashflow": domestic_cashflows,
            "discount_factor_domestic": discount_factors,
            "discounted_pv_contribution": discounted_cashflows,
        }
    )

    total_pv = float(discounted_cashflows.sum())
    return total_pv, contributions_df


def initial_net_exchange_value(
    swap: CurrencySwap,
    spot_fx: float,
) -> float:
    domestic_initial = swap.initial_domestic_principal_exchange()
    foreign_initial = swap.initial_foreign_principal_exchange() * spot_fx
    return float(domestic_initial + foreign_initial)


def value_currency_swap(
    swap: CurrencySwap,
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    fx_volatility: float,
    n_paths: int,
    random_seed: int = 42,
) -> dict:
    pv_domestic_leg, domestic_table = present_value_domestic_leg(
        swap=swap,
        domestic_rate=domestic_rate,
    )

    pv_foreign_leg_domestic, foreign_table = present_value_foreign_leg_in_domestic_currency(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate=domestic_rate,
        foreign_rate=foreign_rate,
        fx_volatility=fx_volatility,
        n_paths=n_paths,
        random_seed=random_seed,
    )

    initial_exchange_value = initial_net_exchange_value(
        swap=swap,
        spot_fx=spot_fx,
    )

    payer_domestic_pv = pv_foreign_leg_domestic + initial_exchange_value - pv_domestic_leg
    receiver_domestic_pv = -payer_domestic_pv

    return {
        "pv_domestic_leg": float(pv_domestic_leg),
        "pv_foreign_leg_in_domestic": float(pv_foreign_leg_domestic),
        "initial_net_exchange_value": float(initial_exchange_value),
        "payer_domestic_pv": float(payer_domestic_pv),
        "receiver_domestic_pv": float(receiver_domestic_pv),
        "domestic_leg_table": domestic_table,
        "foreign_leg_table": foreign_table,
    }


def fair_domestic_fixed_rate(
    swap: CurrencySwap,
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    fx_volatility: float,
    n_paths: int,
    random_seed: int = 42,
) -> float:
    payment_times = swap.payment_times()
    accrual = swap.accrual_factor()
    discount_factors = np.exp(-domestic_rate * payment_times)

    pv_foreign_leg_domestic, _ = present_value_foreign_leg_in_domestic_currency(
        swap=swap,
        spot_fx=spot_fx,
        domestic_rate=domestic_rate,
        foreign_rate=foreign_rate,
        fx_volatility=fx_volatility,
        n_paths=n_paths,
        random_seed=random_seed,
    )

    pv_domestic_principal = 0.0
    if swap.exchange_notionals:
        pv_domestic_principal = float(swap.notional_domestic * np.exp(-domestic_rate * payment_times[-1]))

    initial_exchange_value = initial_net_exchange_value(swap=swap, spot_fx=spot_fx)

    annuity = float(np.sum(swap.notional_domestic * accrual * discount_factors))
    if annuity <= 0:
        raise ValueError("Computed annuity must be positive.")

    fair_rate = (pv_foreign_leg_domestic + initial_exchange_value - pv_domestic_principal) / annuity
    return float(fair_rate)


def value_swap_across_vol_scenarios(
    swap: CurrencySwap,
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    volatilities: list[float],
    n_paths: int,
    random_seed: int = 42,
) -> pd.DataFrame:
    rows = []

    for vol in volatilities:
        valuation = value_currency_swap(
            swap=swap,
            spot_fx=spot_fx,
            domestic_rate=domestic_rate,
            foreign_rate=foreign_rate,
            fx_volatility=vol,
            n_paths=n_paths,
            random_seed=random_seed,
        )

        fair_rate = fair_domestic_fixed_rate(
            swap=swap,
            spot_fx=spot_fx,
            domestic_rate=domestic_rate,
            foreign_rate=foreign_rate,
            fx_volatility=vol,
            n_paths=n_paths,
            random_seed=random_seed,
        )

        rows.append(
            {
                "fx_volatility": float(vol),
                "pv_domestic_leg": valuation["pv_domestic_leg"],
                "pv_foreign_leg_in_domestic": valuation["pv_foreign_leg_in_domestic"],
                "initial_net_exchange_value": valuation["initial_net_exchange_value"],
                "payer_domestic_pv": valuation["payer_domestic_pv"],
                "receiver_domestic_pv": valuation["receiver_domestic_pv"],
                "fair_domestic_fixed_rate": float(fair_rate),
            }
        )

    return pd.DataFrame(rows)


def premium_change_pct(base_rate: float, shocked_rate: float) -> float:
    if base_rate == 0:
        raise ValueError("base_rate must be non-zero.")
    return float(100.0 * (shocked_rate - base_rate) / base_rate)


def build_discount_curve_table(
    domestic_rate: float,
    foreign_rate: float,
    maturity_years: int,
    payments_per_year: int,
) -> pd.DataFrame:
    domestic_curve = build_flat_discount_curve(
        rate=domestic_rate,
        maturity_years=maturity_years,
        payments_per_year=payments_per_year,
    )
    foreign_curve = build_flat_discount_curve(
        rate=foreign_rate,
        maturity_years=maturity_years,
        payments_per_year=payments_per_year,
    )

    times = sorted(domestic_curve.keys())

    return pd.DataFrame(
        {
            "payment_time_years": times,
            "domestic_discount_factor": [domestic_curve[t] for t in times],
            "foreign_discount_factor": [foreign_curve[t] for t in times],
        }
    )