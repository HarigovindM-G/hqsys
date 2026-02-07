"""
Run Momentum Strategy Optimization
This script will test multiple parameter combinations and find the best settings
"""

import pandas as pd
import numpy as np
import sys
import os
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path so we can import from strategies and backtest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from strategy_optimizer import run_momentum_optimization, StrategyOptimizer

# Import your existing classes (adjust paths as needed)
# Assuming you have these in your working directory:
# - momentum_strategy.py (contains MomentumStrategy class)
# - backtester.py (contains Backtester class)

print("\n" + "="*80)
print("MOMENTUM STRATEGY OPTIMIZATION")
print("="*80)
print("\nThis will test multiple parameter combinations to find optimal settings.")
print("\nPlease ensure you have:")
print("  1. momentum_strategy.py with MomentumStrategy class")
print("  2. backtester.py with Backtester class")
print("  3. Your cleaned stock data CSV file")
print("="*80 + "\n")

# ============================================================================
# CONFIGURATION
# ============================================================================

# Data file path
DATA_FILE = '../data/data/clean/nifty150midcap_clean.parquet'  # Adjust this to your file path

# Optimization parameters - you can customize these
# Note: lookback periods must match the momentum columns in your data
# Available: momentum_5, momentum_10, momentum_20, momentum_50, momentum_200
LOOKBACK_PERIODS = [5, 10, 20, 50]                 # Days to look back for momentum
PORTFOLIO_SIZES = [5, 10, 15, 20]                  # Number of stocks to hold
REBALANCE_FREQUENCIES = [5, 7, 10, 15, 20, 30]    # Days between rebalances

# Backtest settings
INITIAL_CAPITAL = 1000000      # Starting capital (₹10 lakhs)
TRANSACTION_COST = 0.001       # 0.1% transaction cost

# ============================================================================
# LOAD DATA
# ============================================================================

print(f"Loading data from {DATA_FILE}...")
try:
    data = pd.read_parquet(DATA_FILE)
    data['date'] = pd.to_datetime(data['date'])
    
    print(f"✓ Loaded {len(data)} rows")
    print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
    print(f"  Stocks: {data['Symbol'].nunique()}")
    print(f"  Columns: {list(data.columns)}")
    
except FileNotFoundError:
    print(f"\n✗ Error: Could not find {DATA_FILE}")
    print("Please update DATA_FILE variable with the correct path.")
    sys.exit(1)
except Exception as e:
    print(f"\n✗ Error loading data: {str(e)}")
    sys.exit(1)

# ============================================================================
# IMPORT STRATEGY AND BACKTESTER
# ============================================================================

print("\nImporting strategy and backtester classes...")

try:
    # Try to import from your existing files
    from strategies.momentum_strategy import MomentumStrategy
    from backtest.backtester import Backtester
    print("✓ Successfully imported MomentumStrategy and Backtester")
    
except ImportError as e:
    print(f"\n✗ Import Error: {str(e)}")
    print("\nPlease ensure you have:")
    print("  - momentum_strategy.py with MomentumStrategy class")
    print("  - backtester.py with Backtester class")
    print("\nOr update the import statements in this script.")
    sys.exit(1)

# ============================================================================
# RUN OPTIMIZATION
# ============================================================================

print("\n" + "="*80)
print("STARTING OPTIMIZATION")
print("="*80)
print(f"\nParameter Grid:")
print(f"  Lookback periods: {LOOKBACK_PERIODS}")
print(f"  Portfolio sizes: {PORTFOLIO_SIZES}")
print(f"  Rebalance frequencies: {REBALANCE_FREQUENCIES}")
print(f"\nTotal combinations: {len(LOOKBACK_PERIODS) * len(PORTFOLIO_SIZES) * len(REBALANCE_FREQUENCIES)}")
print(f"\nThis may take several minutes...")
print("="*80 + "\n")

# Run the optimization
optimizer = run_momentum_optimization(
    strategy_class=MomentumStrategy,
    backtester_class=Backtester,
    data=data,
    lookback_periods=LOOKBACK_PERIODS,
    portfolio_sizes=PORTFOLIO_SIZES,
    rebalance_frequencies=REBALANCE_FREQUENCIES,
    initial_capital=INITIAL_CAPITAL,
    transaction_cost=TRANSACTION_COST
)

# ============================================================================
# ANALYZE RESULTS
# ============================================================================

print("\n\n" + "="*80)
print("PARAMETER SENSITIVITY ANALYSIS")
print("="*80)

# Analyze how each parameter affects Sharpe ratio
sensitivity = optimizer.plot_parameter_sensitivity(metric='sharpe_ratio')

