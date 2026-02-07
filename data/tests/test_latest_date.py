import pandas as pd

data = pd.read_parquet("../data/data/clean/nifty150midcap_clean.parquet")

# Check latest dates
print("Latest 5 dates in data:")
print(data['date'].unique()[-5:])

# Check how many rows for latest date
latest_date = data['date'].max()
latest_rows = data[data['date'] == latest_date]
print(f"\nLatest date: {latest_date}")
print(f"Rows for latest date: {len(latest_rows)}")
print(f"Stocks: {latest_rows['Symbol'].unique()}")
