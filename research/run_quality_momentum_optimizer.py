"""
Run Quality-Filtered Momentum Strategy Optimization
Tests multiple parameter combinations to find optimal settings

Parameters to optimize:
- quality_threshold: Minimum quality score (30, 40, 50, 60, 70, 80)
- momentum_lookback: Days for momentum calculation (10, 15, 20, 30, 60)
- rebalance_period: Days between rebalances (10, 15, 20, 30)
- top_n: Number of stocks to hold (3, 5, 7, 10)
"""

import pandas as pd
import numpy as np
import sys
import os
import warnings
from datetime import datetime
warnings.filterwarnings('ignore')

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from strategies.quality_momentum_strategy import QualityMomentumStrategy
from itertools import product

print("\n" + "="*80)
print("QUALITY-FILTERED MOMENTUM STRATEGY OPTIMIZATION")
print("="*80)
print("\nThis will test multiple parameter combinations to find optimal settings.")
print("="*80 + "\n")

# ============================================================================
# CONFIGURATION
# ============================================================================

UNIVERSE = 'nifty150midcap'

# Data file paths
PRICE_DATA_FILE = f'data/data/clean/{UNIVERSE}_clean.parquet'
FINANCIAL_DATA_FILE = f'data/financials/clean/{UNIVERSE}_quality_metrics_current.csv'

# Optimization parameters
QUALITY_THRESHOLDS = [30, 40, 50, 60, 70, 80]           # Quality filter percentiles
MOMENTUM_LOOKBACKS = [10, 15, 20, 30, 60]                # Days for momentum
REBALANCE_PERIODS = [10, 15, 20, 30]                     # Days between rebalances
TOP_N_VALUES = [3, 5, 7, 10]                             # Portfolio sizes

# Backtest settings
INITIAL_CAPITAL = 1000000      # ₹10 lakhs
TRANSACTION_COST = 0.001       # 0.1%

# Output files
OUTPUT_DIR = 'research'
RESULTS_FILE = f'{OUTPUT_DIR}/quality_momentum_optimization_results.csv'
SUMMARY_FILE = f'{OUTPUT_DIR}/quality_momentum_optimization_summary.txt'

# ============================================================================
# LOAD DATA
# ============================================================================

print(f"Loading price data from {PRICE_DATA_FILE}...")
try:
    df_prices = pd.read_parquet(PRICE_DATA_FILE)
    df_prices['date'] = pd.to_datetime(df_prices['date'])
    
    print(f"✓ Loaded {len(df_prices)} rows")
    print(f"  Date range: {df_prices['date'].min()} to {df_prices['date'].max()}")
    print(f"  Stocks: {df_prices['Symbol'].nunique()}")
    
except FileNotFoundError:
    print(f"\n✗ Error: Could not find {PRICE_DATA_FILE}")
    print("Please run: python data/universal_pipeline.py --universe nifty150midcap")
    sys.exit(1)
except Exception as e:
    print(f"\n✗ Error loading price data: {str(e)}")
    sys.exit(1)

print(f"\nLoading financial data from {FINANCIAL_DATA_FILE}...")
try:
    df_financials = pd.read_csv(FINANCIAL_DATA_FILE)
    
    print(f"✓ Loaded {len(df_financials)} stocks")
    print(f"  Columns: {list(df_financials.columns[:5])}...")
    
except FileNotFoundError:
    print(f"\n✗ Error: Could not find {FINANCIAL_DATA_FILE}")
    print("Please run: python data/financial_incremental_updater.py --universe nifty150midcap --force")
    sys.exit(1)
except Exception as e:
    print(f"\n✗ Error loading financial data: {str(e)}")
    sys.exit(1)

# ============================================================================
# GENERATE PARAMETER COMBINATIONS
# ============================================================================

param_grid = {
    'quality_threshold': QUALITY_THRESHOLDS,
    'momentum_lookback': MOMENTUM_LOOKBACKS,
    'rebalance_period': REBALANCE_PERIODS,
    'top_n': TOP_N_VALUES
}

combinations = list(product(
    QUALITY_THRESHOLDS,
    MOMENTUM_LOOKBACKS,
    REBALANCE_PERIODS,
    TOP_N_VALUES
))

total_combos = len(combinations)

print("\n" + "="*80)
print("OPTIMIZATION PARAMETERS")
print("="*80)
print(f"\nParameter Grid:")
for param, values in param_grid.items():
    print(f"  {param}: {values}")
