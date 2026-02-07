"""
Test the backtesting engine with momentum strategy
"""

import sys
sys.path.append('..')  # To import from parent directories

import pandas as pd
from backtester import Backtester
from strategies.momentum_strategy import MomentumStrategy

if __name__ == "__main__":
    print("="*70)
    print("MOMENTUM STRATEGY BACKTEST")
    print("="*70)
    
    # Load cleaned data
    print("\nLoading data...")
    data = pd.read_parquet("../data/data/clean/nifty150midcap_clean.parquet")
    print(f"✓ Loaded {len(data)} rows")
    print(f"  Stocks: {data['Symbol'].nunique()}")
    print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
    
    # Create strategy
    print("\nInitializing strategy...")
    strategy = MomentumStrategy(lookback_period=20, top_n=5)
    print(f"✓ Strategy: {strategy.name}")
    
    # Create backtester
    print("\nInitializing backtester...")
    backtester = Backtester(
        initial_capital=1000000,
        vol_target=0.20,         # Moderate 15% target
        max_leverage=1.0,        # Can leverage up to 150%
        min_leverage=0.0,        # Can reduce to 30%
        vol_lookback=60          # 60 days lookback
    )
    
    # Run backtest
    results = backtester.run(data, strategy)
    
    # Print results
    backtester.print_results(results)
    
    # Show equity curve (last 100 days)
    print("RECENT EQUITY CURVE (Last 100 days)")
    print("="*70)
    portfolio_history = results['portfolio_history']
    recent = portfolio_history.tail(100)
    
    print(f"\nDate range: {recent['date'].min()} to {recent['date'].max()}")
    print(f"\nPortfolio Value Over Time:")
    for i in range(0, len(recent), 10):
        row = recent.iloc[i]
        print(f"  {row['date']}: ₹{row['total_value']:>12,.0f}  |  Positions: {int(row['num_positions'])}")
    
    print("\n" + "="*70)
    print("BACKTEST COMPLETE!")
    print("="*70)