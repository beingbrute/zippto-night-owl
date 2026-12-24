"""Step 2: run the SQL files in sql/ on the cleaned data and print each answer.
Run from the repo root:  python scripts/02_run_sql.py
"""
import json
from pathlib import Path

import duckdb

con = duckdb.connect()                      # in-memory database, nothing to install or log in to
for f in sorted(Path("sql").glob("0*.sql")):   # setup files first, in order
    con.execute(f.read_text())

answers = {}
for f in sorted(Path("sql").glob("q*.sql")):
    df = con.execute(f.read_text()).df()
    print(f"\n{f.name}")
    print(df.to_string(index=False))
    answers[f.stem] = df.to_dict(orient="records")

Path("output").mkdir(exist_ok=True)
with open("output/answers_step2.json", "w") as out:
    json.dump(answers, out, indent=2, default=str)