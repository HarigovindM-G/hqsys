#!/usr/bin/env python3
"""
CRITICAL VALIDATION SCRIPT - DO NOT SKIP!
Tests strategy robustness before deploying with real money

Tests:
1. Walk-Forward Analysis (Train/Test Split)
2. Stress Testing (Different Market Conditions)
3. Parameter Robustness (Neighbor Parameters)
"""

import pandas as pd
import numpy as np
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from strategies.momentum_strategy import MomentumStrategy
from backtest.backtester import Backtester
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_FILE = '../data/data/clean/nifty200_clean.parquet'

# Best strategy from optimization
BEST_LOOKBACK = 20
BEST_TOP_N = 5
BEST_REBALANCE = 20

INITIAL_CAPITAL = 1000000
TRANSACTION_COST = 0.001

# ============================================================================
# LOAD DATA
# ============================================================================

print("\n" + "="*80)
print("STRATEGY ROBUSTNESS VALIDATION")
print("="*80)
print("\nBest Strategy Parameters:")
print(f"  Lookback: {BEST_LOOKBACK} days")
print(f"  Portfolio: {BEST_TOP_N} stocks")
print(f"  Rebalance: Every {BEST_REBALANCE} days")
print("="*80 + "\n")

print(f"Loading data from {DATA_FILE}...")
data = pd.read_parquet(DATA_FILE)
data['date'] = pd.to_datetime(data['date'])
print(f"✓ Loaded {len(data)} rows")
print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
print(f"  Stocks: {data['Symbol'].nunique()}\n")

# ============================================================================
# TEST 1: WALK-FORWARD ANALYSIS (Most Important!)
# ============================================================================

print("="*80)
print("TEST 1: WALK-FORWARD ANALYSIS")
print("="*80)
print("Training on 2023-2024, Testing on 2025-2026")
print("This is the CRITICAL test for overfitting!\n")

# Split data
train_data = data[data['date'] < '2025-01-01'].copy()
test_data = data[data['date'] >= '2025-01-01'].copy()

print(f"Train Period: {train_data['date'].min()} to {train_data['date'].max()}")
print(f"  Trading days: {train_data['date'].nunique()}")
print(f"Test Period:  {test_data['date'].min()} to {test_data['date'].max()}")
print(f"  Trading days: {test_data['date'].nunique()}\n")

# Test on training period
print("Running backtest on TRAINING data (2023-2024)...")
strategy_train = MomentumStrategy(lookback_period=BEST_LOOKBACK, top_n=BEST_TOP_N)
backtester_train = Backtester(
    initial_capital=INITIAL_CAPITAL,
    transaction_cost=TRANSACTION_COST,
    rebalance_frequency=BEST_REBALANCE
)
train_results = backtester_train.run(train_data, strategy_train)

print(f"\nTRAINING RESULTS:")
print(f"  Total Return:      {train_results['total_return']:.2f}%")
print(f"  Annualized Return: {train_results['annualized_return']:.2f}%")
print(f"  Sharpe Ratio:      {train_results['sharpe_ratio']:.2f}")
print(f"  Max Drawdown:      {train_results['max_drawdown']:.2f}%")
print(f"  Win Rate:          {train_results['win_rate']:.2f}%")

# Test on test period (UNSEEN DATA!)
print("\n" + "-"*80)
print("Running backtest on TEST data (2025-2026) - UNSEEN DATA!")
strategy_test = MomentumStrategy(lookback_period=BEST_LOOKBACK, top_n=BEST_TOP_N)
backtester_test = Backtester(
    initial_capital=INITIAL_CAPITAL,
    transaction_cost=TRANSACTION_COST,
    rebalance_frequency=BEST_REBALANCE
)
test_results = backtester_test.run(test_data, strategy_test)

print(f"\nTEST RESULTS (UNSEEN DATA):")
print(f"  Total Return:      {test_results['total_return']:.2f}%")
print(f"  Annualized Return: {test_results['annualized_return']:.2f}%")
print(f"  Sharpe Ratio:      {test_results['sharpe_ratio']:.2f}")
print(f"  Max Drawdown:      {test_results['max_drawdown']:.2f}%")
print(f"  Win Rate:          {test_results['win_rate']:.2f}%")

# Calculate degradation
sharpe_degradation = ((train_results['sharpe_ratio'] - test_results['sharpe_ratio']) / 
                      train_results['sharpe_ratio'] * 100)
return_degradation = ((train_results['annualized_return'] - test_results['annualized_return']) / 
                      train_results['annualized_return'] * 100)

print("\n" + "="*80)
print("WALK-FORWARD VALIDATION RESULTS:")
print("="*80)
print(f"Sharpe Degradation: {sharpe_degradation:.1f}%")
print(f"Return Degradation: {return_degradation:.1f}%")

