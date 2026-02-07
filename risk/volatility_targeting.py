"""
Volatility Targeting Module
Dynamically adjusts position sizes to maintain a target volatility level
Works at both strategy and portfolio levels
"""

import pandas as pd
import numpy as np

class VolatilityTargeter:
    """
    Adjusts position sizes based on realized volatility to maintain target volatility
    """
    
    def __init__(self, 
                 target_vol=0.15,           # 15% annualized target volatility
                 lookback_days=60,          # Days to calculate realized volatility
                 min_leverage=0.0,          # Minimum leverage (0 = can go to cash)
                 max_leverage=2.0,          # Maximum leverage (2 = 200% exposure)
                 vol_floor=0.01,            # Minimum volatility to avoid division by zero
                 enabled=True):             # Turn on/off volatility targeting
        """
        Initialize volatility targeter
        
        Args:
            target_vol: Target annualized volatility (e.g., 0.15 = 15%)
            lookback_days: Days to measure realized volatility
            min_leverage: Minimum portfolio leverage (0 = can reduce to 0% exposure)
            max_leverage: Maximum portfolio leverage (2 = can go up to 200% exposure)
            vol_floor: Minimum volatility value to prevent extreme leverage
            enabled: If False, returns unscaled weights (pass-through mode)
        """
        self.target_vol = target_vol
        self.lookback_days = lookback_days
        self.min_leverage = min_leverage
        self.max_leverage = max_leverage
        self.vol_floor = vol_floor
        self.enabled = enabled
        
    def calculate_realized_volatility(self, returns, lookback=None):
        """
        Calculate realized volatility from returns
        
        Args:
            returns: Series or array of returns
            lookback: Number of days to use (default: self.lookback_days)
            
        Returns:
            Annualized realized volatility
        """
        if lookback is None:
            lookback = self.lookback_days
        
        # Use last N returns
        recent_returns = returns[-lookback:] if len(returns) > lookback else returns
        
        if len(recent_returns) < 2:
            return self.target_vol  # Default to target if not enough data
        
        # Calculate standard deviation and annualize
        daily_vol = recent_returns.std()
        annualized_vol = daily_vol * np.sqrt(252)  # 252 trading days
        
        # Apply floor to prevent extreme leverage
        annualized_vol = max(annualized_vol, self.vol_floor)
        
        return annualized_vol
    
    def calculate_scaling_factor(self, realized_vol):
        """
        Calculate position scaling factor based on realized volatility
        
        scaling_factor = target_vol / realized_vol
        
        If realized vol is high, scale down positions
        If realized vol is low, scale up positions
        
        Args:
            realized_vol: Realized annualized volatility
            
        Returns:
            Scaling factor (constrained by min/max leverage)
        """
        if not self.enabled:
            return 1.0  # No scaling
        
        # Calculate raw scaling factor
        scaling = self.target_vol / realized_vol
        
        # Apply leverage constraints
        scaling = np.clip(scaling, self.min_leverage, self.max_leverage)
        
        return scaling
    
    def scale_positions(self, signals, realized_vol):
        """
        Scale position signals based on realized volatility
        
        Args:
            signals: DataFrame with 'Symbol' and 'signal' columns (signals should sum to ~1.0)
            realized_vol: Current realized volatility
            
        Returns:
            DataFrame with scaled signals
        """
        if not self.enabled:
            return signals  # Pass through
        
        scaled_signals = signals.copy()
        
        # Calculate scaling factor
        scaling = self.calculate_scaling_factor(realized_vol)
        
        # Scale all signals
        scaled_signals['signal'] = scaled_signals['signal'] * scaling
        scaled_signals['vol_scaling'] = scaling
        
        return scaled_signals
    
    def get_stats(self):
        """
        Get current configuration as dictionary
        """
        return {
            'enabled': self.enabled,
            'target_volatility': self.target_vol,
            'target_volatility_pct': self.target_vol * 100,
            'lookback_days': self.lookback_days,
            'min_leverage': self.min_leverage,
            'max_leverage': self.max_leverage,
            'vol_floor': self.vol_floor
        }


