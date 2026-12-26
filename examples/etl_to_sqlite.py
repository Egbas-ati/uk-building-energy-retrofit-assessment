"""Build the SQLite database and run all 12 analyst queries."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from building_energy.database import build_database, named_queries, run_query

if __name__ == "__main__":
    db = ROOT / "building_energy.db"
    print("Row counts:", build_database(db))
    for question, sql in named_queries():
        cols, rows = run_query(db, sql)
        print(f"{question} -> {len(rows)} rows")