print(f"\nTotal combinations to test: {total_combos}")
print("="*80 + "\n")

# ============================================================================
# SIMPLE BACKTESTING FUNCTION
# ============================================================================

def simple_backtest(df_prices, df_financials, strategy, initial_capital=1000000, transaction_cost=0.001):
    """
    Simple backtest for quality-filtered momentum strategy
    
    Returns:
        Dictionary with performance metrics
    """
    # Get rebalance dates
    dates = sorted(df_prices['date'].unique())
    rebalance_dates = dates[::strategy.rebalance_period]
    
    # Track portfolio
    portfolio_value = initial_capital
    cash = initial_capital
    positions = {}  # {symbol: shares}
    portfolio_values = [initial_capital]
    portfolio_dates = [dates[0]]
    
    for rebal_date in rebalance_dates:
        # Get prices up to this date
        df_prices_sub = df_prices[df_prices['date'] <= rebal_date].copy()
        
        # Skip if not enough data
        if len(df_prices_sub['date'].unique()) < strategy.momentum_lookback + 10:
            continue
        
        # Generate signals
        try:
            signals = strategy.generate_signals(df_prices_sub, df_financials, current_date=rebal_date)
        except Exception as e:
            continue
        
        # Get current prices
        current_prices = df_prices[df_prices['date'] == rebal_date].set_index('Symbol')['close'].to_dict()
        
        # Calculate current portfolio value
        portfolio_value = cash
        for symbol, shares in positions.items():
            if symbol in current_prices:
                portfolio_value += shares * current_prices[symbol]
        
        # Sell all current positions
        for symbol, shares in positions.items():
            if symbol in current_prices:
                cash += shares * current_prices[symbol] * (1 - transaction_cost)
        
        positions = {}
        
        # Buy new positions
        if len(signals) > 0:
            allocation_per_stock = portfolio_value / len(signals)
            
            for _, row in signals.iterrows():
                symbol = row['Symbol']
                if symbol in current_prices:
                    shares = int((allocation_per_stock * (1 - transaction_cost)) / current_prices[symbol])
                    if shares > 0:
                        cost = shares * current_prices[symbol] * (1 + transaction_cost)
                        positions[symbol] = shares
                        cash -= cost
        
        # Record portfolio value
        portfolio_values.append(portfolio_value)
        portfolio_dates.append(rebal_date)
    
    # Calculate final value
    final_date = dates[-1]
    final_prices = df_prices[df_prices['date'] == final_date].set_index('Symbol')['close'].to_dict()
    
    final_value = cash
    for symbol, shares in positions.items():
        if symbol in final_prices:
            final_value += shares * final_prices[symbol]
    
    portfolio_values.append(final_value)
    portfolio_dates.append(final_date)
    
    # Calculate returns
    returns = pd.Series(portfolio_values).pct_change().dropna()
    
    # Calculate metrics
    total_return = (final_value - initial_capital) / initial_capital
    
    if len(returns) > 0:
        ann_return = returns.mean() * 252
        ann_vol = returns.std() * np.sqrt(252)
        sharpe = ann_return / ann_vol if ann_vol > 0 else 0
        max_dd = (pd.Series(portfolio_values).cummax() - pd.Series(portfolio_values)).max() / pd.Series(portfolio_values).cummax().max()
    else:
        ann_return = 0
        ann_vol = 0
        sharpe = 0
        max_dd = 0
    
    return {
        'total_return': total_return,
        'annual_return': ann_return,
        'annual_volatility': ann_vol,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_dd,
        'final_value': final_value,
        'n_rebalances': len(portfolio_dates) - 1
    }

# ============================================================================
# RUN OPTIMIZATION
# ============================================================================

print("Starting optimization...\n")
print("This may take several minutes depending on combinations...\n")

results = []

