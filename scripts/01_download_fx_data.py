from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data


def main() -> None:
    ensure_directories()
    raw_df = download_fx_data()
    output_path = save_raw_fx_data(raw_df)
    print(f"FX data loaded and standardized. Saved to: {output_path}")
    print(raw_df.head())
    print(f"Rows: {len(raw_df)}")


if __name__ == "__main__":
    main()