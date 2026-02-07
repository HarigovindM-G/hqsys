"""
Walk-Forward Test with Regime Filter
Compare consistency of strategy with and without regime filtering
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
print("WALK-FORWARD TEST: REGIME FILTER COMPARISON")
print("Testing if regime filter improves consistency across time periods")
print("="*80)

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_FILE = '../data/data/clean/nifty150midcap_clean.parquet'

# Best parameters from optimization
BEST_PARAMS = {
    'lookback_period': 5,
    'top_n': 8,
    'min_drop_pct': 0.10,
    'rebalance_frequency': 7
}

INITIAL_CAPITAL = 1000000
TRANSACTION_COST = 0.001

# ============================================================================
# LOAD DATA
# ============================================================================

print(f"\nLoading data from {DATA_FILE}...")
data = pd.read_parquet(DATA_FILE)
data['date'] = pd.to_datetime(data['date'])

print(f"✓ Loaded {len(data)} rows")
print(f"  Date range: {data['date'].min()} to {data['date'].max()}\n")

# ============================================================================
# CREATE TIME PERIODS
# ============================================================================

all_dates = sorted(data['date'].unique())
min_date = data['date'].min()
max_date = data['date'].max()

periods = []
current_date = min_date

while current_date < max_date:
    period_end = current_date + pd.DateOffset(months=6)
    if period_end > max_date:
        period_end = max_date
    
    period_data = data[(data['date'] >= current_date) & (data['date'] < period_end)]
    
    if len(period_data) > 100:
        periods.append({
            'start': current_date,
            'end': period_end,
            'data': period_data,
            'days': len(period_data['date'].unique())
        })
    
    current_date = current_date + pd.DateOffset(months=3)

print(f"Created {len(periods)} test periods\n")

# ============================================================================
# TEST WITHOUT REGIME FILTER
# ============================================================================

print("="*80)
print("BASELINE: WITHOUT REGIME FILTER")
print("="*80 + "\n")

results_no_filter = []

for i, period in enumerate(periods, 1):
    try:
        strategy = MeanReversionStrategy(
            lookback_period=BEST_PARAMS['lookback_period'],
            top_n=BEST_PARAMS['top_n'],
            min_drop_pct=BEST_PARAMS['min_drop_pct'],
            regime_filter=False
        )
        
        backtester = Backtester(
            initial_capital=INITIAL_CAPITAL,
            transaction_cost=TRANSACTION_COST,
            rebalance_frequency=BEST_PARAMS['rebalance_frequency'],
            verbose=False
        )
        
        result = backtester.run(period['data'], strategy)
        
        results_no_filter.append({
            'period': i,
            'start': period['start'],
            'end': period['end'],
            'sharpe': result['sharpe_ratio'],
            'return': result['annualized_return_pct'],
            'vol': result['annualized_volatility_pct'],
            'dd': result['max_drawdown_pct']
        })
        
        print(f"Period {i}: Sharpe {result['sharpe_ratio']:>6.3f} | Return {result['annualized_return_pct']:>7.2f}%")
        
    except Exception as e:
        print(f"Period {i}: Error - {str(e)}")
        continue

# ============================================================================
# TEST WITH REGIME FILTER (10% volatility)
# ============================================================================

print("\n" + "="*80)
print("WITH REGIME FILTER (10% min volatility)")
print("="*80 + "\n")

results_with_filter = []

for i, period in enumerate(periods, 1):
    try:
        strategy = MeanReversionStrategy(
            lookback_period=BEST_PARAMS['lookback_period'],
            top_n=BEST_PARAMS['top_n'],
            min_drop_pct=BEST_PARAMS['min_drop_pct'],
            regime_filter=True,
            regime_lookback=20,
            min_volatility=0.10
        )
        
        backtester = Backtester(
            initial_capital=INITIAL_CAPITAL,
            transaction_cost=TRANSACTION_COST,
            rebalance_frequency=BEST_PARAMS['rebalance_frequency'],
            verbose=False
        )
        
        result = backtester.run(period['data'], strategy)
        
        results_with_filter.append({
            'period': i,
            'start': period['start'],
            'end': period['end'],
            'sharpe': result['sharpe_ratio'],
            'return': result['annualized_return_pct'],
            'vol': result['annualized_volatility_pct'],
            'dd': result['max_drawdown_pct']
        })
        
        print(f"Period {i}: Sharpe {result['sharpe_ratio']:>6.3f} | Return {result['annualized_return_pct']:>7.2f}%")
        
    except Exception as e:
        print(f"Period {i}: Error - {str(e)}")
        continue

# ============================================================================
# COMPARISON
# ============================================================================

df_no_filter = pd.DataFrame(results_no_filter)
df_with_filter = pd.DataFrame(results_with_filter)

print("\n" + "="*80)
print("CONSISTENCY COMPARISON")
print("="*80 + "\n")

print("WITHOUT REGIME FILTER:")
print(f"  Mean Sharpe:        {df_no_filter['sharpe'].mean():>6.3f} (±{df_no_filter['sharpe'].std():.3f})")
print(f"  Positive Periods:   {(df_no_filter['sharpe'] > 0).sum()}/{len(df_no_filter)} ({(df_no_filter['sharpe'] > 0).sum()/len(df_no_filter)*100:.1f}%)")
print(f"  Sharpe > 1.0:       {(df_no_filter['sharpe'] > 1.0).sum()}/{len(df_no_filter)} ({(df_no_filter['sharpe'] > 1.0).sum()/len(df_no_filter)*100:.1f}%)")
print(f"  Best/Worst Sharpe:  {df_no_filter['sharpe'].max():.3f} / {df_no_filter['sharpe'].min():.3f}")

print("\nWITH REGIME FILTER (10%):")
print(f"  Mean Sharpe:        {df_with_filter['sharpe'].mean():>6.3f} (±{df_with_filter['sharpe'].std():.3f})")
print(f"  Positive Periods:   {(df_with_filter['sharpe'] > 0).sum()}/{len(df_with_filter)} ({(df_with_filter['sharpe'] > 0).sum()/len(df_with_filter)*100:.1f}%)")
print(f"  Sharpe > 1.0:       {(df_with_filter['sharpe'] > 1.0).sum()}/{len(df_with_filter)} ({(df_with_filter['sharpe'] > 1.0).sum()/len(df_with_filter)*100:.1f}%)")
print(f"  Best/Worst Sharpe:  {df_with_filter['sharpe'].max():.3f} / {df_with_filter['sharpe'].min():.3f}")

print("\nIMPROVEMENT:")
sharpe_std_improvement = ((df_no_filter['sharpe'].std() - df_with_filter['sharpe'].std()) / df_no_filter['sharpe'].std()) * 100
mean_sharpe_change = ((df_with_filter['sharpe'].mean() - df_no_filter['sharpe'].mean()) / df_no_filter['sharpe'].mean()) * 100

print(f"  Mean Sharpe Change:      {mean_sharpe_change:>+6.1f}%")
print(f"  Volatility Reduction:    {sharpe_std_improvement:>+6.1f}%")
print(f"  Consistency Score:       {(df_with_filter['sharpe'] > 0).sum()/len(df_with_filter)*100:.1f}% vs {(df_no_filter['sharpe'] > 0).sum()/len(df_no_filter)*100:.1f}%")

print("\n" + "="*80)
print("VERDICT")
print("="*80 + "\n")

if sharpe_std_improvement > 10 and mean_sharpe_change > -5:
    print("✓ REGIME FILTER IMPROVES CONSISTENCY")
    print("  Lower variability across periods with minimal return sacrifice")
elif mean_sharpe_change > 5:
    print("✓ REGIME FILTER IMPROVES RETURNS")
    print("  Higher average Sharpe across periods")
else:
    print("✗ REGIME FILTER DOES NOT HELP")
    print("  Stick with baseline (no filter)")

print("\n" + "="*80 + "\n")
