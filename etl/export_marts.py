import os
from pathlib import Path
import pandas as pd
import psycopg2

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def export_marts():
    db_url = os.getenv(
        "DB_URL",
        "postgresql://postgres:password@localhost:5433/it_market_dwh"
    )
    out_dir = PROJECT_ROOT / "marts_data"
    out_dir.mkdir(exist_ok=True)

    with psycopg2.connect(db_url) as conn:
        for mart in ["mart_role_overview", "mart_skill_premium", "mart_yearly_trends"]:
            df = pd.read_sql(f"SELECT * FROM dm.{mart}", conn)
            df.to_csv(out_dir / f"{mart}.csv", index=False)
            print(f"Exported dm.{mart}: {len(df)} rows")

if __name__ == "__main__":
    export_marts()
