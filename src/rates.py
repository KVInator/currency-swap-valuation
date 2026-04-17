import numpy as np


def discount_factor(rate: float, time_years: float) -> float:
    return float(np.exp(-rate * time_years))


def build_payment_times(maturity_years: int, payments_per_year: int) -> np.ndarray:
    if maturity_years <= 0:
        raise ValueError("maturity_years must be positive.")
    if payments_per_year <= 0:
        raise ValueError("payments_per_year must be positive.")

    num_payments = maturity_years * payments_per_year
    return np.array([(i + 1) / payments_per_year for i in range(num_payments)], dtype=float)


def year_fraction(payments_per_year: int) -> float:
    if payments_per_year <= 0:
        raise ValueError("payments_per_year must be positive.")
    return 1.0 / payments_per_year


def build_flat_discount_curve(
    rate: float,
    maturity_years: int,
    payments_per_year: int,
) -> dict[float, float]:
    payment_times = build_payment_times(maturity_years, payments_per_year)
    return {float(t): discount_factor(rate, float(t)) for t in payment_times}


def shocked_rate(base_rate: float, bump_bp: float) -> float:
    return float(base_rate + bump_bp / 10_000.0)