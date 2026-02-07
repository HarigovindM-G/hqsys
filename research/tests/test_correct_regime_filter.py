"""
Test CORRECT Market Regime Filter
Compare bullish/bearish market filters (SMA and Momentum)
"""

import pandas as pd
import numpy as np
import sys
import os
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from strategies.mean_reversion_strategy import MeanReversionStrategy
from backtest.backtester import Backtester

print("\n" + "="*80)
print("CORRECT REGIME FILTER TEST")
print("Market Regime Detection: Bullish vs Bearish")
print("="*80)

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_FILE = '../data/data/clean/nifty150midcap_clean.parquet'

# Best parameters from optimization
BASE_PARAMS = {
    'lookback_period': 5,
    'top_n': 8,
    'min_drop_pct': 0.10,
}

BACKTEST_PARAMS = {
    'initial_capital': 1000000,
    'transaction_cost': 0.001,
    'rebalance_frequency': 7,
    'verbose': False
}

# ============================================================================
# LOAD DATA
# ============================================================================

print(f"\nLoading data from {DATA_FILE}...")
data = pd.read_parquet(DATA_FILE)
data['date'] = pd.to_datetime(data['date'])

print(f"✓ Loaded {len(data)} rows")
print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
print(f"  Stocks: {data['Symbol'].nunique()}\n")

# ============================================================================
# RUN TESTS
# ============================================================================

configs = [
    {
        'name': 'NO FILTER (Baseline)',
        'params': {**BASE_PARAMS, 'regime_filter': False}
    },
    {
        'name': 'SMA 20-day (Short-term trend)',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 20, 'regime_type': 'sma'}
    },
    {
        'name': 'SMA 50-day (Medium-term trend)',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 50, 'regime_type': 'sma'}
    },
    {
        'name': 'SMA 100-day (Long-term trend)',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 100, 'regime_type': 'sma'}
    },
    {
        'name': 'SMA 200-day (Major trend)',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 200, 'regime_type': 'sma'}
    },
    {
        'name': 'MOMENTUM 20-day',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 20, 'regime_type': 'momentum'}
    },
    {
        'name': 'MOMENTUM 50-day',
        'params': {**BASE_PARAMS, 'regime_filter': True, 'regime_lookback': 50, 'regime_type': 'momentum'}
    },
]

results_list = []

print("="*80)
print("RUNNING BACKTESTS")
print("="*80 + "\n")

for config in configs:
    print(f"Testing: {config['name']}")
    
    try:
        # Create strategy
        strategy = MeanReversionStrategy(**config['params'])
        
        # Create backtester
        backtester = Backtester(**BACKTEST_PARAMS)
        
        # Run backtest
        result = backtester.run(data, strategy)
        
        # Store results
        results_list.append({
            'Config': config['name'],
            'Total Return': result['total_return_pct'],
            'Ann. Return': result['annualized_return_pct'],
            'Sharpe': result['sharpe_ratio'],
            'Volatility': result['annualized_volatility_pct'],
            'Max DD': result['max_drawdown_pct'],
            'Win Rate': result['win_rate_pct'],
            'Rebalances': result['rebalance_count'],
            'Trades': result['trades_executed']
        })
        
        print(f"  ✓ Sharpe: {result['sharpe_ratio']:>6.3f} | Return: {result['total_return_pct']:>7.2f}% | "
              f"DD: {result['max_drawdown_pct']:>7.2f}% | Rebalances: {result['rebalance_count']}\n")
        
    except Exception as e:
        print(f"  ✗ Error: {str(e)}\n")
        continue

# ============================================================================
# COMPARISON TABLE
# ============================================================================

results_df = pd.DataFrame(results_list)

print("\n" + "="*80)
print("FULL COMPARISON: MARKET REGIME FILTERS")
print("="*80 + "\n")

print(f"{'Configuration':<30} {'TotRet%':<10} {'Sharpe':<8} {'Vol%':<8} {'MaxDD%':<10} {'WinRate%':<10} {'Rebal':<8}")
print("-" * 100)

for _, row in results_df.iterrows():
    print(f"{row['Config']:<30} {row['Total Return']:>9.2f} {row['Sharpe']:>7.3f} "
          f"{row['Volatility']:>7.2f} {row['Max DD']:>9.2f} "
          f"{row['Win Rate']:>9.2f} {int(row['Rebalances']):>7}")

