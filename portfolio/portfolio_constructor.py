"""
Portfolio Construction Layer
Combines signals from multiple strategies into a single portfolio
"""

import pandas as pd
import numpy as np
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../risk'))
from volatility_targeting import PortfolioVolatilityTargeter

class PortfolioConstructor:
    
    def __init__(self, 
                 strategies_config,
                 vol_target=None,       # Portfolio-level vol target (None = disabled)
                 vol_lookback=60,       # Days for vol calculation
                 max_leverage=2.0,      # Maximum leverage
                 min_leverage=0.0):     # Minimum leverage
        """
        Initialize portfolio constructor
        
        Args:
            strategies_config: List of dicts with strategy and weight
                Example: [
                    {'strategy': momentum_strategy, 'weight': 0.5},
                    {'strategy': mean_reversion_strategy, 'weight': 0.5}
                ]
            vol_target: Target annualized volatility (None = disabled)
            vol_lookback: Days to calculate realized volatility
            max_leverage: Maximum portfolio leverage
            min_leverage: Minimum portfolio leverage
        """
        self.strategies_config = strategies_config
        self.validate_weights()
        
        # Get the maximum lookback period from all strategies
        self.lookback_period = max(s['strategy'].lookback_period for s in strategies_config)
        
        # Create a name for this portfolio
        strategy_names = [s['strategy'].name for s in strategies_config]
        weights = [s['weight'] for s in strategies_config]
        self.name = f"Portfolio_{'_'.join([f'{n}({w})' for n, w in zip(strategy_names, weights)])}"
        
        # Portfolio-level volatility targeting
        self.vol_targeter = PortfolioVolatilityTargeter(
            target_vol=vol_target if vol_target else 0.15,
            lookback_days=vol_lookback,
            max_leverage=max_leverage,
            min_leverage=min_leverage,
            enabled=(vol_target is not None)
        )
        
        if vol_target:
            self.name += f"_VolTarget{int(vol_target*100)}pct"
        
    def validate_weights(self):
        """
        Ensure weights sum to 1.0
        """
        total_weight = sum(s['weight'] for s in self.strategies_config)
        if not np.isclose(total_weight, 1.0):
            raise ValueError(f"Strategy weights must sum to 1.0, got {total_weight}")
    
    def generate_signals(self, data, date):
        """
        Generate combined portfolio signals for a specific date
        
        Args:
            data: DataFrame with cleaned stock data
            date: Date to generate signals for
            
        Returns:
            DataFrame with Symbol and combined signal
        """
        all_signals = []
        
        # Get signals from each strategy
        for config in self.strategies_config:
            strategy = config['strategy']
            weight = config['weight']
            
            # Generate signals from this strategy
            strategy_signals = strategy.generate_signals(data, date)
            
            if len(strategy_signals) > 0:
                # Apply strategy weight to signals
                strategy_signals['weighted_signal'] = strategy_signals['signal'] * weight
                strategy_signals['strategy_name'] = strategy.name
                all_signals.append(strategy_signals[['Symbol', 'weighted_signal', 'strategy_name']])
        
        if len(all_signals) == 0:
            return pd.DataFrame(columns=['Symbol', 'signal'])
        
        # Combine all signals
        combined = pd.concat(all_signals, ignore_index=True)
        
        # Sum signals by symbol (this is where strategies combine)
        portfolio_signals = combined.groupby('Symbol')['weighted_signal'].sum().reset_index()
        portfolio_signals = portfolio_signals.rename(columns={'weighted_signal': 'signal'})
        
        # Normalize if total signal > 1.0 (optional safety check)
        total_signal = portfolio_signals['signal'].sum()
        if total_signal > 1.0:
            portfolio_signals['signal'] = portfolio_signals['signal'] / total_signal
        
        return portfolio_signals
    
    def backtest(self, data, start_date=None, end_date=None):
        """
        This is just for signal generation compatibility
        Not used directly - we use the backtester instead
        """
        # Get all trading dates
        all_dates = sorted(data['date'].unique())
        
        # Filter dates
        if start_date:
            all_dates = [d for d in all_dates if d >= pd.to_datetime(start_date)]
        if end_date:
            all_dates = [d for d in all_dates if d <= pd.to_datetime(end_date)]
        
        # Skip initial dates
        max_lookback = max(s['strategy'].lookback_period for s in self.strategies_config)
        all_dates = all_dates[max_lookback + 50:]
        
        print(f"\n{'='*60}")
        print(f"Generating signals for {self.name}")
        print(f"Date range: {all_dates[0]} to {all_dates[-1]}")
        print(f"{'='*60}\n")
        
        all_signals = []
        for i, date in enumerate(all_dates):
            if i % 50 == 0:
                print(f"Processing {i}/{len(all_dates)} days...")
            
            signals = self.generate_signals(data, date)
            signals['date'] = date
            all_signals.append(signals)
        
        result = pd.concat(all_signals, ignore_index=True)
        return result
    
    def get_strategy_contributions(self, data, date):
        """
        Show how each strategy contributes to the final portfolio
        Useful for debugging and analysis
        
        Args:
            data: DataFrame with cleaned stock data
            date: Date to analyze
            
        Returns:
            DataFrame showing each strategy's signals and final combined signal
        """
        contributions = []
        
        # Get signals from each strategy
        for config in self.strategies_config:
            strategy = config['strategy']
            weight = config['weight']
            
            strategy_signals = strategy.generate_signals(data, date)
            
            if len(strategy_signals) > 0:
                for _, row in strategy_signals.iterrows():
                    contributions.append({
                        'Symbol': row['Symbol'],
                        'strategy': strategy.name,
                        'weight': weight,
                        'raw_signal': row['signal'],
                        'weighted_signal': row['signal'] * weight
                    })
        
        if len(contributions) == 0:
            return pd.DataFrame()
        
        contrib_df = pd.DataFrame(contributions)
        
        # Add combined signal
        combined = contrib_df.groupby('Symbol')['weighted_signal'].sum().reset_index()
        combined = combined.rename(columns={'weighted_signal': 'combined_signal'})
        
        # Merge back
        result = contrib_df.merge(combined, on='Symbol', how='left')
        
        return result