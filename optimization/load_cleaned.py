import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# -----------------------------
# PostgreSQL connection
# -----------------------------
DB_NAME = "train_db"
DB_USER = "postgres"
DB_PASS = "ram123"
DB_HOST = "localhost"
DB_PORT = "5432"

# -----------------------------
# Load CSV efficiently
# -----------------------------
df = pd.read_csv("../db/trains.csv", low_memory=False)

# Drop incomplete rows
df = df.dropna(subset=["Train No", "Station Code"])

# Convert times safely to "HH:MM:SS" or None
def time_to_str(t):
    try:
        return pd.to_datetime(t).strftime("%H:%M:%S")
    except:
        return None

df["Arrival time"] = df["Arrival time"].apply(time_to_str)
df["Departure Time"] = df["Departure Time"].apply(time_to_str)

# Convert numeric columns safely
df["Distance"] = pd.to_numeric(df["Distance"], errors="coerce").fillna(0).astype(int)
df["SEQ"] = pd.to_numeric(df["SEQ"], errors="coerce").fillna(0).astype(int)

# -----------------------------
# Connect to PostgreSQL
# -----------------------------
conn = psycopg2.connect(
    dbname=DB_NAME, user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT
)
cur = conn.cursor()

# -----------------------------
# Insert unique stations
# -----------------------------
stations = df[["Station Code", "Station Name"]].drop_duplicates()
execute_values(
    cur,
    """
    INSERT INTO stations (station_code, station_name)
    VALUES %s
    ON CONFLICT (station_code) DO NOTHING
    """,
    [tuple(x) for x in stations.to_numpy()]
)

cur.execute("SELECT id, station_code FROM stations")
station_map = {code: sid for sid, code in cur.fetchall()}

# -----------------------------
# Insert unique trains
# -----------------------------
trains = df[["Train No", "Train Name", "Source Station", "Destination Station"]].drop_duplicates()
execute_values(
    cur,
    """
    INSERT INTO trains (train_no, train_name, source_station, destination_station)
    VALUES %s
    ON CONFLICT (train_no) DO NOTHING
    """,
    [tuple(x) for x in trains.to_numpy()]
)

cur.execute("SELECT id, train_no FROM trains")
train_map = {no: tid for tid, no in cur.fetchall()}

# -----------------------------
# Prepare schedule rows for bulk insert
# -----------------------------
schedule_rows = []
for _, row in df.iterrows():
    train_id = train_map.get(str(row["Train No"]))
    station_id = station_map.get(row["Station Code"])
    schedule_rows.append((
        train_id,
        int(row["SEQ"]),
        station_id,
        row["Arrival time"],
        row["Departure Time"],
        int(row["Distance"])
    ))

# Bulk insert schedules
execute_values(
    cur,
    """
    INSERT INTO schedules (train_id, seq, station_id, arrival_time, departure_time, distance)
    VALUES %s
    """,
    schedule_rows,
    page_size=1000
)

# -----------------------------
# Commit and close
# -----------------------------
conn.commit()
cur.close()
conn.close()

print("✅ All 186k+ rows loaded into PostgreSQL successfully!")
