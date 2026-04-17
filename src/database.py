import sqlite3
import time
from pathlib import Path

import pandas as pd


def create_connection(db_path: str | Path) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


def create_fx_table(conn: sqlite3.Connection) -> None:
    query = """
    CREATE TABLE IF NOT EXISTS fx_rates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        series TEXT NOT NULL,
        fx_rate REAL NOT NULL,
        log_return REAL
    );
    """
    conn.execute(query)
    conn.commit()


def clear_fx_table(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM fx_rates;")
    conn.commit()


def insert_fx_data(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    required_cols = {"Date", "series", "fx_rate", "log_return"}
    missing_cols = required_cols - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns for DB insert: {sorted(missing_cols)}")

    insert_df = df.copy()
    insert_df["Date"] = pd.to_datetime(insert_df["Date"]).dt.strftime("%Y-%m-%d")

    rows = [
        (
            row["Date"],
            row["series"],
            float(row["fx_rate"]),
            None if pd.isna(row["log_return"]) else float(row["log_return"]),
        )
        for _, row in insert_df.iterrows()
    ]

    query = """
    INSERT INTO fx_rates (date, series, fx_rate, log_return)
    VALUES (?, ?, ?, ?);
    """
    conn.executemany(query, rows)
    conn.commit()
    return len(rows)


def create_fx_index(conn: sqlite3.Connection) -> None:
    query = """
    CREATE INDEX IF NOT EXISTS idx_fx_rates_series_date
    ON fx_rates (series, date);
    """
    conn.execute(query)
    conn.commit()


def drop_fx_index(conn: sqlite3.Connection) -> None:
    conn.execute("DROP INDEX IF EXISTS idx_fx_rates_series_date;")
    conn.commit()


def fetch_fx_data(
    conn: sqlite3.Connection,
    series: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    query = "SELECT date, series, fx_rate, log_return FROM fx_rates WHERE 1=1"
    params: list[str] = []

    if series is not None:
        query += " AND series = ?"
        params.append(series)

    if start_date is not None:
        query += " AND date >= ?"
        params.append(start_date)

    if end_date is not None:
        query += " AND date <= ?"
        params.append(end_date)

    query += " ORDER BY date ASC;"

    df = pd.read_sql_query(query, conn, params=params)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df


def get_row_count(conn: sqlite3.Connection) -> int:
    cursor = conn.execute("SELECT COUNT(*) FROM fx_rates;")
    return int(cursor.fetchone()[0])


def benchmark_query(
    conn: sqlite3.Connection,
    series: str,
    start_date: str,
    end_date: str,
    repetitions: int = 200,
) -> float:
    query = """
    SELECT date, series, fx_rate, log_return
    FROM fx_rates
    WHERE series = ?
      AND date >= ?
      AND date <= ?
    ORDER BY date ASC;
    """
    params = (series, start_date, end_date)

    start = time.perf_counter()
    for _ in range(repetitions):
        pd.read_sql_query(query, conn, params=params)
    end = time.perf_counter()

    avg_time_seconds = (end - start) / repetitions
    return float(avg_time_seconds)


def benchmark_with_and_without_index(
    conn: sqlite3.Connection,
    series: str,
    start_date: str,
    end_date: str,
    repetitions: int = 200,
) -> pd.DataFrame:
    drop_fx_index(conn)
    time_without_index = benchmark_query(
        conn=conn,
        series=series,
        start_date=start_date,
        end_date=end_date,
        repetitions=repetitions,
    )

    create_fx_index(conn)
    time_with_index = benchmark_query(
        conn=conn,
        series=series,
        start_date=start_date,
        end_date=end_date,
        repetitions=repetitions,
    )

    improvement_pct = 100.0 * (time_without_index - time_with_index) / time_without_index

    results = pd.DataFrame(
        [
            {
                "series": series,
                "start_date": start_date,
                "end_date": end_date,
                "repetitions": repetitions,
                "avg_query_time_without_index_sec": time_without_index,
                "avg_query_time_with_index_sec": time_with_index,
                "improvement_pct": improvement_pct,
            }
        ]
    )
    return results