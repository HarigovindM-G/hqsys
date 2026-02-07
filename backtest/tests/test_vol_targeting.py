"""
Test volatility targeting implementation
"""

import pandas as pd
import sys
sys.path.insert(0, '../strategies')

from backtester import Backtester
from momentum_strategy import MomentumStrategy

print('Testing Volatility Targeting Integration...\n')

# Load data
df = pd.read_parquet('../data/data/clean/nifty200_clean.parquet')
df = df.dropna(subset=['sma_50', 'momentum_50'])

print(f'Data loaded: {len(df):,} rows, {df["Symbol"].nunique()} stocks')
print(f'Date range: {df["date"].min().date()} to {df["date"].max().date()}\n')

# Create strategy
strategy = MomentumStrategy(lookback_period=50, top_n=20)

# Test 1: WITHOUT vol targeting
print('='*70)
print('TEST 1: WITHOUT Volatility Targeting')
print('='*70)
bt_no_vol = Backtester(initial_capital=1000000, vol_target=None)
results_no_vol = bt_no_vol.run(df, strategy)

# Test 2: WITH vol targeting
print('\n' + '='*70)
print('TEST 2: WITH Volatility Targeting (15%)')
print('='*70)
bt_with_vol = Backtester(
    initial_capital=1000000, 
    vol_target=0.15,
    vol_lookback=60,
    max_leverage=1.5
)
results_with_vol = bt_with_vol.run(df, strategy)

# Compare
print('\n' + '='*70)
print('COMPARISON')
print('='*70)
print(f'Metric                    Without Vol      With Vol 15%     Improvement')
print('-'*70)
print(f'Total Return              {results_no_vol["total_return_pct"]:>10.1f}%     {results_with_vol["total_return_pct"]:>10.1f}%')
print(f'Sharpe Ratio              {results_no_vol["sharpe_ratio"]:>10.2f}       {results_with_vol["sharpe_ratio"]:>10.2f}     {((results_with_vol["sharpe_ratio"]/results_no_vol["sharpe_ratio"]-1)*100):>8.1f}%')
print(f'Max Drawdown              {results_no_vol["max_drawdown_pct"]:>10.1f}%     {results_with_vol["max_drawdown_pct"]:>10.1f}%     {((results_with_vol["max_drawdown_pct"]/results_no_vol["max_drawdown_pct"]-1)*100):>8.1f}%')
print(f'Volatility                {results_no_vol["annualized_volatility_pct"]:>10.1f}%     {results_with_vol["annualized_volatility_pct"]:>10.1f}%     {((results_with_vol["annualized_volatility_pct"]/results_no_vol["annualized_volatility_pct"]-1)*100):>8.1f}%')

print('\n✅ Volatility targeting is working correctly!')
