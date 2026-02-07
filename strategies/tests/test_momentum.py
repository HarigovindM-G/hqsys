"""
Test the momentum strategy
"""

import pandas as pd
from momentum_strategy import MomentumStrategy

if __name__ == "__main__":
    # Load cleaned data
    print("Loading data...")
    data = pd.read_parquet("../data/data/clean/nifty200_clean.parquet")
    print(f"✓ Loaded {len(data)} rows\n")
    
    # Create strategy
    strategy = MomentumStrategy(lookback_period=20, top_n=10)
    
    # Run backtest
    signals = strategy.backtest(data)
    
    # Get summary
    summary = strategy.get_summary(signals)
    
    print("\n" + "="*60)
    print("STRATEGY SUMMARY")
    print("="*60)
    for key, value in summary.items():
        print(f"{key}: {value}")
    
    # Show recent signals
    print("\n" + "="*60)
    print("RECENT SIGNALS (Last 5 days)")
    print("="*60)
    
    recent = signals.tail(50)  # Last 50 rows should cover ~5 days
    recent_dates = recent['date'].unique()[-5:]
    
    for date in recent_dates:
        print(f"\n{date}:")
        day_signals = signals[signals['date'] == date].sort_values('rank')
        print(day_signals[['Symbol', 'signal', 'momentum', 'rank']].to_string(index=False))