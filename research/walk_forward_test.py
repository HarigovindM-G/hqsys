"""
Walk-Forward Test for Mean Reversion Strategy
Tests parameter robustness across different time periods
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
print("WALK-FORWARD TEST")
print("Mean Reversion Strategy - Parameter Validation")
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

# Backtest settings
INITIAL_CAPITAL = 1000000
TRANSACTION_COST = 0.001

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
# SPLIT DATA INTO PERIODS
# ============================================================================

print("="*80)
print("TIME PERIOD SPLITS")
print("="*80)

# Define time periods (quarterly or 6-month periods)
all_dates = sorted(data['date'].unique())
min_date = data['date'].min()
max_date = data['date'].max()

# Create 6-month rolling windows
periods = []
current_date = min_date

while current_date < max_date:
    period_end = current_date + pd.DateOffset(months=6)
    if period_end > max_date:
        period_end = max_date
    
    period_data = data[(data['date'] >= current_date) & (data['date'] < period_end)]
    
    if len(period_data) > 100:  # Ensure enough data
        periods.append({
            'start': current_date,
            'end': period_end,
            'data': period_data,
            'days': len(period_data['date'].unique())
        })
    
    current_date = current_date + pd.DateOffset(months=3)  # 3-month step for overlap

print(f"\nCreated {len(periods)} overlapping 6-month periods\n")

for i, period in enumerate(periods, 1):
    print(f"Period {i}: {period['start'].date()} to {period['end'].date()} ({period['days']} days)")

# ============================================================================
# RUN WALK-FORWARD TEST
# ============================================================================

print("\n" + "="*80)
print("RUNNING BACKTESTS ON EACH PERIOD")
print("="*80 + "\n")

results_list = []

for i, period in enumerate(periods, 1):
    print(f"[{i}/{len(periods)}] Testing period: {period['start'].date()} to {period['end'].date()}")
    
    try:
        # Create strategy
        strategy = MeanReversionStrategy(
            lookback_period=BEST_PARAMS['lookback_period'],
            top_n=BEST_PARAMS['top_n'],
            min_drop_pct=BEST_PARAMS['min_drop_pct']
        )
        
        # Create backtester (verbose=False for speed)
        backtester = Backtester(
            initial_capital=INITIAL_CAPITAL,
            transaction_cost=TRANSACTION_COST,
            rebalance_frequency=BEST_PARAMS['rebalance_frequency'],
            verbose=False
        )
        
        # Run backtest
        result = backtester.run(period['data'], strategy)
        
        # Store results
        period_result = {
            'period': i,
            'start_date': period['start'],
            'end_date': period['end'],
            'days': period['days'],
            'total_return': result['total_return_pct'],
            'annualized_return': result['annualized_return_pct'],
            'annualized_volatility': result['annualized_volatility_pct'],
            'sharpe_ratio': result['sharpe_ratio'],
            'max_drawdown': result['max_drawdown_pct'],
            'win_rate': result['win_rate_pct']
        }
        
        results_list.append(period_result)
        
        print(f"  ✓ Sharpe: {result['sharpe_ratio']:>6.3f} | Return: {result['annualized_return_pct']:>7.2f}% | "
              f"Vol: {result['annualized_volatility_pct']:>6.2f}% | DD: {result['max_drawdown_pct']:>7.2f}%\n")
        
    except Exception as e:
        print(f"  ✗ Error: {str(e)}\n")
        continue

# Convert to DataFrame
results_df = pd.DataFrame(results_list)

# ============================================================================
# ANALYZE RESULTS
# ============================================================================

print("="*80)
print("WALK-FORWARD TEST RESULTS SUMMARY")
print("="*80 + "\n")

print(f"OVERALL STATISTICS (across {len(results_df)} periods)")
print("-" * 80)
print(f"  Sharpe Ratio:          {results_df['sharpe_ratio'].mean():>8.3f}  (±{results_df['sharpe_ratio'].std():.3f})")
print(f"  Annualized Return:     {results_df['annualized_return'].mean():>8.2f}% (±{results_df['annualized_return'].std():.2f}%)")
print(f"  Annualized Volatility: {results_df['annualized_volatility'].mean():>8.2f}% (±{results_df['annualized_volatility'].std():.2f}%)")
print(f"  Max Drawdown:          {results_df['max_drawdown'].mean():>8.2f}% (±{results_df['max_drawdown'].std():.2f}%)")
print(f"  Win Rate:              {results_df['win_rate'].mean():>8.2f}% (±{results_df['win_rate'].std():.2f}%)")

print(f"\nCONSISTENCY METRICS")
print("-" * 80)
positive_sharpe_pct = (results_df['sharpe_ratio'] > 0).sum() / len(results_df) * 100
positive_return_pct = (results_df['annualized_return'] > 0).sum() / len(results_df) * 100

print(f"  Periods with Positive Sharpe:  {positive_sharpe_pct:>6.1f}%")
print(f"  Periods with Positive Returns: {positive_return_pct:>6.1f}%")
print(f"  Best Sharpe:                   {results_df['sharpe_ratio'].max():>6.3f}")
print(f"  Worst Sharpe:                  {results_df['sharpe_ratio'].min():>6.3f}")
print(f"  Best Return:                   {results_df['annualized_return'].max():>6.2f}%")
print(f"  Worst Return:                  {results_df['annualized_return'].min():>6.2f}%")

print("\n" + "="*80)
print("PERIOD-BY-PERIOD BREAKDOWN")
print("="*80 + "\n")

print(f"{'Period':<8} {'Start Date':<12} {'End Date':<12} {'Days':<6} {'Sharpe':<8} {'Return%':<9} {'Vol%':<8} {'MaxDD%':<8}")
print("-" * 80)

for _, row in results_df.iterrows():
    print(f"{row['period']:<8} {row['start_date'].strftime('%Y-%m-%d'):<12} {row['end_date'].strftime('%Y-%m-%d'):<12} "
          f"{int(row['days']):<6} {row['sharpe_ratio']:>7.3f}  {row['annualized_return']:>8.2f}  "
          f"{row['annualized_volatility']:>7.2f}  {row['max_drawdown']:>7.2f}")

# Save results
results_df.to_csv('walk_forward_test_results.csv', index=False)
print(f"\n✓ Saved detailed results to walk_forward_test_results.csv")

print("\n" + "="*80)
print("VALIDATION ASSESSMENT")
print("="*80 + "\n")

mean_sharpe = results_df['sharpe_ratio'].mean()
std_sharpe = results_df['sharpe_ratio'].std()

if positive_sharpe_pct >= 70 and mean_sharpe > 0.5:
    verdict = "✓ PASSED - Strategy shows robust performance across time periods"
elif positive_sharpe_pct >= 50 and mean_sharpe > 0:
    verdict = "⚠ CAUTION - Strategy shows moderate consistency, may be period-dependent"
else:
    verdict = "✗ FAILED - Strategy shows poor consistency, likely overfitted"

print(f"Verdict: {verdict}\n")

print(f"Interpretation:")
print(f"  - Average Sharpe of {mean_sharpe:.3f} suggests {'strong' if mean_sharpe > 1.0 else 'moderate' if mean_sharpe > 0.5 else 'weak'} risk-adjusted returns")
print(f"  - {positive_sharpe_pct:.0f}% positive Sharpe periods indicates {'high' if positive_sharpe_pct >= 70 else 'moderate' if positive_sharpe_pct >= 50 else 'low'} consistency")
print(f"  - Sharpe std dev of {std_sharpe:.3f} shows {'high' if std_sharpe > 1.0 else 'moderate' if std_sharpe > 0.5 else 'low'} variability across periods")

print("\n" + "="*80)
print("WALK-FORWARD TEST COMPLETE")
print("="*80 + "\n")