if test_results['sharpe_ratio'] >= 2.0:
    print(f"\n✅ PASSED! Sharpe Ratio on unseen data: {test_results['sharpe_ratio']:.2f} >= 2.0")
    print("   Strategy appears ROBUST on out-of-sample data")
elif test_results['sharpe_ratio'] >= 1.5:
    print(f"\n⚠️  WARNING! Sharpe Ratio on unseen data: {test_results['sharpe_ratio']:.2f}")
    print("   Strategy degraded but still reasonable")
    print("   Consider more conservative position sizing")
else:
    print(f"\n❌ FAILED! Sharpe Ratio on unseen data: {test_results['sharpe_ratio']:.2f} < 1.5")
    print("   Strategy appears OVERFITTED")
    print("   DO NOT deploy with real money without further analysis")

# ============================================================================
# TEST 2: STRESS TESTING
# ============================================================================

print("\n\n" + "="*80)
print("TEST 2: STRESS TESTING")
print("="*80)
print("Testing performance in different market conditions\n")

# We only have 2023-2026 data, so let's test different periods
periods = [
    ("Full Period", data['date'].min(), data['date'].max()),
    ("Early 2023 (Bull)", '2023-01-01', '2023-06-30'),
    ("Mid 2024 (Mixed)", '2024-04-01', '2024-09-30'),
    ("Late 2025 (Recent)", '2025-07-01', '2025-12-31'),
]

stress_results = []

for period_name, start, end in periods:
    period_data = data[(data['date'] >= start) & (data['date'] <= end)].copy()
    
    if len(period_data) < 100:  # Not enough data
        continue
    
    strategy = MomentumStrategy(lookback_period=BEST_LOOKBACK, top_n=BEST_TOP_N)
    backtester = Backtester(
        initial_capital=INITIAL_CAPITAL,
        transaction_cost=TRANSACTION_COST,
        rebalance_frequency=BEST_REBALANCE
    )
    
    try:
        result = backtester.run(period_data, strategy)
        stress_results.append({
            'Period': period_name,
            'Start': start,
            'End': end,
            'Days': period_data['date'].nunique(),
            'Return%': result['total_return'],
            'Sharpe': result['sharpe_ratio'],
            'MaxDD%': result['max_drawdown'],
            'WinRate%': result['win_rate']
        })
    except Exception as e:
        print(f"⚠️  Could not test {period_name}: {str(e)}")

if stress_results:
    stress_df = pd.DataFrame(stress_results)
    print("\nSTRESS TEST RESULTS:")
    print("-"*80)
    print(stress_df.to_string(index=False))
    
    print("\n" + "="*80)
    print("STRESS TEST ANALYSIS:")
    print("="*80)
    
    # Check consistency
    sharpe_std = stress_df['Sharpe'].std()
    sharpe_mean = stress_df['Sharpe'].mean()
    
    if sharpe_std / sharpe_mean < 0.5:
        print(f"✅ CONSISTENT: Sharpe ratio is stable across periods")
        print(f"   Mean Sharpe: {sharpe_mean:.2f}, Std: {sharpe_std:.2f}")
    else:
        print(f"⚠️  INCONSISTENT: Sharpe ratio varies significantly")
        print(f"   Mean Sharpe: {sharpe_mean:.2f}, Std: {sharpe_std:.2f}")
        print(f"   Strategy may be sensitive to market conditions")

# ============================================================================
# TEST 3: PARAMETER ROBUSTNESS
# ============================================================================

print("\n\n" + "="*80)
print("TEST 3: PARAMETER ROBUSTNESS")
print("="*80)
print("Testing nearby parameters to check for overfitting\n")

# Test variations around best parameters
lookback_variations = [BEST_LOOKBACK - 2, BEST_LOOKBACK, BEST_LOOKBACK + 2]
topn_variations = [BEST_TOP_N - 1, BEST_TOP_N, BEST_TOP_N + 1]
rebal_variations = [BEST_REBALANCE - 5, BEST_REBALANCE, BEST_REBALANCE + 5]

robustness_results = []

print("Testing parameter variations...")
for lookback in lookback_variations:
    for top_n in topn_variations:
        for rebal in rebal_variations:
            try:
                strategy = MomentumStrategy(lookback_period=lookback, top_n=top_n)
                backtester = Backtester(
                    initial_capital=INITIAL_CAPITAL,
                    transaction_cost=TRANSACTION_COST,
                    rebalance_frequency=rebal
                )
                result = backtester.run(data, strategy)
                
                is_best = (lookback == BEST_LOOKBACK and top_n == BEST_TOP_N and rebal == BEST_REBALANCE)
                
                robustness_results.append({
                    'Lookback': lookback,
                    'Top_N': top_n,
                    'Rebalance': rebal,
                    'Sharpe': result['sharpe_ratio'],
                    'Return%': result['total_return'],
                    'MaxDD%': result['max_drawdown'],
                    'IsBest': '✓' if is_best else ''
                })
            except Exception as e:
                print(f"  Error testing {lookback}/{top_n}/{rebal}: {str(e)}")

