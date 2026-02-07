"""
Quick Quality-Filtered Momentum Optimizer (Using Latest Metrics)

Since we don't have full quarterly history yet, this uses the latest fundamental metrics
to calculate quality scores and optimize the strategy.

Quality Score = 0.30×ROE + 0.25×(1-Debt indicator) + 0.25×ROCE + 0.20×(Profit Margins)
"""

import pandas as pd
import numpy as np
import sys
import os
import warnings
from datetime import datetime
from itertools import product
warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

print("\n" + "="*80)
print("QUALITY-FILTERED MOMENTUM STRATEGY OPTIMIZATION (SIMPLIFIED)")
print("="*80)
print("\nUsing latest fundamental metrics for quality scoring")
print("="*80 + "\n")

# ============================================================================
# CONFIGURATION
# ============================================================================

UNIVERSE = 'nifty150midcap'
PRICE_DATA_FILE = f'data/data/clean/{UNIVERSE}_clean.parquet'
LATEST_METRICS_FILE = f'data/financials/raw/{UNIVERSE}_latest_*.csv'

# Reduced parameter grid for faster optimization
QUALITY_THRESHOLDS = [40, 50, 60, 70]        # Quality filter percentiles
MOMENTUM_LOOKBACKS = [15, 20, 30, 60]         # Days for momentum  
REBALANCE_PERIODS = [15, 20, 30]              # Days between rebalances
TOP_N_VALUES = [5, 7, 10]                     # Portfolio sizes

OUTPUT_DIR = 'research'
RESULTS_FILE = f'{OUTPUT_DIR}/quality_momentum_optimization_results.csv'

# ============================================================================
# LOAD DATA
# ============================================================================

print(f"Loading price data from {PRICE_DATA_FILE}...")
df_prices = pd.read_parquet(PRICE_DATA_FILE)
df_prices['date'] = pd.to_datetime(df_prices['date'])
print(f"✓ Loaded {len(df_prices)} rows, {df_prices['Symbol'].nunique()} stocks")

# Find the latest metrics file
import glob
latest_files = glob.glob(LATEST_METRICS_FILE)
if not latest_files:
    print(f"✗ No latest metrics file found matching {LATEST_METRICS_FILE}")
    sys.exit(1)

latest_file = sorted(latest_files)[-1]
print(f"\nLoading fundamental metrics from {latest_file}...")
df_latest = pd.read_csv(latest_file)
print(f"✓ Loaded metrics for {len(df_latest)} stocks")

# ============================================================================
# CREATE QUALITY SCORES FROM LATEST METRICS
# ============================================================================

print("\nCalculating quality scores from latest metrics...")

# Clean and prepare data
df_quality = df_latest[['symbol', 'roe', 'roce', 'market_cap']].copy()
df_quality = df_quality.dropna(subset=['roe', 'roce'])

# Calculate percentile ranks
df_quality['roe_pct'] = df_quality['roe'].rank(pct=True) * 100
df_quality['roce_pct'] = df_quality['roce'].rank(pct=True) * 100  
df_quality['mcap_pct'] = df_quality['market_cap'].rank(pct=True) * 100

# Quality score (simplified - using available metrics)
# 30% ROE + 30% ROCE + 20% Market Cap (liquidity proxy) + 20% combined
df_quality['quality_score'] = (
    0.35 * df_quality['roe_pct'] +
    0.35 * df_quality['roce_pct'] +
    0.30 * df_quality['mcap_pct']
)

print(f"✓ Quality scores calculated for {len(df_quality)} stocks")
print(f"  Score range: {df_quality['quality_score'].min():.1f} - {df_quality['quality_score'].max():.1f}")

# ============================================================================
# OPTIMIZATION FUNCTIONS  
# ============================================================================

def calculate_momentum(df_prices, lookback):
    """Calculate momentum for each stock"""
    df = df_prices.copy()
    df = df.sort_values(['Symbol', 'date'])
    df['momentum'] = df.groupby('Symbol')['close'].pct_change(periods=lookback)
    return df