for idx, (quality_thresh, momentum_lb, rebal_period, top_n) in enumerate(combinations, 1):
    params = {
        'quality_threshold': quality_thresh,
        'momentum_lookback': momentum_lb,
        'rebalance_period': rebal_period,
        'top_n': top_n
    }
    
    print(f"[{idx}/{total_combos}] Testing: quality={quality_thresh}, momentum={momentum_lb}, rebal={rebal_period}, n={top_n}")
    
    try:
        # Create strategy
        strategy = QualityMomentumStrategy(
            quality_threshold=quality_thresh,
            momentum_lookback=momentum_lb,
            rebalance_period=rebal_period,
            top_n=top_n,
            universe=UNIVERSE
        )
        
        # Run backtest
        metrics = simple_backtest(df_prices, df_financials, strategy, INITIAL_CAPITAL, TRANSACTION_COST)
        
        # Store results
        result = {**params, **metrics}
        results.append(result)
        
        print(f"  → Return: {metrics['total_return']:.2%}, Sharpe: {metrics['sharpe_ratio']:.2f}, MaxDD: {metrics['max_drawdown']:.2%}")
        
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        continue

# ============================================================================
# SAVE RESULTS
# ============================================================================

if len(results) > 0:
    df_results = pd.DataFrame(results)
    
    # Sort by Sharpe ratio
    df_results = df_results.sort_values('sharpe_ratio', ascending=False)
    
    # Save to CSV
    df_results.to_csv(RESULTS_FILE, index=False)
    print(f"\n✓ Results saved to {RESULTS_FILE}")
    
    # Create summary
    with open(SUMMARY_FILE, 'w') as f:
        f.write("="*80 + "\n")
        f.write("QUALITY-FILTERED MOMENTUM OPTIMIZATION SUMMARY\n")
        f.write("="*80 + "\n\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Universe: {UNIVERSE}\n")
        f.write(f"Combinations tested: {len(results)}\n\n")
        
        f.write("Top 10 Parameter Combinations (by Sharpe Ratio):\n")
        f.write("-"*80 + "\n\n")
        
        for idx, row in df_results.head(10).iterrows():
            f.write(f"Rank {idx+1}:\n")
            f.write(f"  Quality Threshold: {row['quality_threshold']}\n")
            f.write(f"  Momentum Lookback: {row['momentum_lookback']} days\n")
            f.write(f"  Rebalance Period: {row['rebalance_period']} days\n")
            f.write(f"  Top N: {row['top_n']} stocks\n")
            f.write(f"  Total Return: {row['total_return']:.2%}\n")
            f.write(f"  Annual Return: {row['annual_return']:.2%}\n")
            f.write(f"  Annual Volatility: {row['annual_volatility']:.2%}\n")
            f.write(f"  Sharpe Ratio: {row['sharpe_ratio']:.2f}\n")
            f.write(f"  Max Drawdown: {row['max_drawdown']:.2%}\n")
            f.write(f"  Rebalances: {int(row['n_rebalances'])}\n")
            f.write("\n")
    
    print(f"✓ Summary saved to {SUMMARY_FILE}")
    
    # Print top results
    print("\n" + "="*80)
    print("TOP 10 RESULTS (by Sharpe Ratio)")
    print("="*80)
    print(df_results.head(10)[['quality_threshold', 'momentum_lookback', 'rebalance_period', 
                                 'top_n', 'total_return', 'sharpe_ratio', 'max_drawdown']].to_string(index=False))
    
    # Best by different metrics
    print("\n" + "="*80)
    print("BEST PARAMETERS BY METRIC")
    print("="*80)
    
    best_sharpe = df_results.iloc[0]
    print(f"\nBest Sharpe Ratio: {best_sharpe['sharpe_ratio']:.2f}")
    print(f"  Params: quality={best_sharpe['quality_threshold']}, momentum={best_sharpe['momentum_lookback']}, "
          f"rebal={best_sharpe['rebalance_period']}, n={best_sharpe['top_n']}")
    
    best_return = df_results.loc[df_results['total_return'].idxmax()]
    print(f"\nBest Total Return: {best_return['total_return']:.2%}")
    print(f"  Params: quality={best_return['quality_threshold']}, momentum={best_return['momentum_lookback']}, "
          f"rebal={best_return['rebalance_period']}, n={best_return['top_n']}")
    
    best_dd = df_results.loc[df_results['max_drawdown'].idxmin()]
    print(f"\nBest Max Drawdown: {best_dd['max_drawdown']:.2%}")
    print(f"  Params: quality={best_dd['quality_threshold']}, momentum={best_dd['momentum_lookback']}, "
          f"rebal={best_dd['rebalance_period']}, n={best_dd['top_n']}")
    
    print("\n" + "="*80)
    print("OPTIMIZATION COMPLETE!")
    print("="*80)

else:
    print("\n✗ No successful backtests completed")
