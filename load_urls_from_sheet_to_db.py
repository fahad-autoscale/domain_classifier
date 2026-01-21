import pandas as pd
import sqlite3

# 1) Use the raw-CSV export URL
sheet_id = "1h-lQdezvpHpoRPpJjsZOOPSA0ZjUSjlzGWFpBeEwuqQ"
gid      = "0"                      # tab ID; 0 = first sheet
sheet_csv_url = (
    f"https://docs.google.com/spreadsheets/d/{sheet_id}/export"
    f"?format=csv&gid={gid}"
)

df = pd.read_csv(sheet_csv_url) 

# 2) Load into SQLite exactly as before
conn = sqlite3.connect("hermes_data.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS websites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    is_processed BOOLEAN DEFAULT 0
);
""")

urls_inserted = 0
for websites in df["dealer_url"]:
    if pd.isna(websites):
        continue
    for url in str(websites).split(","):
        url = url.strip()
        if url:
            cursor.execute(
                "INSERT OR IGNORE INTO websites (url) VALUES (?)",
                (url,)
            )
            urls_inserted += cursor.rowcount

conn.commit()
conn.close()
print(f"{urls_inserted} URLs loaded successfully.")