print("\n--- LOOKBACK PERIOD vs SHARPE RATIO ---")
if 'lookback_period' in sensitivity:
    stats_dict = sensitivity['lookback_period']
    if 'mean' in stats_dict and 'std' in stats_dict:
        for period in sorted(stats_dict['mean'].keys()):
            mean_val = stats_dict['mean'][period]
            std_val = stats_dict['std'][period]
            print(f"  {int(float(period)):3d} days: Mean Sharpe = {mean_val:.3f} (±{std_val:.3f})")

print("\n--- PORTFOLIO SIZE vs SHARPE RATIO ---")
if 'top_n' in sensitivity:
    stats_dict = sensitivity['top_n']
    if 'mean' in stats_dict and 'std' in stats_dict:
        for size in sorted(stats_dict['mean'].keys()):
            mean_val = stats_dict['mean'][size]
            std_val = stats_dict['std'][size]
            print(f"  {int(float(size)):2d} stocks: Mean Sharpe = {mean_val:.3f} (±{std_val:.3f})")

print("\n--- REBALANCE FREQUENCY vs SHARPE RATIO ---")
if 'rebalance_freq' in sensitivity:
    stats_dict = sensitivity['rebalance_freq']
    if 'mean' in stats_dict and 'std' in stats_dict:
        for freq in sorted(stats_dict['mean'].keys()):
            mean_val = stats_dict['mean'][freq]
            std_val = stats_dict['std'][freq]
            print(f"  {int(float(freq)):2d} days: Mean Sharpe = {mean_val:.3f} (±{std_val:.3f})")

# ============================================================================
# FINAL RECOMMENDATIONS
# ============================================================================

print("\n\n" + "="*80)
print("RECOMMENDATIONS")
print("="*80)

# Check if we have valid results
try:
    best_sharpe = optimizer.get_best_parameters(metric='sharpe_ratio', top_n=1).iloc[0]
    
    print("\n1. BEST RISK-ADJUSTED PERFORMANCE (Highest Sharpe Ratio):")
    print(f"   Lookback: {best_sharpe['lookback_period']} days")
    print(f"   Portfolio: {best_sharpe['top_n']} stocks")
    print(f"   Rebalance: Every {best_sharpe['rebalance_freq']} days")
    print(f"   → Sharpe Ratio: {best_sharpe['sharpe_ratio']:.3f}")
    print(f"   → Total Return: {best_sharpe['total_return']:.2f}%")
    print(f"   → Max Drawdown: {best_sharpe['max_drawdown']:.2f}%")
    
except (IndexError, KeyError) as e:
    print("\n⚠ No valid results with complete metrics available.")
    print(f"  Error: {str(e)}")
    print("\n  This could mean:")
    print("  - All backtest runs failed")
    print("  - Results are missing required metrics")
    print("\n  Please check the optimization_results.csv file for details.")

try:
    best_return = optimizer.get_best_parameters(metric='total_return', top_n=1).iloc[0]
    
    print("\n2. HIGHEST TOTAL RETURN:")
    print(f"   Lookback: {best_return['lookback_period']} days")
    print(f"   Portfolio: {best_return['top_n']} stocks")
    print(f"   Rebalance: Every {best_return['rebalance_freq']} days")
    print(f"   → Total Return: {best_return['total_return']:.2f}%")
    print(f"   → Sharpe Ratio: {best_return['sharpe_ratio']:.3f}")
    print(f"   → Max Drawdown: {best_return['max_drawdown']:.2f}%")
    
except (IndexError, KeyError):
    pass  # Already reported above

try:
    best_dd = optimizer.get_best_parameters(metric='max_drawdown', top_n=1).iloc[0]
    
    print("\n3. LOWEST DRAWDOWN (Most Conservative):")
    print(f"   Lookback: {best_dd['lookback_period']} days")
    print(f"   Portfolio: {best_dd['top_n']} stocks")
    print(f"   Rebalance: Every {best_dd['rebalance_freq']} days")
    print(f"   → Max Drawdown: {best_dd['max_drawdown']:.2f}%")
    print(f"   → Total Return: {best_dd['total_return']:.2f}%")
    print(f"   → Sharpe Ratio: {best_dd['sharpe_ratio']:.3f}")
    
except (IndexError, KeyError):
    pass  # Already reported above

print("\n" + "="*80)
print("FILES GENERATED:")
print("="*80)
print("  ✓ optimization_results.csv    - Full results for all combinations")
print("  ✓ optimization_report.txt     - Detailed analysis report")
print("\nOptimization complete! Review the files for detailed analysis.")
print("="*80 + "\n")