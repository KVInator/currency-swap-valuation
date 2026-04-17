import numpy as np


def simulate_fx_terminal_rates(
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    volatility: float,
    times: np.ndarray,
    n_paths: int,
    random_seed: int = 42,
) -> np.ndarray:
    if spot_fx <= 0:
        raise ValueError("spot_fx must be positive.")
    if volatility < 0:
        raise ValueError("volatility must be non-negative.")
    if n_paths <= 0:
        raise ValueError("n_paths must be positive.")

    rng = np.random.default_rng(random_seed)
    times = np.asarray(times, dtype=float)

    z = rng.standard_normal(size=(n_paths, len(times)))
    drift = (domestic_rate - foreign_rate - 0.5 * volatility**2) * times
    diffusion = volatility * np.sqrt(times) * z

    terminal_rates = spot_fx * np.exp(drift + diffusion)
    return terminal_rates


def expected_fx_forward(
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    time_years: float,
) -> float:
    if spot_fx <= 0:
        raise ValueError("spot_fx must be positive.")
    if time_years < 0:
        raise ValueError("time_years must be non-negative.")

    return float(spot_fx * np.exp((domestic_rate - foreign_rate) * time_years))


def simulate_single_fx_path(
    spot_fx: float,
    domestic_rate: float,
    foreign_rate: float,
    volatility: float,
    maturity_years: float,
    steps_per_year: int = 252,
    random_seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    if maturity_years <= 0:
        raise ValueError("maturity_years must be positive.")
    if steps_per_year <= 0:
        raise ValueError("steps_per_year must be positive.")

    rng = np.random.default_rng(random_seed)
    n_steps = int(np.ceil(maturity_years * steps_per_year))
    dt = maturity_years / n_steps

    times = np.linspace(0.0, maturity_years, n_steps + 1)
    path = np.empty(n_steps + 1, dtype=float)
    path[0] = spot_fx

    drift = domestic_rate - foreign_rate

    for i in range(1, n_steps + 1):
        z = rng.standard_normal()
        path[i] = path[i - 1] * np.exp((drift - 0.5 * volatility**2) * dt + volatility * np.sqrt(dt) * z)

    return times, path