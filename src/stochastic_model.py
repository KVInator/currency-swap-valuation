from dataclasses import dataclass

import numpy as np


@dataclass
class VasicekParams:
    kappa: float
    theta: float
    sigma: float


def build_correlation_matrix(
    corr_rd_rf: float,
    corr_rd_fx: float,
    corr_rf_fx: float,
) -> np.ndarray:
    corr = np.array(
        [
            [1.0, corr_rd_rf, corr_rd_fx],
            [corr_rd_rf, 1.0, corr_rf_fx],
            [corr_rd_fx, corr_rf_fx, 1.0],
        ],
        dtype=float,
    )

    eigvals = np.linalg.eigvalsh(corr)
    if np.any(eigvals <= 0):
        raise ValueError("Correlation matrix must be positive definite.")

    return corr


def simulate_joint_market_paths(
    spot_fx: float,
    domestic_rate_0: float,
    foreign_rate_0: float,
    fx_volatility: float,
    maturity_years: float,
    n_paths: int,
    steps_per_year: int,
    domestic_vasicek: VasicekParams,
    foreign_vasicek: VasicekParams,
    corr_rd_rf: float,
    corr_rd_fx: float,
    corr_rf_fx: float,
    random_seed: int = 42,
) -> dict[str, np.ndarray]:
    if spot_fx <= 0:
        raise ValueError("spot_fx must be positive.")
    if fx_volatility < 0:
        raise ValueError("fx_volatility must be non-negative.")
    if maturity_years <= 0:
        raise ValueError("maturity_years must be positive.")
    if n_paths <= 0:
        raise ValueError("n_paths must be positive.")
    if steps_per_year <= 0:
        raise ValueError("steps_per_year must be positive.")

    rng = np.random.default_rng(random_seed)

    n_steps = int(np.ceil(maturity_years * steps_per_year))
    dt = maturity_years / n_steps
    sqrt_dt = np.sqrt(dt)

    times = np.linspace(0.0, maturity_years, n_steps + 1)

    rd_paths = np.empty((n_paths, n_steps + 1), dtype=float)
    rf_paths = np.empty((n_paths, n_steps + 1), dtype=float)
    log_fx_paths = np.empty((n_paths, n_steps + 1), dtype=float)
    domestic_discount_paths = np.empty((n_paths, n_steps + 1), dtype=float)

    rd_paths[:, 0] = domestic_rate_0
    rf_paths[:, 0] = foreign_rate_0
    log_fx_paths[:, 0] = np.log(spot_fx)
    domestic_discount_paths[:, 0] = 1.0

    corr = build_correlation_matrix(
        corr_rd_rf=corr_rd_rf,
        corr_rd_fx=corr_rd_fx,
        corr_rf_fx=corr_rf_fx,
    )
    chol = np.linalg.cholesky(corr)

    for step in range(n_steps):
        z = rng.standard_normal(size=(n_paths, 3))
        correlated_z = z @ chol.T

        z_rd = correlated_z[:, 0]
        z_rf = correlated_z[:, 1]
        z_fx = correlated_z[:, 2]

        rd_t = rd_paths[:, step]
        rf_t = rf_paths[:, step]
        log_fx_t = log_fx_paths[:, step]

        rd_next = (
            rd_t
            + domestic_vasicek.kappa * (domestic_vasicek.theta - rd_t) * dt
            + domestic_vasicek.sigma * sqrt_dt * z_rd
        )

        rf_next = (
            rf_t
            + foreign_vasicek.kappa * (foreign_vasicek.theta - rf_t) * dt
            + foreign_vasicek.sigma * sqrt_dt * z_rf
        )

        log_fx_next = (
            log_fx_t
            + (rd_t - rf_t - 0.5 * fx_volatility**2) * dt
            + fx_volatility * sqrt_dt * z_fx
        )

        rd_paths[:, step + 1] = rd_next
        rf_paths[:, step + 1] = rf_next
        log_fx_paths[:, step + 1] = log_fx_next
        domestic_discount_paths[:, step + 1] = (
            domestic_discount_paths[:, step] * np.exp(-rd_t * dt)
        )

    fx_paths = np.exp(log_fx_paths)

    return {
        "times": times,
        "rd_paths": rd_paths,
        "rf_paths": rf_paths,
        "fx_paths": fx_paths,
        "domestic_discount_paths": domestic_discount_paths,
    }


def payment_indices_from_times(
    time_grid: np.ndarray,
    payment_times: np.ndarray,
) -> np.ndarray:
    indices = np.searchsorted(time_grid, payment_times)
    indices = np.clip(indices, 0, len(time_grid) - 1)
    return indices.astype(int)


def extract_path_values_at_payment_times(
    path_matrix: np.ndarray,
    payment_indices: np.ndarray,
) -> np.ndarray:
    return path_matrix[:, payment_indices]


def summarize_terminal_fx_distribution(fx_paths: np.ndarray) -> dict[str, float]:
    terminal_fx = fx_paths[:, -1]
    return {
        "terminal_fx_mean": float(np.mean(terminal_fx)),
        "terminal_fx_std": float(np.std(terminal_fx, ddof=1)),
        "terminal_fx_p05": float(np.quantile(terminal_fx, 0.05)),
        "terminal_fx_p50": float(np.quantile(terminal_fx, 0.50)),
        "terminal_fx_p95": float(np.quantile(terminal_fx, 0.95)),
    }