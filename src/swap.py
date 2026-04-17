from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.rates import build_payment_times, year_fraction


@dataclass
class CurrencySwap:
    domestic_currency: str
    foreign_currency: str
    notional_domestic: float
    notional_foreign: float
    domestic_fixed_rate: float
    foreign_fixed_rate: float
    maturity_years: int
    payments_per_year: int
    exchange_notionals: bool = True

    def payment_times(self) -> np.ndarray:
        return build_payment_times(
            maturity_years=self.maturity_years,
            payments_per_year=self.payments_per_year,
        )

    def accrual_factor(self) -> float:
        return year_fraction(self.payments_per_year)

    def domestic_coupon_cashflows(self) -> np.ndarray:
        accrual = self.accrual_factor()
        times = self.payment_times()
        coupon = self.notional_domestic * self.domestic_fixed_rate * accrual
        return np.full(shape=len(times), fill_value=coupon, dtype=float)

    def foreign_coupon_cashflows(self) -> np.ndarray:
        accrual = self.accrual_factor()
        times = self.payment_times()
        coupon = self.notional_foreign * self.foreign_fixed_rate * accrual
        return np.full(shape=len(times), fill_value=coupon, dtype=float)

    def domestic_principal_cashflows(self) -> np.ndarray:
        times = self.payment_times()
        principal = np.zeros(len(times), dtype=float)
        if self.exchange_notionals:
            principal[-1] = self.notional_domestic
        return principal

    def foreign_principal_cashflows(self) -> np.ndarray:
        times = self.payment_times()
        principal = np.zeros(len(times), dtype=float)
        if self.exchange_notionals:
            principal[-1] = self.notional_foreign
        return principal

    def domestic_leg_cashflows(self) -> np.ndarray:
        return self.domestic_coupon_cashflows() + self.domestic_principal_cashflows()

    def foreign_leg_cashflows(self) -> np.ndarray:
        return self.foreign_coupon_cashflows() + self.foreign_principal_cashflows()

    def initial_domestic_principal_exchange(self) -> float:
        if not self.exchange_notionals:
            return 0.0
        return -self.notional_domestic

    def initial_foreign_principal_exchange(self) -> float:
        if not self.exchange_notionals:
            return 0.0
        return self.notional_foreign

    def cashflow_table(self) -> pd.DataFrame:
        times = self.payment_times()
        table = pd.DataFrame(
            {
                "payment_time_years": times,
                "domestic_coupon": self.domestic_coupon_cashflows(),
                "domestic_principal": self.domestic_principal_cashflows(),
                "domestic_total": self.domestic_leg_cashflows(),
                "foreign_coupon": self.foreign_coupon_cashflows(),
                "foreign_principal": self.foreign_principal_cashflows(),
                "foreign_total": self.foreign_leg_cashflows(),
            }
        )
        return table


def create_currency_swap(
    domestic_currency: str,
    foreign_currency: str,
    notional_domestic: float,
    notional_foreign: float,
    domestic_fixed_rate: float,
    foreign_fixed_rate: float,
    maturity_years: int,
    payments_per_year: int,
    exchange_notionals: bool = True,
) -> CurrencySwap:
    return CurrencySwap(
        domestic_currency=domestic_currency,
        foreign_currency=foreign_currency,
        notional_domestic=notional_domestic,
        notional_foreign=notional_foreign,
        domestic_fixed_rate=domestic_fixed_rate,
        foreign_fixed_rate=foreign_fixed_rate,
        maturity_years=maturity_years,
        payments_per_year=payments_per_year,
        exchange_notionals=exchange_notionals,
    )