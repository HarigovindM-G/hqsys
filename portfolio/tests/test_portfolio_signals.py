"""
Test portfolio construction - see how strategies combine
"""

import sys
sys.path.append('..')

import pandas as pd
from portfolio_constructor import PortfolioConstructor
from strategies.momentum_strategy import MomentumStrategy
from strategies.mean_reversion_strategy import MeanReversionStrategy

if __name__ == "__main__":
    print("="*70)
    print("PORTFOLIO CONSTRUCTION TEST")
    print("="*70)
    
    # Load data
    print("\nLoading data...")
    data = pd.read_parquet("../data/data/clean/nifty200_clean.parquet")
    print(f"✓ Loaded {len(data)} rows\n")
    
    # Create strategies
    momentum = MomentumStrategy(lookback_period=20, top_n=10)
    mean_reversion = MeanReversionStrategy(lookback_period=20, top_n=10, z_score_threshold=-1.0)
    
    # Create portfolio with 50/50 weighting
    portfolio = PortfolioConstructor([
        {'strategy': momentum, 'weight': 0.5},
        {'strategy': mean_reversion, 'weight': 0.5}
    ])
    
    print(f"Portfolio: {portfolio.name}\n")
    
    # Test on a recent date
    test_date = pd.to_datetime('2026-01-23')
    
    print("="*70)
    print(f"ANALYZING SIGNALS FOR {test_date}")
    print("="*70)
    
    # Show individual strategy signals
    print("\n1️⃣ MOMENTUM STRATEGY:")
    print("-"*70)
    momentum_signals = momentum.generate_signals(data, test_date)
    momentum_picks = momentum_signals[momentum_signals['signal'] > 0].sort_values('rank')
    print(momentum_picks[['Symbol', 'signal', 'momentum', 'rank']])
    
    print("\n2️⃣ MEAN REVERSION STRATEGY:")
    print("-"*70)
    mr_signals = mean_reversion.generate_signals(data, test_date)
    mr_picks = mr_signals[mr_signals['signal'] > 0].sort_values('rank')
    if len(mr_picks) > 0:
        print(mr_picks[['Symbol', 'signal', 'z_score', 'rank']])
    else:
        print("No oversold stocks found")
    
    print("\n3️⃣ COMBINED PORTFOLIO:")
    print("-"*70)
    combined_signals = portfolio.generate_signals(data, test_date)
    combined_picks = combined_signals[combined_signals['signal'] > 0].sort_values('signal', ascending=False)
    print(combined_picks)
    
    print("\n4️⃣ DETAILED BREAKDOWN:")
    print("-"*70)
    contributions = portfolio.get_strategy_contributions(data, test_date)
    if len(contributions) > 0:
        # Show stocks that appear in both strategies
        both = contributions.groupby('Symbol').filter(lambda x: len(x) > 1)
        if len(both) > 0:
            print("\nStocks picked by BOTH strategies:")
            for symbol in both['Symbol'].unique():
                print(f"\n{symbol}:")
                print(both[both['Symbol'] == symbol][['strategy', 'weight', 'raw_signal', 'weighted_signal', 'combined_signal']])
        
        # Show stocks only in one strategy
        only_one = contributions.groupby('Symbol').filter(lambda x: len(x) == 1)
        if len(only_one) > 0:
            print("\n\nStocks picked by only ONE strategy:")
            print(only_one[['Symbol', 'strategy', 'weighted_signal', 'combined_signal']])
    
    print("\n" + "="*70)
    print(" PORTFOLIO SIGNAL TEST COMPLETE")
    print("="*70)