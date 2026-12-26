"""Download the three raw CSV files and load them into a SQLite database."""
import os
import sqlite3
import urllib.request

import pandas as pd

URL = ("https://media.githubusercontent.com/media/PandaScore/PandaSkill/HEAD/"
       "pandaskill/artifacts/data/raw/")
TABLES = ["game_metadata", "game_players_stats", "game_events"]

os.makedirs("data", exist_ok=True)
if os.path.exists("data/lol.db"):
    os.remove("data/lol.db")
con = sqlite3.connect("data/lol.db")

for table in TABLES:
    path = f"data/{table}.csv"
    if not os.path.exists(path):
        print("downloading", path)
        urllib.request.urlretrieve(URL + table + ".csv", path)
    df = pd.read_csv(path)
    df.to_sql(table, con, index=False)
    print(table, len(df), "rows")

con.execute("CREATE INDEX idx_events ON game_events (event_type, game_id, timestamp)")
con.execute("CREATE INDEX idx_players ON game_players_stats (game_id, player_id)")
con.commit()
con.close()
