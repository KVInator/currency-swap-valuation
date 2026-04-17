from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.config import FIG_DPI


def plot_fx_series(df: pd.DataFrame, output_path: str | Path) -> None:
    if "Date" not in df.columns or "fx_rate" not in df.columns:
        raise ValueError("Dataframe must contain 'Date' and 'fx_rate' columns.")

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["Date"], df["fx_rate"])
    ax.set_title("EUR/USD Spot Exchange Rate")
    ax.set_xlabel("Date")
    ax.set_ylabel("FX Rate")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)


def plot_log_return_histogram(df: pd.DataFrame, output_path: str | Path, bins: int = 40) -> None:
    if "log_return" not in df.columns:
        raise ValueError("Dataframe must contain 'log_return' column.")

    returns = df["log_return"].dropna()

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(returns, bins=bins)
    ax.set_title("Distribution of Daily Log Returns")
    ax.set_xlabel("Log Return")
    ax.set_ylabel("Frequency")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)


def plot_sample_fx_path(times, path, output_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(times, path)
    ax.set_title("Sample Simulated EUR/USD Path")
    ax.set_xlabel("Time (Years)")
    ax.set_ylabel("FX Rate")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)


def plot_fair_rate_vs_volatility(vol_df: pd.DataFrame, output_path: str | Path) -> None:
    required_cols = {"fx_volatility", "fair_domestic_fixed_rate"}
    missing = required_cols - set(vol_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(vol_df["fx_volatility"], vol_df["fair_domestic_fixed_rate"], marker="o")
    ax.set_title("Fair Domestic Fixed Rate vs FX Volatility")
    ax.set_xlabel("FX Volatility")
    ax.set_ylabel("Fair Domestic Fixed Rate")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)


def plot_premium_change_pct(vol_df: pd.DataFrame, output_path: str | Path) -> None:
    required_cols = {"fx_volatility", "premium_change_pct_vs_base"}
    missing = required_cols - set(vol_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(vol_df["fx_volatility"], vol_df["premium_change_pct_vs_base"], marker="o")
    ax.set_title("Premium Change (%) vs FX Volatility")
    ax.set_xlabel("FX Volatility")
    ax.set_ylabel("Premium Change vs Base (%)")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)

def plot_risk_adjusted_rate_vs_volatility(vol_df: pd.DataFrame, output_path: str | Path) -> None:
    required_cols = {"fx_volatility", "risk_adjusted_domestic_fixed_rate"}
    missing = required_cols - set(vol_df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(vol_df["fx_volatility"], vol_df["risk_adjusted_domestic_fixed_rate"], marker="o")
    ax.set_title("Risk-Adjusted Domestic Fixed Rate vs FX Volatility")
    ax.set_xlabel("FX Volatility")
    ax.set_ylabel("Risk-Adjusted Domestic Fixed Rate")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_path, dpi=FIG_DPI, bbox_inches="tight")
    plt.close(fig)