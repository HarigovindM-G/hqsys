"""
Example: How to use volatility targeting in your backtests

This script shows different ways to use volatility targeting
"""

import pandas as pd
import sys
sys.path.insert(0, '../strategies')
sys.path.insert(0, '../portfolio')

from backtester import Backtester
from momentum_strategy import MomentumStrategy
from mean_reversion_strategy import MeanReversionStrategy
from portfolio_constructor import PortfolioConstructor

# Load data
print("Loading data...")
df = pd.read_parquet('../data/data/clean/nifty200_clean.parquet')
df = df.dropna(subset=['sma_50', 'momentum_50'])
print(f"Loaded {len(df):,} rows\n")

# =============================================================================
# EXAMPLE 1: Single Strategy WITHOUT Vol Targeting (Baseline)
# =============================================================================
print("="*70)
print("EXAMPLE 1: Momentum Strategy - NO Vol Targeting")
print("="*70)

strategy = MomentumStrategy(lookback_period=50, top_n=20)

backtester = Backtester(
    initial_capital=1000000,
    vol_target=None          # Disabled
)

results = backtester.run(df, strategy)
backtester.print_results(results)

# =============================================================================
# EXAMPLE 2: Single Strategy WITH Conservative Vol Targeting
# =============================================================================
print("="*70)
print("EXAMPLE 2: Momentum Strategy - Conservative Vol Targeting (12%)")
print("="*70)

backtester = Backtester(
    initial_capital=1000000,
    vol_target=0.12,         # Conservative 12% target
    max_leverage=1.0,        # No leverage allowed
    min_leverage=0.5         # Stay at least 50% invested
)

results = backtester.run(df, strategy)
backtester.print_results(results)

# =============================================================================
# EXAMPLE 3: Single Strategy WITH Moderate Vol Targeting (Recommended)
# =============================================================================
print("="*70)
print("EXAMPLE 3: Momentum Strategy - Moderate Vol Targeting (15%)")
print("="*70)

backtester = Backtester(
    initial_capital=1000000,
    vol_target=0.15,         # Moderate 15% target
    max_leverage=1.5,        # Can leverage up to 150%
    min_leverage=0.3,        # Can reduce to 30%
    vol_lookback=60          # 60 days lookback
)

results = backtester.run(df, strategy)
backtester.print_results(results)

# =============================================================================
# EXAMPLE 4: Single Strategy WITH Aggressive Vol Targeting
# =============================================================================
print("="*70)
print("EXAMPLE 4: Momentum Strategy - Aggressive Vol Targeting (25%)")
print("="*70)

backtester = Backtester(
    initial_capital=1000000,
    vol_target=0.25,         # Aggressive 25% target
    max_leverage=3.0,        # High leverage allowed
    min_leverage=0.0,        # Can go to cash
    vol_lookback=30          # Faster reaction (30 days)
)

results = backtester.run(df, strategy)
backtester.print_results(results)

# =============================================================================
# EXAMPLE 5: Multi-Strategy Portfolio WITH Vol Targeting
# =============================================================================
print("="*70)
print("EXAMPLE 5: Multi-Strategy Portfolio - Vol Targeting (15%)")
print("="*70)

# Create multiple strategies
momentum = MomentumStrategy(lookback_period=50, top_n=20)
mean_rev = MeanReversionStrategy(lookback_period=10, top_n=10)

# Combine into portfolio
portfolio = PortfolioConstructor([
    {'strategy': momentum, 'weight': 0.6},
    {'strategy': mean_rev, 'weight': 0.4}
])

# Backtest with portfolio-level vol targeting
backtester = Backtester(
    initial_capital=1000000,
    vol_target=0.15,         # 15% portfolio vol target
    max_leverage=1.5,
    vol_lookback=60
)

results = backtester.run(df, portfolio)
backtester.print_results(results)

print("\n" + "="*70)
print("All examples complete!")
print("="*70)
print("\nKey Takeaways:")
print("  • vol_target=None → No volatility targeting")
print("  • vol_target=0.12 → Conservative (12% vol)")
print("  • vol_target=0.15 → Moderate (15% vol) - RECOMMENDED")
print("  • vol_target=0.25 → Aggressive (25% vol)")
print("\nVol targeting typically:")
print("  ✓ Reduces maximum drawdown")
print("  ✓ Improves Sharpe ratio")
print("  ✓ Creates smoother equity curve")
print("  • May reduce absolute returns in strong trends")
