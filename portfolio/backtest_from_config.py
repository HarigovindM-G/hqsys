"""
Backtest portfolio from config file
Makes it easy to test different strategy combinations
"""

import sys
sys.path.append('..')

import yaml
import pandas as pd
from backtester import Backtester
from portfolio_constructor import PortfolioConstructor
from strategies.momentum_strategy import MomentumStrategy
from strategies.mean_reversion_strategy import MeanReversionStrategy

def create_strategy_from_config(strat_config):
    """
    Create strategy instance from config
    
    Args:
        strat_config: Dictionary with strategy configuration
        
    Returns:
        Strategy instance
    """
    strategy_type = strat_config['type']
    params = strat_config['params']
    
    if strategy_type == 'momentum':
        return MomentumStrategy(**params)
    elif strategy_type == 'mean_reversion':
        return MeanReversionStrategy(**params)
    # Add new strategy types here as you create them:
    # elif strategy_type == 'my_new_strategy':
    #     from strategies.my_new_strategy import MyNewStrategy
    #     return MyNewStrategy(**params)
    else:
        raise ValueError(f"Unknown strategy type: {strategy_type}")

def backtest_portfolio_from_config(config_file='portfolio_config.yaml'):
    """
    Backtest portfolio defined in config file
    
    Args:
        config_file: Path to YAML config file
        
    Returns:
        Backtest results dictionary
    """
    
    # Load config
    print(f"\n📋 Loading configuration from: {config_file}")
    with open(config_file, 'r') as f:
        config = yaml.safe_load(f)
    
    portfolio_name = config['portfolio']['name']
    
    print("="*70)
    print(f"BACKTESTING PORTFOLIO: {portfolio_name}")
    print("="*70)
    
    # Parse strategies
    strategies_config = []
    total_weight = 0
    
    print("\n📊 Strategies in portfolio:")
    print("-"*70)
    
    for strat_config in config['strategies']:
        enabled = strat_config.get('enabled', True)
        name = strat_config['name']
        weight = strat_config['weight']
        
        if not enabled:
            print(f"  ⏭️  {name} (DISABLED, weight: {weight*100:.0f}%)")
            continue
        
        # Create strategy instance
        try:
            strategy = create_strategy_from_config(strat_config)
        except Exception as e:
            print(f"  ❌ Failed to create {name}: {str(e)}")
            continue
        
        strategies_config.append({
            'strategy': strategy,
            'weight': weight
        })
        
        total_weight += weight
        print(f"  ✓ {name} (weight: {weight*100:.0f}%)")
    
    print("-"*70)
    print(f"Total weight: {total_weight*100:.0f}%")
    
    # Validate
    if len(strategies_config) == 0:
        print("\n❌ No enabled strategies! Enable at least one strategy in config.")
        return None
    
    if abs(total_weight - 1.0) > 0.01:
        print(f"\n⚠️  Warning: Total weight is {total_weight*100:.0f}%, should be 100%")
    
    # Create portfolio or single strategy
    if len(strategies_config) == 1:
        print("\n💡 Using single strategy (no portfolio construction needed)")
        strategy_to_test = strategies_config[0]['strategy']
    else:
        print(f"\n💡 Combining {len(strategies_config)} strategies using PortfolioConstructor")
        strategy_to_test = PortfolioConstructor(strategies_config)
    
    # Load data
    print("\n📈 Loading data...")
    data = pd.read_parquet("../data/clean/nifty200_clean.parquet")
    print(f"  ✓ Loaded {len(data)} rows, {data['Symbol'].nunique()} stocks")
    print(f"  Date range: {data['date'].min()} to {data['date'].max()}")
    
    # Backtest
    print("\n🔄 Running backtest...")
    backtester = Backtester(
        initial_capital=1000000,
        transaction_cost=0.001,
        rebalance_frequency=20
    )
    
    results = backtester.run(data, strategy_to_test)
    backtester.print_results(results)
    
    return results

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Backtest portfolio from config file')
    parser.add_argument('--config', type=str, default='portfolio_config.yaml',
                       help='Path to portfolio config file (default: portfolio_config.yaml)')
    
    args = parser.parse_args()
    
    results = backtest_portfolio_from_config(args.config)