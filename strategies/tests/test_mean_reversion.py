"""
Test the new mean reversion strategy (short-term oversold bounce)
"""

import pandas as pd
from mean_reversion_strategy import MeanReversionStrategy

if __name__ == "__main__":
    # Load cleaned data
    print("Loading data...")
    data = pd.read_parquet("../data/data/clean/nifty150midcap_clean.parquet")
    print(f"✓ Loaded {len(data)} rows")
    print(f"  Stocks: {data['Symbol'].nunique()}")
    print(f"  Date range: {data['date'].min()} to {data['date'].max()}\n")
    
    # Create strategy with short-term oversold parameters
    # lookback_period=5: Look for stocks that dropped in last 5 days
    # top_n=10: Buy 10 most oversold stocks
    # min_drop_pct=0.05: Only consider stocks that dropped at least 5%
    strategy = MeanReversionStrategy(
        lookback_period=5,
        top_n=10,
        min_drop_pct=0.05
    )
    
    print(f"Strategy: {strategy.name}")
    print(f"  Lookback: {strategy.lookback_period} days")
    print(f"  Top N: {strategy.top_n} stocks")
    print(f"  Min Drop: {strategy.min_drop_pct*100}%\n")
    
    # Run backtest
    print("Running strategy backtest...")
    signals = strategy.backtest(data)
    
    # Get summary
    summary = strategy.get_summary(signals)
    
    print("\n" + "="*60)
    print("STRATEGY SUMMARY")
    print("="*60)
    for key, value in summary.items():
        if isinstance(value, float):
            print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: {value}")
    
    # Show recent signals
    print("\n" + "="*60)
    print("RECENT SIGNALS (Last 5 days)")
    print("="*60)
    
    recent_dates = sorted(signals['date'].unique())[-5:]
    
    for date in recent_dates:
        date_signals = signals[signals['date'] == date].copy()
        print(f"\n{date}:")
        
        # Show top 10 stocks
        top_signals = date_signals[date_signals['signal'] > 0].sort_values('rank').head(10)
        
        if len(top_signals) > 0:
            print(top_signals[['Symbol', 'signal', 'drop_pct', 'rank']].to_string(index=False))
        else:
            print("  No signals (no oversold stocks)")
    
    print("\n" + "="*60)
    print("TEST COMPLETE!")
    print("="*60)