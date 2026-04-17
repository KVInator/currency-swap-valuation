from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data

from src.config import FX_SERIES_NAME, TABLES_DIR, ensure_directories
from src.market_data import build_fx_dataset, summarize_fx_data

def main() -> None:
    ensure_directories()

    fx_df, annualized_vol = build_fx_dataset(series_name=FX_SERIES_NAME)
    summary_df = summarize_fx_data(fx_df)

    output_path = TABLES_DIR / "fx_data_summary.csv"
    summary_df.to_csv(output_path, index=False)

    print(summary_df.T)
    print(f"\nAnnualized volatility: {annualized_vol:.6f}")
    print(f"Summary saved to: {output_path}")


if __name__ == "__main__":
    main()