def simple_backtest(df_prices, df_quality, quality_threshold, momentum_lookback, rebalance_period, top_n):
    """Run backtest for given parameters"""
    
    # Filter by quality
    quality_stocks = set(df_quality[df_quality['quality_score'] >= quality_threshold]['symbol'].str.upper())
    
    if len(quality_stocks) < top_n:
        return None  # Not enough quality stocks
    
    # Calculate momentum
    df_mom = calculate_momentum(df_prices, momentum_lookback)
    
    # Get rebalance dates
    dates = sorted(df_prices['date'].unique())
    rebalance_dates = dates[momentum_lookback::rebalance_period]
    
    if len(rebalance_dates) < 5:
        return None  # Not enough rebalances
    
    # Track portfolio
    portfolio_values = []
    cash = 1000000
    positions = {}
    
    for rebal_date in rebalance_dates:
        # Get current data
        df_current = df_mom[df_mom['date'] == rebal_date].copy()
        df_current = df_current[df_current['Symbol'].isin(quality_stocks)]
        df_current = df_current.dropna(subset=['momentum'])
        
        if len(df_current) < top_n:
            continue
        
        # Select top N by momentum
        df_top = df_current.nlargest(top_n, 'momentum')
        
        # Get current prices
        current_prices = df_current.set_index('Symbol')['close'].to_dict()
        
        # Calculate portfolio value
        portfolio_value = cash
        for symbol, shares in positions.items():
            if symbol in current_prices:
                portfolio_value += shares * current_prices[symbol]
        
        # Sell all
        for symbol, shares in positions.items():
            if symbol in current_prices:
                cash += shares * current_prices[symbol] * 0.999  # 0.1% cost
        positions = {}
        
        # Buy new
        allocation = portfolio_value / len(df_top)
        for _, row in df_top.iterrows():
            symbol = row['Symbol']
            if symbol in current_prices:
                shares = int((allocation * 0.999) / current_prices[symbol])
                if shares > 0:
                    cost = shares * current_prices[symbol] * 1.001
                    positions[symbol] = shares
                    cash -= cost
        
        portfolio_values.append(portfolio_value)
    
    if len(portfolio_values) < 5:
        return None
    
    # Calculate metrics
    returns = pd.Series(portfolio_values).pct_change().dropna()
    total_return = (portfolio_values[-1] - 1000000) / 1000000
    ann_return = returns.mean() * 252
    ann_vol = returns.std() * np.sqrt(252)
    sharpe = ann_return / ann_vol if ann_vol > 0 else 0
    max_dd = (pd.Series(portfolio_values).cummax() - pd.Series(portfolio_values)).max() / pd.Series(portfolio_values).cummax().max()
    
    return {
        'total_return': total_return,
        'annual_return': ann_return,
        'annual_volatility': ann_vol,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_dd,
        'n_rebalances': len(portfolio_values)
    }

# ============================================================================
# RUN OPTIMIZATION
# ============================================================================

combinations = list(product(QUALITY_THRESHOLDS, MOMENTUM_LOOKBACKS, REBALANCE_PERIODS, TOP_N_VALUES))
total = len(combinations)

print(f"\nTesting {total} parameter combinations...")
print("="*80 + "\n")

results = []

for idx, (q_thresh, mom_lb, rebal, n) in enumerate(combinations, 1):
    print(f"[{idx}/{total}] quality={q_thresh}, momentum={mom_lb}, rebal={rebal}, n={n}", end="")
    
    try:
        metrics = simple_backtest(df_prices, df_quality, q_thresh, mom_lb, rebal, n)
        
        if metrics:
            result = {
                'quality_threshold': q_thresh,
                'momentum_lookback': mom_lb,
                'rebalance_period': rebal,
                'top_n': n,
                **metrics
            }
            results.append(result)
            print(f" → Return: {metrics['total_return']:.2%}, Sharpe: {metrics['sharpe_ratio']:.2f}")
        else:
            print(" → Skipped (insufficient data)")
    except Exception as e:
        print(f" → Error: {str(e)[:50]}")

# ============================================================================
# SAVE AND DISPLAY RESULTS
# ============================================================================

if results:
    df_results = pd.DataFrame(results)
    df_results = df_results.sort_values('sharpe_ratio', ascending=False)
    df_results.to_csv(RESULTS_FILE, index=False)
    
    print("\n" + "="*80)
    print("TOP 10 RESULTS (by Sharpe Ratio)")
    print("="*80)
    print(df_results.head(10)[['quality_threshold', 'momentum_lookback', 'rebalance_period',
                                 'top_n', 'total_return', 'sharpe_ratio', 'max_drawdown']].to_string(index=False))
    
    print("\n" + "="*80)
    print("BEST PARAMETERS")
    print("="*80)
    
    best = df_results.iloc[0]
    print(f"\nBest Sharpe: {best['sharpe_ratio']:.2f}")
    print(f"  Quality Threshold: {best['quality_threshold']}")
    print(f"  Momentum Lookback: {best['momentum_lookback']} days")
    print(f"  Rebalance Period: {best['rebalance_period']} days")
    print(f"  Portfolio Size: {int(best['top_n'])} stocks")
    print(f"  Total Return: {best['total_return']:.2%}")
    print(f"  Annual Return: {best['annual_return']:.2%}")
    print(f"  Annual Volatility: {best['annual_volatility']:.2%}")
    print(f"  Max Drawdown: {best['max_drawdown']:.2%}")
    
    print(f"\n✓ Results saved to {RESULTS_FILE}")
    print("="*80)
else:
    print("\n✗ No successful backtests")
