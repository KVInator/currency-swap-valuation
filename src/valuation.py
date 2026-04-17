import numpy as np
import pandas as pd

from src.stochastic_model import (
    VasicekParams,
    extract_path_values_at_payment_times,
    payment_indices_from_times,
    simulate_joint_market_paths,
)


def _foreign_coupon_cashflow_per_payment(swap) -> float:
    return swap.notional_foreign * swap.foreign_fixed_rate * swap.accrual_factor()


def _receiver_initial_exchange_value(
    swap,
    spot_fx: float,
) -> float:
    if not swap.exchange_notionals:
        return 0.0
    return float(swap.notional_domestic - swap.notional_foreign * spot_fx)


def build_pathwise_receiver_pv_components(
    swap,
    market_paths: dict[str, np.ndarray],
    spot_fx: float,
) -> dict[str, np.ndarray | float]:
    payment_times = swap.payment_times()
    payment_indices = payment_indices_from_times(market_paths["times"], payment_times)

    df_payments = extract_path_values_at_payment_times(
        market_paths["domestic_discount_paths"],
        payment_indices,
    )
    fx_payments = extract_path_values_at_payment_times(
        market_paths["fx_paths"],
        payment_indices,
    )

    accrual = swap.accrual_factor()
    domestic_annuity_paths = swap.notional_domestic * accrual * np.sum(df_payments, axis=1)

    domestic_principal_pv_paths = np.zeros(df_payments.shape[0], dtype=float)
    foreign_principal_pv_paths = np.zeros(df_payments.shape[0], dtype=float)

    if swap.exchange_notionals:
        domestic_principal_pv_paths = swap.notional_domestic * df_payments[:, -1]
        foreign_principal_pv_paths = swap.notional_foreign * fx_payments[:, -1] * df_payments[:, -1]

    foreign_coupon_cashflow = _foreign_coupon_cashflow_per_payment(swap)
    foreign_coupon_pv_paths = foreign_coupon_cashflow * np.sum(fx_payments * df_payments, axis=1)

    initial_exchange_value = _receiver_initial_exchange_value(
        swap=swap,
        spot_fx=spot_fx,
    )

    base_pv_without_domestic_coupon_paths = (
        initial_exchange_value
        + domestic_principal_pv_paths
        - foreign_coupon_pv_paths
        - foreign_principal_pv_paths
    )

    return {
        "payment_times": payment_times,
        "payment_indices": payment_indices,
        "df_payments": df_payments,
        "fx_payments": fx_payments,
        "accrual": float(accrual),
        "foreign_coupon_cashflow": float(foreign_coupon_cashflow),
        "domestic_annuity_paths": domestic_annuity_paths,
        "domestic_principal_pv_paths": domestic_principal_pv_paths,
        "foreign_coupon_pv_paths": foreign_coupon_pv_paths,
        "foreign_principal_pv_paths": foreign_principal_pv_paths,
        "initial_exchange_value": float(initial_exchange_value),
        "base_pv_without_domestic_coupon_paths": base_pv_without_domestic_coupon_paths,
    }


def receiver_pv_paths_from_fixed_rate(
    components: dict[str, np.ndarray | float],
    domestic_fixed_rate: float,
) -> np.ndarray:
    annuity_paths = np.asarray(components["domestic_annuity_paths"], dtype=float)
    base_paths = np.asarray(components["base_pv_without_domestic_coupon_paths"], dtype=float)
    return base_paths + domestic_fixed_rate * annuity_paths


def summarize_pv_distribution(
    pv_paths: np.ndarray,
    risk_quantile: float = 0.05,
) -> dict[str, float]:
    pv_paths = np.asarray(pv_paths, dtype=float)

    return {
        "pv_mean": float(np.mean(pv_paths)),
        "pv_std": float(np.std(pv_paths, ddof=1)),
        "pv_min": float(np.min(pv_paths)),
        "pv_p05": float(np.quantile(pv_paths, 0.05)),
        "pv_p50": float(np.quantile(pv_paths, 0.50)),
        "pv_p95": float(np.quantile(pv_paths, 0.95)),
        "pv_quantile_selected": float(np.quantile(pv_paths, risk_quantile)),
    }


