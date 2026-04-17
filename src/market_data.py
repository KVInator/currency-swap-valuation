import numpy as np
import pandas as pd

from src.config import END_DATE, FX_SERIES_NAME, RAW_DATA_DIR, START_DATE, TRADING_DAYS_PER_YEAR


def _standardize_fx_columns(df: pd.DataFrame) -> pd.DataFrame:
    cols = {str(col).strip(): str(col).strip() for col in df.columns}

    date_candidates = ["Date", "DATE", "date"]
    value_candidates = ["DEXUSEU", "fx_rate", "Close", "close", "VALUE", "value"]

    date_col = next((col for col in date_candidates if col in cols), None)
    value_col = next((col for col in value_candidates if col in cols), None)

    if date_col is None:
        raise ValueError("Could not find a date column in the FX data.")
    if value_col is None:
        raise ValueError("Could not find an FX value column in the FX data.")

    out = pd.DataFrame(
        {
            "Date": pd.to_datetime(df[date_col], errors="coerce"),
            "Close": pd.to_numeric(df[value_col], errors="coerce"),
        }
    )

    out = out.dropna(subset=["Date", "Close"]).sort_values("Date").reset_index(drop=True)
    return out


def load_local_fx_data(
    csv_path: str | None = None,
    start_date: str = START_DATE,
    end_date: str = END_DATE,
) -> pd.DataFrame:
    path = RAW_DATA_DIR / "dexuseu.csv" if csv_path is None else csv_path
    df = pd.read_csv(path)
    df = _standardize_fx_columns(df)

    start_ts = pd.to_datetime(start_date)
    end_ts = pd.to_datetime(end_date)

    df = df[(df["Date"] >= start_ts) & (df["Date"] <= end_ts)].copy()
    if df.empty:
        raise ValueError("No observations left after date filtering.")

    return df.reset_index(drop=True)


def download_fx_data(
    ticker: str | None = None,
    start_date: str = START_DATE,
    end_date: str = END_DATE,
) -> pd.DataFrame:
    return load_local_fx_data(start_date=start_date, end_date=end_date)


def save_raw_fx_data(df: pd.DataFrame, series_name: str = FX_SERIES_NAME) -> str:
    output_path = RAW_DATA_DIR / f"{series_name.lower()}_raw.csv"
    df.to_csv(output_path, index=False)
    return str(output_path)


def clean_fx_data(df: pd.DataFrame, series_name: str = FX_SERIES_NAME) -> pd.DataFrame:
    required_cols = {"Date", "Close"}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {sorted(missing_cols)}")

    clean_df = df.copy()
    clean_df["Date"] = pd.to_datetime(clean_df["Date"])
    clean_df = clean_df.sort_values("Date").drop_duplicates(subset="Date")

    clean_df["Close"] = pd.to_numeric(clean_df["Close"], errors="coerce")
    clean_df = clean_df.dropna(subset=["Close"]).reset_index(drop=True)

    clean_df["series"] = series_name
    clean_df = clean_df.rename(columns={"Close": "fx_rate"})

    ordered_cols = ["Date", "series", "fx_rate"]
    extra_cols = [col for col in clean_df.columns if col not in ordered_cols]
    clean_df = clean_df[ordered_cols + extra_cols]

    return clean_df


def add_log_returns(df: pd.DataFrame) -> pd.DataFrame:
    if "fx_rate" not in df.columns:
        raise ValueError("Input dataframe must contain 'fx_rate'.")

    out = df.copy()
    out = out.sort_values("Date").reset_index(drop=True)
    out["log_return"] = np.log(out["fx_rate"] / out["fx_rate"].shift(1))
    return out


def estimate_annualized_volatility(
    df: pd.DataFrame,
    trading_days_per_year: int = TRADING_DAYS_PER_YEAR,
) -> float:
    if "log_return" not in df.columns:
        raise ValueError("Input dataframe must contain 'log_return'.")

    log_returns = df["log_return"].dropna()
    if log_returns.empty:
        raise ValueError("No valid log returns available for volatility estimation.")

    daily_vol = log_returns.std(ddof=1)
    annualized_vol = daily_vol * np.sqrt(trading_days_per_year)
    return float(annualized_vol)


def build_fx_dataset(
    ticker: str | None = None,
    start_date: str = START_DATE,
    end_date: str = END_DATE,
    series_name: str = FX_SERIES_NAME,
) -> tuple[pd.DataFrame, float]:
    raw_df = download_fx_data(ticker=ticker, start_date=start_date, end_date=end_date)
    clean_df = clean_fx_data(raw_df, series_name=series_name)
    returns_df = add_log_returns(clean_df)
    annualized_vol = estimate_annualized_volatility(returns_df)
    return returns_df, annualized_vol


def summarize_fx_data(df: pd.DataFrame) -> pd.DataFrame:
    if "log_return" not in df.columns:
        raise ValueError("Input dataframe must contain 'log_return'.")

    log_returns = df["log_return"].dropna()

    summary = {
        "start_date": df["Date"].min(),
        "end_date": df["Date"].max(),
        "observations": int(df["fx_rate"].notna().sum()),
        "return_observations": int(log_returns.shape[0]),
        "spot_min": float(df["fx_rate"].min()),
        "spot_max": float(df["fx_rate"].max()),
        "spot_mean": float(df["fx_rate"].mean()),
        "daily_return_mean": float(log_returns.mean()),
        "daily_return_std": float(log_returns.std(ddof=1)),
        "annualized_volatility": float(estimate_annualized_volatility(df)),
    }

    return pd.DataFrame([summary])