if robustness_results:
    robust_df = pd.DataFrame(robustness_results)
    robust_df = robust_df.sort_values('Sharpe', ascending=False)
    
    print("\nPARAMETER ROBUSTNESS TEST:")
    print("-"*80)
    print(robust_df.to_string(index=False))
    
    print("\n" + "="*80)
    print("ROBUSTNESS ANALYSIS:")
    print("="*80)
    
    best_sharpe = robust_df[robust_df['IsBest'] == '✓']['Sharpe'].values[0]
    best_rank = (robust_df['Sharpe'] >= best_sharpe).sum()
    total_combos = len(robust_df)
    
    # Count how many neighbors perform well
    good_neighbors = robust_df[robust_df['Sharpe'] >= best_sharpe * 0.8]
    
    print(f"Best parameter Sharpe: {best_sharpe:.2f}")
    print(f"Rank: {best_rank}/{total_combos}")
    print(f"Neighbors within 80% of best: {len(good_neighbors)}/{total_combos}")
    
    if len(good_neighbors) >= total_combos * 0.4:
        print(f"\n✅ ROBUST: {len(good_neighbors)} out of {total_combos} neighbors perform well")
        print("   Strategy is not overfitted to exact parameters")
    elif len(good_neighbors) >= total_combos * 0.2:
        print(f"\n⚠️  MODERATE: {len(good_neighbors)} out of {total_combos} neighbors perform well")
        print("   Strategy has some robustness but be cautious")
    else:
        print(f"\n❌ FRAGILE: Only {len(good_neighbors)} out of {total_combos} neighbors perform well")
        print("   Strategy may be overfitted to exact parameters")
        print("   DO NOT deploy without further analysis")

# ============================================================================
# FINAL VERDICT
# ============================================================================

print("\n\n" + "="*80)
print("FINAL VALIDATION VERDICT")
print("="*80)

checks_passed = 0
total_checks = 3

# Check 1: Walk-forward
if test_results['sharpe_ratio'] >= 2.0:
    print("✅ Walk-Forward Test: PASSED (Sharpe >= 2.0 on unseen data)")
    checks_passed += 1
elif test_results['sharpe_ratio'] >= 1.5:
    print("⚠️  Walk-Forward Test: MARGINAL (Sharpe >= 1.5 but < 2.0)")
    checks_passed += 0.5
else:
    print("❌ Walk-Forward Test: FAILED (Sharpe < 1.5)")

# Check 2: Stress test
if stress_results:
    if sharpe_std / sharpe_mean < 0.5:
        print("✅ Stress Test: PASSED (Consistent across periods)")
        checks_passed += 1
    else:
        print("⚠️  Stress Test: FAILED (Inconsistent performance)")

# Check 3: Robustness
if robustness_results:
    if len(good_neighbors) >= total_combos * 0.4:
        print("✅ Parameter Robustness: PASSED (Many good neighbors)")
        checks_passed += 1
    elif len(good_neighbors) >= total_combos * 0.2:
        print("⚠️  Parameter Robustness: MARGINAL (Some good neighbors)")
        checks_passed += 0.5
    else:
        print("❌ Parameter Robustness: FAILED (Few good neighbors)")

print("\n" + "="*80)
print(f"SCORE: {checks_passed}/{total_checks} checks passed")
print("="*80)

if checks_passed >= 2.5:
    print("\n🎉 RECOMMENDATION: DEPLOY WITH CONFIDENCE")
    print("   Strategy appears robust and ready for live trading")
    print("   Still recommended: Start with small position sizes")
elif checks_passed >= 1.5:
    print("\n⚠️  RECOMMENDATION: DEPLOY WITH CAUTION")
    print("   Strategy has some concerns but may be viable")
    print("   Use conservative position sizing (50% of planned capital)")
    print("   Monitor closely for first few months")
else:
    print("\n❌ RECOMMENDATION: DO NOT DEPLOY")
    print("   Strategy shows signs of overfitting")
    print("   Go back to research and optimization")
    print("   Consider:")
    print("   - Simpler strategies")
    print("   - Different parameter ranges")
    print("   - Combining with other strategies")

print("\n" + "="*80)
print("Validation complete! Review results carefully before deploying.")
print("="*80 + "\n")