def fair_domestic_fixed_rate_stochastic(
    components: dict[str, np.ndarray | float],
) -> float:
    annuity_paths = np.asarray(components["domestic_annuity_paths"], dtype=float)
    base_paths = np.asarray(components["base_pv_without_domestic_coupon_paths"], dtype=float)

    mean_annuity = float(np.mean(annuity_paths))
    if mean_annuity <= 0:
        raise ValueError("Mean annuity must be positive.")

    fair_rate = -float(np.mean(base_paths)) / mean_annuity
    return float(fair_rate)


def risk_adjusted_domestic_fixed_rate(
    components: dict[str, np.ndarray | float],
    fair_rate: float,
    risk_quantile: float,
    tail_buffer_multiplier: float,
) -> dict[str, float]:
    if not (0.0 < risk_quantile < 1.0):
        raise ValueError("risk_quantile must lie strictly between 0 and 1.")
    if tail_buffer_multiplier < 0:
        raise ValueError("tail_buffer_multiplier must be non-negative.")

    fair_pv_paths = receiver_pv_paths_from_fixed_rate(
        components=components,
        domestic_fixed_rate=fair_rate,
    )

    tail_pv = float(np.quantile(fair_pv_paths, risk_quantile))
    tail_loss = max(0.0, -tail_pv)

    annuity_paths = np.asarray(components["domestic_annuity_paths"], dtype=float)
    mean_annuity = float(np.mean(annuity_paths))
    if mean_annuity <= 0:
        raise ValueError("Mean annuity must be positive.")

    rate_buffer = tail_buffer_multiplier * tail_loss / mean_annuity
    risk_adjusted_rate = fair_rate + rate_buffer

    return {
        "risk_adjusted_rate": float(risk_adjusted_rate),
        "rate_buffer": float(rate_buffer),
        "tail_loss": float(tail_loss),
        "tail_pv": float(tail_pv),
    }