# ============================================================================
# ANALYSIS
# ============================================================================

print("\n" + "="*80)
print("KEY INSIGHTS")
print("="*80)

baseline_sharpe = results_df[results_df['Config'] == 'NO FILTER (Baseline)']['Sharpe'].values[0]
baseline_dd = results_df[results_df['Config'] == 'NO FILTER (Baseline)']['Max DD'].values[0]

print(f"\nBASELINE (No Filter):")
print(f"  Sharpe Ratio:     {baseline_sharpe:.3f}")
print(f"  Max Drawdown:     {baseline_dd:.2f}%")

# Find best configurations
best_sharpe_idx = results_df['Sharpe'].idxmax()
best_sharpe_config = results_df.iloc[best_sharpe_idx]

best_dd_idx = results_df['Max DD'].idxmax()  # Max because DD is negative
best_dd_config = results_df.iloc[best_dd_idx]

print(f"\nBEST SHARPE RATIO:")
print(f"  Configuration:    {best_sharpe_config['Config']}")
print(f"  Sharpe:           {best_sharpe_config['Sharpe']:.3f} ({((best_sharpe_config['Sharpe']/baseline_sharpe - 1)*100):+.1f}% vs baseline)")
print(f"  Total Return:     {best_sharpe_config['Total Return']:.2f}%")
print(f"  Max Drawdown:     {best_sharpe_config['Max DD']:.2f}%")

print(f"\nBEST DRAWDOWN (Lowest):")
print(f"  Configuration:    {best_dd_config['Config']}")
print(f"  Max Drawdown:     {best_dd_config['Max DD']:.2f}% ({((abs(best_dd_config['Max DD'])/abs(baseline_dd) - 1)*100):+.1f}% vs baseline)")
print(f"  Sharpe:           {best_dd_config['Sharpe']:.3f}")
print(f"  Total Return:     {best_dd_config['Total Return']:.2f}%")

# ============================================================================
# RECOMMENDATION
# ============================================================================

print("\n" + "="*80)
print("RECOMMENDATION")
print("="*80 + "\n")

sharpe_improvement = ((best_sharpe_config['Sharpe'] - baseline_sharpe) / baseline_sharpe) * 100

if sharpe_improvement > 10:
    print("✓ REGIME FILTER SIGNIFICANTLY IMPROVES PERFORMANCE")
    print(f"\nBest Filter: {best_sharpe_config['Config']}")
    print(f"  - Sharpe improvement: {sharpe_improvement:+.1f}%")
    print(f"  - Reduces trading in bearish markets")
    print(f"  - Sits in cash when market trend is down")
    print(f"\nHow it works:")
    if 'SMA' in best_sharpe_config['Config']:
        lookback = best_sharpe_config['Config'].split()[1].split('-')[0]
        print(f"  - Only trades when market is ABOVE its {lookback}-day moving average")
        print(f"  - When market drops below MA → Exit all positions → 100% cash")
        print(f"  - When market rises above MA → Resume mean reversion trading")
    else:
        print(f"  - Only trades when market shows positive momentum")
        print(f"  - When market trends down → Exit to cash")
        print(f"  - When market trends up → Resume trading")

elif sharpe_improvement > 3:
    print("⚠ REGIME FILTER PROVIDES MARGINAL IMPROVEMENT")
    print(f"\nBest Filter: {best_sharpe_config['Config']}")
    print(f"  - Sharpe improvement: {sharpe_improvement:+.1f}%")
    print(f"  - Small benefit, may not be worth the complexity")
    
else:
    print("✗ REGIME FILTER DOES NOT IMPROVE PERFORMANCE")
    print(f"\nSharpe change: {sharpe_improvement:+.1f}%")
    print(f"\nStick with BASELINE (no filter):")
    print(f"  - Strategy already performs well without filtering")
    print(f"  - The 10% min drop threshold naturally filters for volatile markets")
    print(f"  - Adding regime filter reduces trading opportunities without benefit")

print("\n" + "="*80 + "\n")

# Save results
results_df.to_csv('regime_filter_comparison.csv', index=False)
print("✓ Saved detailed results to regime_filter_comparison.csv\n")
