"""
Full backtest of combined portfolio
"""

import sys
sys.path.append('..')

import pandas as pd
from portfolio_constructor import PortfolioConstructor
from strategies.momentum_strategy import MomentumStrategy
from strategies.mean_reversion_strategy import MeanReversionStrategy
from backtest.backtester import Backtester

if __name__ == "__main__":
    print("="*70)
    print("COMBINED PORTFOLIO BACKTEST (50/50)")
    print("="*70)
    
    # Load data
    print("\nLoading data...")
    data = pd.read_parquet("../data/data/clean/nifty200_clean.parquet")
    print(f"✓ Loaded {len(data)} rows")
    
    # Create strategies
    print("\nInitializing strategies...")
    momentum = MomentumStrategy(lookback_period=20, top_n=10)
    mean_reversion = MeanReversionStrategy(lookback_period=20, top_n=10, z_score_threshold=-1.0)
    print(f"✓ Strategy 1: {momentum.name}")
    print(f"✓ Strategy 2: {mean_reversion.name}")
    
    # Create portfolio
    print("\nCreating portfolio...")
    portfolio = PortfolioConstructor([
        {'strategy': momentum, 'weight': 0.5},
        {'strategy': mean_reversion, 'weight': 0.5}
    ])
    print(f"✓ Portfolio: {portfolio.name}")
    
    # Create backtester
    print("\nInitializing backtester...")
    backtester = Backtester(
        initial_capital=1000000,
        transaction_cost=0.001,
        rebalance_frequency=20
    )
    
    # Run backtest
    results = backtester.run(data, portfolio)
    
    # Print results
    backtester.print_results(results)
    
    print("\n" + "="*70)
    print("COMPARISON WITH INDIVIDUAL STRATEGIES")
    print("="*70)
    print("\nStrategy Performance Summary:")
    print("-"*70)
    print(f"{'Strategy':<30} {'Total Return':<15} {'Ann. Return':<15} {'Sharpe':<10} {'Max DD'}")
    print("-"*70)
    print(f"{'Momentum (alone)':<30} {'46.54%':<15} {'15.41%':<15} {'0.61':<10} {'-13.78%'}")
    print(f"{'Mean Reversion (alone)':<30} {'18.90%':<15} {'6.71%':<15} {'0.07':<10} {'-10.57%'}")
    print(
        f"{'Combined Portfolio':<30}"
        f"{results['total_return_pct']:>14.2f}%"
        f"{results['annualized_return_pct']:>14.2f}%"
        f"{results['sharpe_ratio']:>10.2f}"
        f"{results['max_drawdown_pct']:>14.2f}%"
    )
    print("-"*70)
    print("\n" + "="*70)
    print("✅ COMBINED PORTFOLIO BACKTEST COMPLETE!")
    print("="*70)