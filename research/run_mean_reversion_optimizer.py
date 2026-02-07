"""
Run Mean Reversion Strategy Optimization
Test multiple parameter combinations to find optimal settings for short-term oversold bounce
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
print("MEAN REVERSION STRATEGY OPTIMIZATION")
print("Short-term Oversold Bounce")
print("="*80)

# ============================================================================
# CONFIGURATION
# ============================================================================

DATA_FILE = '../data/data/clean/nifty150midcap_clean.parquet'

# Parameter grid for optimization
LOOKBACK_PERIODS = [2, 3, 5, 7]                    # Days to measure drop
PORTFOLIO_SIZES = [5, 8, 10, 15, 20]               # Number of stocks to buy
MIN_DROP_PCTS = [0.03, 0.05, 0.08, 0.10]          # Minimum % drop to qualify
REBALANCE_FREQUENCIES = [3, 5, 7, 10]             # Days between rebalances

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
print(f"  Stocks: {data['Symbol'].nunique()}")

# ============================================================================
# RUN OPTIMIZATION
# ============================================================================

print("\n" + "="*80)
print("PARAMETER GRID")
print("="*80)
print(f"  Lookback periods: {LOOKBACK_PERIODS} days")
print(f"  Portfolio sizes: {PORTFOLIO_SIZES} stocks")
print(f"  Min drop %: {[f'{x*100:.0f}%' for x in MIN_DROP_PCTS]}")
print(f"  Rebalance freq: {REBALANCE_FREQUENCIES} days")

total_combinations = (len(LOOKBACK_PERIODS) * len(PORTFOLIO_SIZES) * 
                     len(MIN_DROP_PCTS) * len(REBALANCE_FREQUENCIES))
print(f"\nTotal combinations: {total_combinations}")
print(f"Running in silent mode (verbose=False) for speed...")
print("="*80 + "\n")

# Build parameter grid
param_grid = []
for lookback in LOOKBACK_PERIODS:
    for top_n in PORTFOLIO_SIZES:
        for min_drop in MIN_DROP_PCTS:
            for rebal_freq in REBALANCE_FREQUENCIES:
                param_grid.append({
                    'strategy_params': {
                        'lookback_period': lookback,
                        'top_n': top_n,
                        'min_drop_pct': min_drop
                    },
                    'backtest_params': {
                        'initial_capital': INITIAL_CAPITAL,
                        'transaction_cost': TRANSACTION_COST,
                        'rebalance_frequency': rebal_freq
                    }
                })

print(f"Starting optimization of {len(param_grid)} combinations...")
print("This may take several minutes...\n")

# Run optimization
results_list = []

for idx, params in enumerate(param_grid, 1):
    strat_params = params['strategy_params']
    backtest_params = params['backtest_params']
    
    print(f"[{idx}/{len(param_grid)}] Testing: lookback={strat_params['lookback_period']}, "
          f"top_n={strat_params['top_n']}, min_drop={strat_params['min_drop_pct']*100:.0f}%, "
          f"rebal={backtest_params['rebalance_frequency']}")
    
    try:
        # Create strategy
        strategy = MeanReversionStrategy(**strat_params)
        
        # Create backtester with verbose=False for speed
        backtester = Backtester(**backtest_params, verbose=False)
        
        # Run backtest
        result = backtester.run(data, strategy)
        
        # Combine params and results
        combined = {
            'lookback_period': strat_params['lookback_period'],
            'top_n': strat_params['top_n'],
            'min_drop_pct': strat_params['min_drop_pct'],
            'rebalance_freq': backtest_params['rebalance_frequency'],
            'total_return': result['total_return_pct'],
            'annualized_return': result['annualized_return_pct'],
            'annualized_volatility': result['annualized_volatility_pct'],
            'sharpe_ratio': result['sharpe_ratio'],
            'max_drawdown': result['max_drawdown_pct'],
            'win_rate': result['win_rate_pct']
        }
        
        results_list.append(combined)
        
        print(f"  ✓ Sharpe: {result['sharpe_ratio']:.3f} | Return: {result['total_return_pct']:.2f}% | "
              f"Vol: {result['annualized_volatility_pct']:.2f}% | DD: {result['max_drawdown_pct']:.2f}%")
        
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        continue

# Convert to DataFrame
results = pd.DataFrame(results_list)

# Save results
results.to_csv('mean_reversion_optimization_results.csv', index=False)
print(f"\n✓ Saved results to mean_reversion_optimization_results.csv")

# ============================================================================
# ANALYZE RESULTS
# ============================================================================

print("\n" + "="*80)
print("TOP 10 RESULTS BY SHARPE RATIO")
print("="*80)

# Sort by Sharpe ratio
top_10 = results.nlargest(10, 'sharpe_ratio')

print("\n{:<4} {:<8} {:<6} {:<8} {:<10} {:<10} {:<10} {:<10} {:<10}".format(
    "Rank", "Lookback", "Top_N", "MinDrop%", "Rebal_Freq", "Sharpe", "Return%", "Vol%", "MaxDD%"
))
print("-" * 100)

for idx, (i, row) in enumerate(top_10.iterrows(), 1):
    print("{:<4} {:<8} {:<6} {:<8} {:<10} {:<10.3f} {:<10.2f} {:<10.2f} {:<10.2f}".format(
        idx,
        int(row['lookback_period']),
        int(row['top_n']),
        f"{row['min_drop_pct']*100:.0f}%",
        int(row['rebalance_freq']),
        row['sharpe_ratio'],
        row['total_return'],
        row['annualized_volatility'],
        row['max_drawdown']
    ))

# ============================================================================
# PARAMETER SENSITIVITY ANALYSIS
# ============================================================================

print("\n\n" + "="*80)
print("PARAMETER SENSITIVITY ANALYSIS")
print("="*80)

# Group by each parameter and calculate mean Sharpe
print("\n--- LOOKBACK PERIOD vs SHARPE RATIO ---")
lookback_analysis = results.groupby('lookback_period')['sharpe_ratio'].agg(['mean', 'std', 'max'])
for period, row in lookback_analysis.iterrows():
    print(f"  {int(period):2d} days: Mean Sharpe = {row['mean']:.3f} (±{row['std']:.3f}), Best = {row['max']:.3f}")

print("\n--- PORTFOLIO SIZE vs SHARPE RATIO ---")
size_analysis = results.groupby('top_n')['sharpe_ratio'].agg(['mean', 'std', 'max'])
for size, row in size_analysis.iterrows():
    print(f"  {int(size):2d} stocks: Mean Sharpe = {row['mean']:.3f} (±{row['std']:.3f}), Best = {row['max']:.3f}")

print("\n--- MINIMUM DROP % vs SHARPE RATIO ---")
drop_analysis = results.groupby('min_drop_pct')['sharpe_ratio'].agg(['mean', 'std', 'max'])
for drop, row in drop_analysis.iterrows():
    print(f"  {drop*100:4.0f}%: Mean Sharpe = {row['mean']:.3f} (±{row['std']:.3f}), Best = {row['max']:.3f}")

print("\n--- REBALANCE FREQUENCY vs SHARPE RATIO ---")
rebal_analysis = results.groupby('rebalance_freq')['sharpe_ratio'].agg(['mean', 'std', 'max'])
for freq, row in rebal_analysis.iterrows():
    print(f"  {int(freq):2d} days: Mean Sharpe = {row['mean']:.3f} (±{row['std']:.3f}), Best = {row['max']:.3f}")

# ============================================================================
# RECOMMENDATIONS
# ============================================================================

print("\n\n" + "="*80)
print("FINAL RECOMMENDATIONS")
print("="*80)

best_sharpe = results.nlargest(1, 'sharpe_ratio').iloc[0]
best_return = results.nlargest(1, 'total_return').iloc[0]
best_dd = results.nsmallest(1, 'max_drawdown').iloc[0]

print("\n1. BEST RISK-ADJUSTED (Highest Sharpe Ratio):")
print(f"   Lookback: {int(best_sharpe['lookback_period'])} days")
print(f"   Portfolio: {int(best_sharpe['top_n'])} stocks")
print(f"   Min Drop: {best_sharpe['min_drop_pct']*100:.0f}%")
print(f"   Rebalance: Every {int(best_sharpe['rebalance_freq'])} days")
print(f"   → Sharpe Ratio: {best_sharpe['sharpe_ratio']:.3f}")
print(f"   → Annualized Return: {best_sharpe['annualized_return']:.2f}%")
print(f"   → Volatility: {best_sharpe['annualized_volatility']:.2f}%")
print(f"   → Max Drawdown: {best_sharpe['max_drawdown']:.2f}%")

print("\n2. HIGHEST RETURN:")
print(f"   Lookback: {int(best_return['lookback_period'])} days")
print(f"   Portfolio: {int(best_return['top_n'])} stocks")
print(f"   Min Drop: {best_return['min_drop_pct']*100:.0f}%")
print(f"   Rebalance: Every {int(best_return['rebalance_freq'])} days")
print(f"   → Total Return: {best_return['total_return']:.2f}%")
print(f"   → Annualized Return: {best_return['annualized_return']:.2f}%")
print(f"   → Sharpe Ratio: {best_return['sharpe_ratio']:.3f}")
print(f"   → Max Drawdown: {best_return['max_drawdown']:.2f}%")

print("\n3. LOWEST DRAWDOWN (Most Conservative):")
print(f"   Lookback: {int(best_dd['lookback_period'])} days")
print(f"   Portfolio: {int(best_dd['top_n'])} stocks")
print(f"   Min Drop: {best_dd['min_drop_pct']*100:.0f}%")
print(f"   Rebalance: Every {int(best_dd['rebalance_freq'])} days")
print(f"   → Max Drawdown: {best_dd['max_drawdown']:.2f}%")
print(f"   → Annualized Return: {best_dd['annualized_return']:.2f}%")
print(f"   → Sharpe Ratio: {best_dd['sharpe_ratio']:.3f}")

# ============================================================================
# USAGE EXAMPLE
# ============================================================================

print("\n\n" + "="*80)
print("HOW TO USE THE BEST PARAMETERS")
print("="*80)

print(f"""
# Use the best Sharpe ratio configuration:

from strategies.mean_reversion_strategy import MeanReversionStrategy
from backtest.backtester import Backtester

strategy = MeanReversionStrategy(
    lookback_period={int(best_sharpe['lookback_period'])},
    top_n={int(best_sharpe['top_n'])},
    min_drop_pct={best_sharpe['min_drop_pct']:.2f}
)

backtester = Backtester(
    initial_capital=1000000,
    rebalance_frequency={int(best_sharpe['rebalance_freq'])},
    vol_target=0.15,      # Optional: Add volatility targeting
    max_leverage=1.0
)

results = backtester.run(data, strategy)
backtester.print_results(results)
""")

print("="*80)
print("OPTIMIZATION COMPLETE!")
print("="*80)
print("\nFiles generated:")
print("  ✓ mean_reversion_optimization_results.csv")
print("\n" + "="*80 + "\n")
