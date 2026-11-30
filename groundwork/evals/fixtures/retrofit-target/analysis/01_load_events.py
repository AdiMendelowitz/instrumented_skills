"""Load the vendor checkout events and count sessions per arm."""
import pandas as pd

events = pd.read_parquet("data/raw/checkout_events_2026-07.parquet")
print(events.groupby("arm")["session_id"].nunique())
