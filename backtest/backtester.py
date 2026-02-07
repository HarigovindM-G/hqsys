"""
Backtesting engine for strategy evaluation
Simulates trading with realistic costs and constraints
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../risk'))
from volatility_targeting import PortfolioVolatilityTargeter

class Backtester:
    def __init__(self, 
                 initial_capital=1000000,  # ₹10 lakh
                 transaction_cost=0.001,    # 0.1% per trade
                 rebalance_frequency=20,    # Days between rebalances
                 vol_target=None,           # Target volatility (None = disabled, 0.15 = 15%)
                 vol_lookback=60,           # Days for volatility calculation
                 max_leverage=1.0,          # Maximum leverage for vol targeting
                 min_leverage=0.0,          # Minimum leverage for vol targeting
                 verbose=True):             # Print progress during backtest
        """
        Initialize backtester
        
        Args:
            initial_capital: Starting capital in rupees
            transaction_cost: Cost per trade as fraction (0.001 = 0.1%)
            rebalance_frequency: Days between portfolio rebalances
            vol_target: Target annualized volatility (None to disable, 0.15 = 15%)
            vol_lookback: Days to calculate realized volatility
            max_leverage: Maximum portfolio leverage
            min_leverage: Minimum portfolio leverage
            verbose: Whether to print backtest progress
        """
        self.initial_capital = initial_capital
        self.transaction_cost = transaction_cost
        self.rebalance_frequency = rebalance_frequency
        self.verbose = verbose
        
        # Volatility targeting
        self.vol_targeter = PortfolioVolatilityTargeter(
            target_vol=vol_target if vol_target else 0.15,
            lookback_days=vol_lookback,
            max_leverage=max_leverage,
            min_leverage=min_leverage,
            enabled=(vol_target is not None)
        )
        
    def run(self, data, strategy):
        """
        Run backtest for a strategy
        
        Args:
            data: Clean OHLCV data (from data_cleaner)
            strategy: Strategy object with generate_signals() method
            
        Returns:
            Dictionary with backtest results
        """
        if self.verbose:
            print(f"\n{'='*70}")
            print(f"BACKTESTING: {strategy.name}")
            print(f"{'='*70}")
            print(f"Initial Capital: ₹{self.initial_capital:,.0f}")
            print(f"Transaction Cost: {self.transaction_cost*100}%")
            print(f"Rebalance Frequency: Every {self.rebalance_frequency} days")
            
            if self.vol_targeter.enabled:
                print(f"Volatility Targeting: ENABLED")
                print(f"  Target Volatility: {self.vol_targeter.target_vol*100:.1f}%")
                print(f"  Lookback Days: {self.vol_targeter.lookback_days}")
                print(f"  Leverage Range: {self.vol_targeter.min_leverage:.1f}x - {self.vol_targeter.max_leverage:.1f}x")
            else:
                print(f"Volatility Targeting: DISABLED")
            
            print(f"{'='*70}\n")
        
        # Get all trading dates
        all_dates = sorted(data['date'].unique())
        
        # Skip initial dates without enough data
        start_idx = strategy.lookback_period + 50
        all_dates = all_dates[start_idx:]
        
        if self.verbose:
            print(f"Backtest period: {all_dates[0]} to {all_dates[-1]}")
            print(f"Total trading days: {len(all_dates)}\n")
        
        # Initialize portfolio tracking
        portfolio_value = []
        holdings = {}  # {symbol: shares}
        cash = self.initial_capital
        
        last_rebalance_date = None
        rebalance_count = 0
        trades_executed = 0
        
        # Simulate trading day by day
        for i, date in enumerate(all_dates):
            # Check if it's time to rebalance
            should_rebalance = False
            
            if last_rebalance_date is None:
                should_rebalance = True  # First day
            elif (date - last_rebalance_date).days >= self.rebalance_frequency:
                should_rebalance = True
            
            # Get current prices
            current_prices = data[data['date'] == date].set_index('Symbol')['close'].to_dict()
            
            # Calculate current portfolio value
            holdings_value = sum(
                holdings.get(symbol, 0) * current_prices.get(symbol, 0)
                for symbol in holdings.keys()
            )
            total_value = cash + holdings_value
            
            # Rebalance if needed
            if should_rebalance:
                rebalance_count += 1
                
                # Generate signals
                signals = strategy.generate_signals(data, date)
                
                if len(signals) == 0:
                    if self.verbose:
                        print(f"  {date}: No valid signals, skipping rebalance")
                else:
                    # Apply volatility targeting if enabled
                    vol_scaling = 1.0
                    realized_vol = None
                    
                    if self.vol_targeter.enabled and len(portfolio_value) >= self.vol_targeter.lookback_days:
                        # Get recent portfolio history
                        recent_history = pd.DataFrame(portfolio_value[-self.vol_targeter.lookback_days:])
                        
                        # Apply volatility targeting
                        signals, vol_metadata = self.vol_targeter.scale_portfolio(signals, recent_history)
                        vol_scaling = vol_metadata.get('scaling', 1.0)
                        realized_vol = vol_metadata.get('realized_vol_pct', None)
                    
                    # Sell all current holdings
                    for symbol in list(holdings.keys()):
                        if symbol in current_prices and holdings[symbol] > 0:
                            sell_value = holdings[symbol] * current_prices[symbol]
                            sell_cost = sell_value * self.transaction_cost
                            cash += sell_value - sell_cost
                            trades_executed += 1
                    
                    holdings = {}
                    
                    # Buy new positions based on signals
                    buy_signals = signals[signals['signal'] > 0].copy()
                    
                    for _, row in buy_signals.iterrows():
                        symbol = row['Symbol']
                        target_allocation = row['signal']
                        
                        if symbol in current_prices:
                            target_value = total_value * target_allocation
                            buy_cost = target_value * self.transaction_cost
                            actual_buy_value = target_value - buy_cost
                            
                            shares = actual_buy_value / current_prices[symbol]
                            holdings[symbol] = shares
                            cash -= target_value
                            trades_executed += 1
                    
                    last_rebalance_date = date
                    
                    if self.verbose and i % 20 == 0:  # Progress update
                        vol_info = f" | Vol: {realized_vol:.1f}% (scaling: {vol_scaling:.2f}x)" if realized_vol else ""
                        print(f"  {date}: Rebalance #{rebalance_count} | Portfolio: ₹{total_value:,.0f} | Holdings: {len(holdings)} stocks{vol_info}")
            
            # Record daily portfolio value
            portfolio_value.append({
                'date': date,
                'total_value': total_value,
                'cash': cash,
                'holdings_value': holdings_value,
                'num_positions': len(holdings)
            })
        
        if self.verbose:
            print(f"\n{'='*70}")
            print(f"BACKTEST COMPLETE")
            print(f"{'='*70}")
            print(f"Total rebalances: {rebalance_count}")
            print(f"Total trades: {trades_executed}")
            print(f"{'='*70}\n")
        
        # Convert to dataframe
        portfolio_df = pd.DataFrame(portfolio_value)
        
        # Calculate performance metrics
        results = self._calculate_metrics(portfolio_df)
        results['portfolio_history'] = portfolio_df
        results['strategy_name'] = strategy.name
        results['rebalance_count'] = rebalance_count
        results['trades_executed'] = trades_executed
        
        return results
    
    def _calculate_metrics(self, portfolio_df):
        """
        Calculate performance metrics
        
        Args:
            portfolio_df: DataFrame with daily portfolio values
            
        Returns:
            Dictionary with performance metrics
        """
        # Daily returns
        portfolio_df['daily_return'] = portfolio_df['total_value'].pct_change()
        
        # Total return
        initial_value = portfolio_df['total_value'].iloc[0]
        final_value = portfolio_df['total_value'].iloc[-1]
        total_return = (final_value - initial_value) / initial_value
        
        # Annualized return
        days = len(portfolio_df)
        years = days / 252  # Trading days per year
        annualized_return = (1 + total_return) ** (1/years) - 1
        
        # Volatility (annualized)
        daily_vol = portfolio_df['daily_return'].std()
        annualized_vol = daily_vol * np.sqrt(252)
        
        # Sharpe ratio (assuming 6% risk-free rate)
        risk_free_rate = 0.06
        sharpe_ratio = (annualized_return - risk_free_rate) / annualized_vol if annualized_vol > 0 else 0
        
        # Max drawdown
        portfolio_df['cummax'] = portfolio_df['total_value'].cummax()
        portfolio_df['drawdown'] = (portfolio_df['total_value'] - portfolio_df['cummax']) / portfolio_df['cummax']
        max_drawdown = portfolio_df['drawdown'].min()
        
        # Year-by-year returns
        portfolio_df['year'] = portfolio_df['date'].dt.year
        yearly_returns = {}
        
        for year in portfolio_df['year'].unique():
            year_data = portfolio_df[portfolio_df['year'] == year]
            if len(year_data) > 1:
                year_start = year_data['total_value'].iloc[0]
                year_end = year_data['total_value'].iloc[-1]
                year_return = (year_end - year_start) / year_start
                yearly_returns[year] = year_return
        
        # Win rate (percentage of positive days)
        positive_days = (portfolio_df['daily_return'] > 0).sum()
        total_days = len(portfolio_df['daily_return'].dropna())
        win_rate = positive_days / total_days if total_days > 0 else 0
        
        results = {
            'initial_capital': initial_value,
            'final_capital': final_value,
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'annualized_return': annualized_return,
            'annualized_return_pct': annualized_return * 100,
            'annualized_volatility': annualized_vol,
            'annualized_volatility_pct': annualized_vol * 100,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'max_drawdown_pct': max_drawdown * 100,
            'win_rate': win_rate,
            'win_rate_pct': win_rate * 100,
            'yearly_returns': yearly_returns,
            'total_days': days
        }
        
        return results
    
    def print_results(self, results):
        """
        Pretty print backtest results
        
        Args:
            results: Results dictionary from run()
        """
        print(f"\n{'='*70}")
        print(f"PERFORMANCE SUMMARY: {results['strategy_name']}")
        print(f"{'='*70}\n")
        
        print(f"OVERALL PERFORMANCE")
        print(f"{'─'*70}")
        print(f"  Initial Capital:        ₹{results['initial_capital']:>15,.0f}")
        print(f"  Final Capital:          ₹{results['final_capital']:>15,.0f}")
        print(f"  Total Return:           {results['total_return_pct']:>15.2f}%")
        print(f"  Annualized Return:      {results['annualized_return_pct']:>15.2f}%")
        print(f"  Total Days:             {results['total_days']:>15}")
        print()
        
        print(f"RISK METRICS")
        print(f"{'─'*70}")
        print(f"  Annualized Volatility:  {results['annualized_volatility_pct']:>15.2f}%")
        print(f"  Sharpe Ratio:           {results['sharpe_ratio']:>15.2f}")
        print(f"  Max Drawdown:           {results['max_drawdown_pct']:>15.2f}%")
        print(f"  Win Rate:               {results['win_rate_pct']:>15.2f}%")
        print()
        
        print(f"YEAR-BY-YEAR RETURNS")
        print(f"{'─'*70}")
        for year, ret in sorted(results['yearly_returns'].items()):
            print(f"  {year}:                    {ret*100:>15.2f}%")
        print()
        
        print(f" TRADING ACTIVITY")
        print(f"{'─'*70}")
        print(f"  Rebalances:             {results['rebalance_count']:>15}")
        print(f"  Total Trades:           {results['trades_executed']:>15}")
        print()
        
        print(f"{'='*70}\n")