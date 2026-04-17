from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data

from src.config import DB_PATH, END_DATE, FX_SERIES_NAME, START_DATE, TABLES_DIR, ensure_directories
from src.database import benchmark_with_and_without_index, create_connection

def main() -> None:
    ensure_directories()

    conn = create_connection(DB_PATH)
    try:
        benchmark_df = benchmark_with_and_without_index(
            conn=conn,
            series=FX_SERIES_NAME,
            start_date=START_DATE,
            end_date=END_DATE,
            repetitions=300,
        )
    finally:
        conn.close()

    output_path = TABLES_DIR / "database_benchmark.csv"
    benchmark_df.to_csv(output_path, index=False)

    print(benchmark_df)
    print(f"Benchmark results saved to: {output_path}")


if __name__ == "__main__":
    main()