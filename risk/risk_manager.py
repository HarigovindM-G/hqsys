"""
Risk Management Layer
Enforces position limits, exposure controls, and risk constraints
Has veto power over all trades
"""

import pandas as pd
import numpy as np

class RiskManager:
    def __init__(self, 
                 max_position_size=0.15,      # Max 15% per stock
                 max_total_exposure=0.95,      # Max 95% of capital invested
                 max_positions=10,             # Max 10 stocks
                 max_single_day_loss=0.02,     # Max 2% loss in one day
                 max_drawdown_threshold=0.15): # Stop trading if down 15%
        """
        Initialize risk manager
        
        Args:
            max_position_size: Maximum allocation to single stock (0.15 = 15%)
            max_total_exposure: Maximum total capital to invest (0.95 = 95%, keep 5% cash)
            max_positions: Maximum number of positions
            max_single_day_loss: Max acceptable daily loss (0.02 = 2%)
            max_drawdown_threshold: Stop trading if drawdown exceeds this (0.15 = 15%)
        """
        self.max_position_size = max_position_size
        self.max_total_exposure = max_total_exposure
        self.max_positions = max_positions
        self.max_single_day_loss = max_single_day_loss
        self.max_drawdown_threshold = max_drawdown_threshold
        
        self.name = "RiskManager"
        
        # Track state
        self.current_drawdown = 0.0
        self.trading_halted = False
        
    def check_signals(self, signals, current_portfolio_value, peak_portfolio_value):
        """
        Apply risk checks to proposed signals
        
        Args:
            signals: DataFrame with Symbol and signal (from portfolio constructor)
            current_portfolio_value: Current value of portfolio
            peak_portfolio_value: Peak portfolio value (for drawdown calculation)
            
        Returns:
            Tuple: (approved_signals, risk_report)
        """
        # Calculate current drawdown
        self.current_drawdown = (peak_portfolio_value - current_portfolio_value) / peak_portfolio_value
        
        risk_report = {
            'total_checks': 0,
            'passed': 0,
            'failed': 0,
            'violations': [],
            'warnings': []
        }
        
        # Check 1: Is trading halted due to drawdown?
        if self.current_drawdown > self.max_drawdown_threshold:
            self.trading_halted = True
            risk_report['violations'].append(
                f"TRADING HALTED: Drawdown {self.current_drawdown*100:.2f}% exceeds threshold {self.max_drawdown_threshold*100:.2f}%"
            )
            # Return empty signals
            return pd.DataFrame(columns=signals.columns), risk_report
        
        if len(signals) == 0:
            return signals, risk_report
        
        approved_signals = signals.copy()
        
        # Check 2: Limit number of positions
        risk_report['total_checks'] += 1
        if len(approved_signals) > self.max_positions:
            # Keep only top N by signal strength
            approved_signals = approved_signals.nlargest(self.max_positions, 'signal')
            risk_report['warnings'].append(
                f"Reduced positions from {len(signals)} to {self.max_positions} (max positions limit)"
            )
            risk_report['passed'] += 1
        else:
            risk_report['passed'] += 1
        
        # Check 3: Cap individual position sizes
        risk_report['total_checks'] += 1
        oversized = approved_signals[approved_signals['signal'] > self.max_position_size]
        if len(oversized) > 0:
            approved_signals.loc[approved_signals['signal'] > self.max_position_size, 'signal'] = self.max_position_size
            risk_report['warnings'].append(
                f"Capped {len(oversized)} positions to max size {self.max_position_size*100:.1f}%"
            )
        risk_report['passed'] += 1
        
        # Check 4: Limit total exposure
        risk_report['total_checks'] += 1
        total_exposure = approved_signals['signal'].sum()
        if total_exposure > self.max_total_exposure:
            # Scale down all positions proportionally
            scale_factor = self.max_total_exposure / total_exposure
            approved_signals['signal'] = approved_signals['signal'] * scale_factor
            risk_report['warnings'].append(
                f"Scaled down exposure from {total_exposure*100:.1f}% to {self.max_total_exposure*100:.1f}%"
            )
        risk_report['passed'] += 1
        
        # Add risk scores (for monitoring)
        approved_signals['risk_approved'] = True
        
        return approved_signals, risk_report
    
    def check_daily_loss(self, portfolio_value_yesterday, portfolio_value_today):
        """
        Check if daily loss exceeds threshold
        
        Args:
            portfolio_value_yesterday: Portfolio value at previous close
            portfolio_value_today: Current portfolio value
            
        Returns:
            Tuple: (should_halt_trading, loss_pct)
        """
        if portfolio_value_yesterday == 0:
            return False, 0.0
        
        loss_pct = (portfolio_value_today - portfolio_value_yesterday) / portfolio_value_yesterday
        
        if loss_pct < -self.max_single_day_loss:
            return True, loss_pct
        
        return False, loss_pct
    
    def reset_halt(self):
        """
        Manually reset trading halt (use with caution)
        """
        self.trading_halted = False
        self.current_drawdown = 0.0
    
    def get_status(self):
        """
        Get current risk manager status
        
        Returns:
            Dictionary with risk status
        """
        return {
            'trading_halted': self.trading_halted,
            'current_drawdown': self.current_drawdown,
            'max_drawdown_threshold': self.max_drawdown_threshold,
            'max_position_size': self.max_position_size,
            'max_positions': self.max_positions,
            'max_total_exposure': self.max_total_exposure
        }