def build_leg_valuation_tables(
    swap,
    components: dict[str, np.ndarray | float],
    domestic_fixed_rate: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    payment_times = np.asarray(components["payment_times"], dtype=float)
    df_payments = np.asarray(components["df_payments"], dtype=float)
    fx_payments = np.asarray(components["fx_payments"], dtype=float)
    accrual = float(components["accrual"])
    foreign_coupon_cashflow = float(components["foreign_coupon_cashflow"])

    mean_df = np.mean(df_payments, axis=0)
    mean_fx = np.mean(fx_payments, axis=0)
    mean_fx_df = np.mean(fx_payments * df_payments, axis=0)

    domestic_coupon_cashflow = swap.notional_domestic * domestic_fixed_rate * accrual
    domestic_coupon_contrib = domestic_coupon_cashflow * mean_df

    domestic_principal_cashflow = np.zeros_like(payment_times)
    domestic_principal_contrib = np.zeros_like(payment_times)
    foreign_principal_cashflow = np.zeros_like(payment_times)
    foreign_principal_contrib = np.zeros_like(payment_times)

    if swap.exchange_notionals:
        domestic_principal_cashflow[-1] = swap.notional_domestic
        domestic_principal_contrib[-1] = swap.notional_domestic * mean_df[-1]

        foreign_principal_cashflow[-1] = swap.notional_foreign
        foreign_principal_contrib[-1] = swap.notional_foreign * mean_fx_df[-1]

    domestic_table = pd.DataFrame(
        {
            "payment_time_years": payment_times,
            "domestic_coupon_cashflow": domestic_coupon_cashflow,
            "mean_domestic_discount_factor": mean_df,
            "expected_coupon_pv_contribution": domestic_coupon_contrib,
            "domestic_principal_cashflow": domestic_principal_cashflow,
            "expected_principal_pv_contribution": domestic_principal_contrib,
            "expected_total_pv_contribution": domestic_coupon_contrib + domestic_principal_contrib,
        }
    )

    foreign_table = pd.DataFrame(
        {
            "payment_time_years": payment_times,
            "foreign_coupon_cashflow": foreign_coupon_cashflow,
            "mean_fx_at_payment": mean_fx,
            "mean_fx_times_discount_factor": mean_fx_df,
            "expected_coupon_pv_contribution_domestic": foreign_coupon_cashflow * mean_fx_df,
            "foreign_principal_cashflow": foreign_principal_cashflow,
            "expected_principal_pv_contribution_domestic": foreign_principal_contrib,
            "expected_total_pv_contribution_domestic": foreign_coupon_cashflow * mean_fx_df + foreign_principal_contrib,
        }
    )

    return domestic_table, foreign_table


def value_currency_swap_stochastic(
    swap,
    spot_fx: float,
    domestic_rate_0: float,
    foreign_rate_0: float,
    fx_volatility: float,
    n_paths: int,
    steps_per_year: int,
    domestic_vasicek: VasicekParams,
    foreign_vasicek: VasicekParams,
    corr_rd_rf: float,
    corr_rd_fx: float,
    corr_rf_fx: float,
    risk_quantile: float,
    search_min: float,
    search_max: float,
    search_tol: float = 1e-6,
    search_max_iter: int = 60,
    random_seed: int = 42,
    tail_buffer_multiplier: float = 0.03,
) -> dict:
    market_paths = simulate_joint_market_paths(
        spot_fx=spot_fx,
        domestic_rate_0=domestic_rate_0,
        foreign_rate_0=foreign_rate_0,
        fx_volatility=fx_volatility,
        maturity_years=float(swap.maturity_years),
        n_paths=n_paths,
        steps_per_year=steps_per_year,
        domestic_vasicek=domestic_vasicek,
        foreign_vasicek=foreign_vasicek,
        corr_rd_rf=corr_rd_rf,
        corr_rd_fx=corr_rd_fx,
        corr_rf_fx=corr_rf_fx,
        random_seed=random_seed,
    )

    components = build_pathwise_receiver_pv_components(
        swap=swap,
        market_paths=market_paths,
        spot_fx=spot_fx,
    )

    contract_rate = float(swap.domestic_fixed_rate)
    contract_pv_paths = receiver_pv_paths_from_fixed_rate(
        components=components,
        domestic_fixed_rate=contract_rate,
    )
    contract_pv_summary = summarize_pv_distribution(
        pv_paths=contract_pv_paths,
        risk_quantile=risk_quantile,
    )

    fair_rate = fair_domestic_fixed_rate_stochastic(components)

    fair_pv_paths = receiver_pv_paths_from_fixed_rate(
        components=components,
        domestic_fixed_rate=fair_rate,
    )
    fair_pv_summary = summarize_pv_distribution(
        pv_paths=fair_pv_paths,
        risk_quantile=risk_quantile,
    )

    risk_adjusted_result = risk_adjusted_domestic_fixed_rate(
        components=components,
        fair_rate=fair_rate,
        risk_quantile=risk_quantile,
        tail_buffer_multiplier=tail_buffer_multiplier,
    )
    risk_adjusted_rate = float(risk_adjusted_result["risk_adjusted_rate"])

    risk_adjusted_pv_paths = receiver_pv_paths_from_fixed_rate(
        components=components,
        domestic_fixed_rate=risk_adjusted_rate,
    )
    risk_adjusted_pv_summary = summarize_pv_distribution(
        pv_paths=risk_adjusted_pv_paths,
        risk_quantile=risk_quantile,
    )

    domestic_table_contract, foreign_table = build_leg_valuation_tables(
        swap=swap,
        components=components,
        domestic_fixed_rate=contract_rate,
    )

    domestic_table_risk_adjusted, _ = build_leg_valuation_tables(
        swap=swap,
        components=components,
        domestic_fixed_rate=risk_adjusted_rate,
    )

    return {
        "spot_fx": float(spot_fx),
        "fx_volatility": float(fx_volatility),
        "contract_domestic_fixed_rate": contract_rate,
        "contract_receiver_pv_paths": contract_pv_paths,
        "contract_receiver_pv_summary": contract_pv_summary,
        "fair_domestic_fixed_rate": float(fair_rate),
        "fair_receiver_pv_paths": fair_pv_paths,
        "fair_receiver_pv_summary": fair_pv_summary,
        "risk_adjusted_domestic_fixed_rate": float(risk_adjusted_rate),
        "risk_premium_bps": float(risk_adjusted_result["rate_buffer"] * 10_000.0),
        "tail_loss_at_fair_rate": float(risk_adjusted_result["tail_loss"]),
        "tail_pv_at_fair_rate": float(risk_adjusted_result["tail_pv"]),
        "risk_adjusted_receiver_pv_paths": risk_adjusted_pv_paths,
        "risk_adjusted_receiver_pv_summary": risk_adjusted_pv_summary,
        "initial_exchange_value_receiver": float(components["initial_exchange_value"]),
        "domestic_leg_table_contract_rate": domestic_table_contract,
        "domestic_leg_table_risk_adjusted_rate": domestic_table_risk_adjusted,
        "foreign_leg_table": foreign_table,
        "market_paths": market_paths,
        "components": components,
    }


def value_swap_across_vol_scenarios_stochastic(
    swap,
    spot_fx: float,
    domestic_rate_0: float,
    foreign_rate_0: float,
    volatilities: list[float],
    n_paths: int,
    steps_per_year: int,
    domestic_vasicek: VasicekParams,
    foreign_vasicek: VasicekParams,
    corr_rd_rf: float,
    corr_rd_fx: float,
    corr_rf_fx: float,
    risk_quantile: float,
    search_min: float,
    search_max: float,
    search_tol: float = 1e-6,
    search_max_iter: int = 60,
    random_seed: int = 42,
    tail_buffer_multiplier: float = 0.03,
) -> pd.DataFrame:
    rows = []

    for vol in volatilities:
        result = value_currency_swap_stochastic(
            swap=swap,
            spot_fx=spot_fx,
            domestic_rate_0=domestic_rate_0,
            foreign_rate_0=foreign_rate_0,
            fx_volatility=float(vol),
            n_paths=n_paths,
            steps_per_year=steps_per_year,
            domestic_vasicek=domestic_vasicek,
            foreign_vasicek=foreign_vasicek,
            corr_rd_rf=corr_rd_rf,
            corr_rd_fx=corr_rd_fx,
            corr_rf_fx=corr_rf_fx,
            risk_quantile=risk_quantile,
            search_min=search_min,
            search_max=search_max,
            search_tol=search_tol,
            search_max_iter=search_max_iter,
            random_seed=random_seed,
            tail_buffer_multiplier=tail_buffer_multiplier,
        )

        rows.append(
            {
                "fx_volatility": float(vol),
                "contract_domestic_fixed_rate": result["contract_domestic_fixed_rate"],
                "contract_pv_mean": result["contract_receiver_pv_summary"]["pv_mean"],
                "contract_pv_p05": result["contract_receiver_pv_summary"]["pv_p05"],
                "fair_domestic_fixed_rate": result["fair_domestic_fixed_rate"],
                "risk_adjusted_domestic_fixed_rate": result["risk_adjusted_domestic_fixed_rate"],
                "risk_premium_bps": result["risk_premium_bps"],
                "tail_loss_at_fair_rate": result["tail_loss_at_fair_rate"],
            }
        )

    return pd.DataFrame(rows)