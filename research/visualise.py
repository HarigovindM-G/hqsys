import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load your data
data = pd.read_parquet('../data/data/clean/nifty150midcap_clean.parquet')

print("Data shape:", data.shape)
print("\nColumns:", data.columns.tolist())
print("\nDate range:", data['date'].min(), "to", data['date'].max())
print("\nUnique stocks:", data['Symbol'].nunique())

# Pick a random stock (e.g., RELIANCE)
stock = 'RELIANCE.NS'
stock_data = data[data['Symbol'] == stock].sort_values('date').copy()

# Calculate 20-day momentum manually
stock_data['momentum_20'] = stock_data['close'].pct_change(periods=20)


print("\nMomentum Statistics:")
print(stock_data['momentum_20'].describe())