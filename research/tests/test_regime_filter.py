"""
Test Mean Reversion Strategy with Regime Filter
Compare performance with and without regime filtering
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
print("REGIME FILTER COMPARISON TEST")
print("Mean Reversion Strategy (5d, 8 stocks, 10%, 7d rebal)")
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
    'verbose': True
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
# TEST 1: WITHOUT REGIME FILTER (BASELINE)
# ============================================================================

print("="*80)
print("TEST 1: WITHOUT REGIME FILTER (Baseline)")
print("="*80)

strategy_no_filter = MeanReversionStrategy(
    **BASE_PARAMS,
    regime_filter=False
)

backtester_no_filter = Backtester(**BACKTEST_PARAMS)
results_no_filter = backtester_no_filter.run(data, strategy_no_filter)
backtester_no_filter.print_results(results_no_filter)

# ============================================================================
# TEST 2: WITH REGIME FILTER (10% min volatility)
# ============================================================================

print("\n" + "="*80)
print("TEST 2: WITH REGIME FILTER (10% min volatility)")
print("="*80)

strategy_with_filter_10 = MeanReversionStrategy(
    **BASE_PARAMS,
    regime_filter=True,
    regime_lookback=20,
    min_volatility=0.10  # 10% annualized
)

backtester_with_filter_10 = Backtester(**BACKTEST_PARAMS)
results_with_filter_10 = backtester_with_filter_10.run(data, strategy_with_filter_10)
backtester_with_filter_10.print_results(results_with_filter_10)

# ============================================================================
# TEST 3: WITH REGIME FILTER (15% min volatility - more aggressive)
# ============================================================================

print("\n" + "="*80)
print("TEST 3: WITH REGIME FILTER (15% min volatility - more aggressive)")
print("="*80)

strategy_with_filter_15 = MeanReversionStrategy(
    **BASE_PARAMS,
    regime_filter=True,
    regime_lookback=20,
    min_volatility=0.15  # 15% annualized
)

backtester_with_filter_15 = Backtester(**BACKTEST_PARAMS)
results_with_filter_15 = backtester_with_filter_15.run(data, strategy_with_filter_15)
backtester_with_filter_15.print_results(results_with_filter_15)

# ============================================================================
# TEST 4: WITH REGIME FILTER (8% min volatility - less aggressive)
# ============================================================================

print("\n" + "="*80)
print("TEST 4: WITH REGIME FILTER (8% min volatility - less aggressive)")
print("="*80)

strategy_with_filter_8 = MeanReversionStrategy(
    **BASE_PARAMS,
    regime_filter=True,
    regime_lookback=20,
    min_volatility=0.08  # 8% annualized
)

backtester_with_filter_8 = Backtester(**BACKTEST_PARAMS)
results_with_filter_8 = backtester_with_filter_8.run(data, strategy_with_filter_8)
backtester_with_filter_8.print_results(results_with_filter_8)

# ============================================================================
# COMPARISON TABLE
# ============================================================================

print("\n" + "="*80)
print("COMPARISON: REGIME FILTER IMPACT")
print("="*80 + "\n")

comparison_data = {
    'Configuration': [
        'No Filter (Baseline)',
        '8% Min Volatility',
        '10% Min Volatility',
        '15% Min Volatility'
    ],
    'Total Return': [
        results_no_filter['total_return_pct'],
        results_with_filter_8['total_return_pct'],
        results_with_filter_10['total_return_pct'],
        results_with_filter_15['total_return_pct']
    ],
    'Ann. Return': [
        results_no_filter['annualized_return_pct'],
        results_with_filter_8['annualized_return_pct'],
        results_with_filter_10['annualized_return_pct'],
        results_with_filter_15['annualized_return_pct']
    ],
    'Sharpe': [
        results_no_filter['sharpe_ratio'],
        results_with_filter_8['sharpe_ratio'],
        results_with_filter_10['sharpe_ratio'],
        results_with_filter_15['sharpe_ratio']
    ],
    'Volatility': [
        results_no_filter['annualized_volatility_pct'],
        results_with_filter_8['annualized_volatility_pct'],
        results_with_filter_10['annualized_volatility_pct'],
        results_with_filter_15['annualized_volatility_pct']
    ],
    'Max DD': [
        results_no_filter['max_drawdown_pct'],
        results_with_filter_8['max_drawdown_pct'],
        results_with_filter_10['max_drawdown_pct'],
        results_with_filter_15['max_drawdown_pct']
    ],
    'Win Rate': [
        results_no_filter['win_rate_pct'],
        results_with_filter_8['win_rate_pct'],
        results_with_filter_10['win_rate_pct'],
        results_with_filter_15['win_rate_pct']
    ],
    'Rebalances': [
        results_no_filter['rebalance_count'],
        results_with_filter_8['rebalance_count'],
        results_with_filter_10['rebalance_count'],
        results_with_filter_15['rebalance_count']
    ]
}

comparison_df = pd.DataFrame(comparison_data)

print(f"{'Configuration':<25} {'TotRet%':<10} {'AnnRet%':<10} {'Sharpe':<8} {'Vol%':<8} {'MaxDD%':<10} {'WinRate%':<10} {'Rebal':<8}")
print("-" * 100)

for _, row in comparison_df.iterrows():
    print(f"{row['Configuration']:<25} {row['Total Return']:>9.2f} {row['Ann. Return']:>9.2f} "
          f"{row['Sharpe']:>7.3f} {row['Volatility']:>7.2f} {row['Max DD']:>9.2f} "
          f"{row['Win Rate']:>9.2f} {int(row['Rebalances']):>7}")

print("\n" + "="*80)
print("INSIGHTS")
print("="*80)

# Calculate improvements
sharpe_improvement_10 = ((results_with_filter_10['sharpe_ratio'] / results_no_filter['sharpe_ratio']) - 1) * 100
dd_improvement_10 = ((abs(results_with_filter_10['max_drawdown_pct']) / abs(results_no_filter['max_drawdown_pct'])) - 1) * 100

print(f"\n10% Volatility Filter vs Baseline:")
print(f"  Sharpe Ratio:     {results_no_filter['sharpe_ratio']:.3f} → {results_with_filter_10['sharpe_ratio']:.3f} ({sharpe_improvement_10:+.1f}%)")
print(f"  Max Drawdown:     {results_no_filter['max_drawdown_pct']:.2f}% → {results_with_filter_10['max_drawdown_pct']:.2f}% ({dd_improvement_10:+.1f}%)")
print(f"  Rebalances:       {results_no_filter['rebalance_count']} → {results_with_filter_10['rebalance_count']} "
      f"({((results_with_filter_10['rebalance_count'] / results_no_filter['rebalance_count']) - 1) * 100:+.1f}%)")

# Determine best configuration
best_sharpe_idx = comparison_df['Sharpe'].idxmax()
best_config = comparison_df.iloc[best_sharpe_idx]['Configuration']
best_sharpe = comparison_df.iloc[best_sharpe_idx]['Sharpe']

print(f"\n✓ Best Configuration: {best_config}")
print(f"  Sharpe Ratio: {best_sharpe:.3f}")

print("\n" + "="*80)
print("RECOMMENDATION")
print("="*80)

if results_with_filter_10['sharpe_ratio'] > results_no_filter['sharpe_ratio']:
    print("\n✓ REGIME FILTER IMPROVES PERFORMANCE")
    print(f"  Using regime filter with {comparison_df.iloc[best_sharpe_idx]['Configuration']}")
    print(f"  reduces exposure during unfavorable market conditions.")
else:
    print("\n✗ REGIME FILTER DOES NOT IMPROVE PERFORMANCE")
    print(f"  Stick with baseline (no filter) for maximum returns.")

print("\n" + "="*80 + "\n")
