"""
Backtest the new mean reversion strategy (short-term oversold bounce)
"""

import sys
sys.path.append('..')

import pandas as pd
from backtester import Backtester
from strategies.mean_reversion_strategy import MeanReversionStrategy

if __name__ == "__main__":
    print("="*70)
    print("MEAN REVERSION STRATEGY BACKTEST")
    print("Short-term Oversold Bounce")
    print("="*70)
    
    # Load cleaned data
    print("\nLoading data...")
    data = pd.read_parquet("../data/data/clean/nifty150midcap_clean.parquet")
    print(f"✓ Loaded {len(data)} rows")
    print(f"  Stocks: {data['Symbol'].nunique()}")
    print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
    
    # Create strategy
    print("\nInitializing strategy...")
    strategy = MeanReversionStrategy(
        lookback_period=5,    # Look for drops in last 5 days
        top_n=10,             # Buy 10 most oversold stocks
        min_drop_pct=0.05     # Min 5% drop to qualify
    )
    print(f"✓ Strategy: {strategy.name}")
    
    # Create backtester WITHOUT vol targeting first
    print("\n" + "="*70)
    print("TEST 1: WITHOUT Volatility Targeting")
    print("="*70)
    
    backtester_no_vol = Backtester(
        initial_capital=1000000,
        rebalance_frequency=5,  # Rebalance every 5 days for short-term strategy
        vol_target=None         # No vol targeting
    )
    
    results_no_vol = backtester_no_vol.run(data, strategy)
    backtester_no_vol.print_results(results_no_vol)
    
    # Create backtester WITH vol targeting
    print("\n" + "="*70)
    print("TEST 2: WITH Volatility Targeting (15%)")
    print("="*70)
    
    backtester_with_vol = Backtester(
        initial_capital=1000000,
        rebalance_frequency=5,  # Rebalance every 5 days
        vol_target=0.15,        # Target 15% volatility
        max_leverage=1.0,       # No leverage
        min_leverage=0.0
    )
    
    results_with_vol = backtester_with_vol.run(data, strategy)
    backtester_with_vol.print_results(results_with_vol)
    
    # Compare results
    print("\n" + "="*70)
    print("COMPARISON: Vol Targeting Impact")
    print("="*70)
    
    print(f"\nWITHOUT Vol Targeting:")
    print(f"  Total Return:       {results_no_vol['total_return_pct']:>8.2f}%")
    print(f"  Annualized Return:  {results_no_vol['annualized_return_pct']:>8.2f}%")
    print(f"  Volatility:         {results_no_vol['annualized_volatility_pct']:>8.2f}%")
    print(f"  Sharpe Ratio:       {results_no_vol['sharpe_ratio']:>8.2f}")
    print(f"  Max Drawdown:       {results_no_vol['max_drawdown_pct']:>8.2f}%")
    
    print(f"\nWITH Vol Targeting (15%):")
    print(f"  Total Return:       {results_with_vol['total_return_pct']:>8.2f}%")
    print(f"  Annualized Return:  {results_with_vol['annualized_return_pct']:>8.2f}%")
    print(f"  Volatility:         {results_with_vol['annualized_volatility_pct']:>8.2f}%")
    print(f"  Sharpe Ratio:       {results_with_vol['sharpe_ratio']:>8.2f}")
    print(f"  Max Drawdown:       {results_with_vol['max_drawdown_pct']:>8.2f}%")
    
    print("\n" + "="*70)
    print("BACKTEST COMPLETE!")
    print("="*70)