class StrategyVolatilityTargeter(VolatilityTargeter):
    """
    Strategy-level volatility targeting
    Adjusts individual strategy allocations based on that strategy's realized volatility
    """
    
    def __init__(self, strategy_name, **kwargs):
        """
        Args:
            strategy_name: Name of the strategy this targets
            **kwargs: Passed to VolatilityTargeter
        """
        super().__init__(**kwargs)
        self.strategy_name = strategy_name
        
    def calculate_strategy_returns(self, portfolio_history, strategy_positions):
        """
        Calculate returns attributed to this strategy
        
        Args:
            portfolio_history: DataFrame with portfolio values over time
            strategy_positions: DataFrame with this strategy's positions over time
            
        Returns:
            Series of strategy returns
        """
        # This is a simplified version - assumes equal contribution from each position
        # In practice, you'd track actual P&L per strategy
        
        if 'daily_return' in portfolio_history.columns:
            return portfolio_history['daily_return'].dropna()
        else:
            return pd.Series([])


class PortfolioVolatilityTargeter(VolatilityTargeter):
    """
    Portfolio-level volatility targeting
    Adjusts total portfolio exposure based on overall portfolio volatility
    """
    
    def __init__(self, **kwargs):
        """
        Args:
            **kwargs: Passed to VolatilityTargeter
        """
        super().__init__(**kwargs)
    
    def calculate_portfolio_returns(self, portfolio_history):
        """
        Calculate portfolio returns
        
        Args:
            portfolio_history: DataFrame with 'total_value' column
            
        Returns:
            Series of daily returns
        """
        if len(portfolio_history) < 2:
            return pd.Series([])
        
        returns = portfolio_history['total_value'].pct_change().dropna()
        return returns
    
    def scale_portfolio(self, signals, portfolio_history):
        """
        Scale entire portfolio based on portfolio-level realized volatility
        
        Args:
            signals: Combined signals from all strategies
            portfolio_history: Recent portfolio performance
            
        Returns:
            Scaled signals and metadata
        """
        if not self.enabled:
            return signals, {}
        
        # Calculate portfolio returns
        returns = self.calculate_portfolio_returns(portfolio_history)
        
        if len(returns) < 2:
            # Not enough history, return unscaled
            return signals, {'realized_vol': None, 'scaling': 1.0}
        
        # Calculate realized volatility
        realized_vol = self.calculate_realized_volatility(returns)
        
        # Scale positions
        scaled_signals = self.scale_positions(signals, realized_vol)
        
        metadata = {
            'realized_vol': realized_vol,
            'realized_vol_pct': realized_vol * 100,
            'target_vol_pct': self.target_vol * 100,
            'scaling': self.calculate_scaling_factor(realized_vol),
            'total_exposure': scaled_signals['signal'].sum()
        }
        
        return scaled_signals, metadata


# Helper functions for easy integration

def create_vol_targeter(target_vol=0.15, enabled=True, **kwargs):
    """
    Factory function to create a volatility targeter with sensible defaults
    
    Args:
        target_vol: Target annualized volatility (0.15 = 15%)
        enabled: Turn volatility targeting on/off
        **kwargs: Additional parameters for VolatilityTargeter
        
    Returns:
        PortfolioVolatilityTargeter instance
    """
    return PortfolioVolatilityTargeter(
        target_vol=target_vol,
        enabled=enabled,
        **kwargs
    )


def calculate_position_sizes_with_vol_targeting(signals, 
                                                 portfolio_value,
                                                 realized_vol,
                                                 target_vol=0.15,
                                                 max_leverage=2.0):
    """
    Calculate actual position sizes with volatility targeting
    
    Args:
        signals: DataFrame with Symbol and signal (weights)
        portfolio_value: Current portfolio value
        realized_vol: Realized annualized volatility
        target_vol: Target annualized volatility
        max_leverage: Maximum leverage allowed
        
    Returns:
        DataFrame with Symbol and position_value
    """
    # Calculate scaling factor
    scaling = np.clip(target_vol / realized_vol, 0.0, max_leverage)
    
    # Calculate position values
    positions = signals.copy()
    positions['position_value'] = positions['signal'] * portfolio_value * scaling
    
    return positions[['Symbol', 'position_value']]
