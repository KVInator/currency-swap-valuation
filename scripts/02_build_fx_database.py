from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from src.config import ensure_directories
from src.market_data import download_fx_data, save_raw_fx_data

from src.config import DB_PATH, FX_SERIES_NAME, ensure_directories
from src.database import clear_fx_table, create_connection, create_fx_index, create_fx_table, get_row_count, insert_fx_data
from src.market_data import build_fx_dataset


def main() -> None:
    ensure_directories()

    fx_df, annualized_vol = build_fx_dataset(series_name=FX_SERIES_NAME)

    conn = create_connection(DB_PATH)
    try:
        create_fx_table(conn)
        clear_fx_table(conn)
        inserted_rows = insert_fx_data(conn, fx_df)
        create_fx_index(conn)
        total_rows = get_row_count(conn)
    finally:
        conn.close()

    print(f"Inserted rows: {inserted_rows}")
    print(f"Total rows in database: {total_rows}")
    print(f"Estimated annualized volatility: {annualized_vol:.6f}")
    print(f"Database path: {DB_PATH}")


if __name__ == "__main__":
    main()