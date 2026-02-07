"""
Simple Momentum Strategy
Buy stocks with highest momentum over lookback period
"""

import pandas as pd
import numpy as np

class MomentumStrategy:
    def __init__(self, 
                 lookback_period=20, 
                 top_n=4):
        """
        Initialize momentum strategy
        
        Args:
            lookback_period: Days to look back for momentum calculation
            top_n: Number of top stocks to select
        """
        self.lookback_period = lookback_period
        self.top_n = top_n
        self.name = f"Momentum_{lookback_period}d_Top{top_n}"
        
    def generate_signals(self, data, date):
        """
        Generate signals for a specific date
        
        Args:
            data: DataFrame with cleaned stock data
            date: Date to generate signals for
            
        Returns:
            DataFrame with Symbol and signal score (0-1)
        """
        # Get data up to and including this date
        data_until_date = data[data['date'] <= date].copy()
        
        # Get the latest available data for each stock
        latest_data = data_until_date.groupby('Symbol').tail(1)
        
        # Get momentum column
        momentum_col = f'momentum_{self.lookback_period}'
        
        # Check if momentum column exists
        if momentum_col not in latest_data.columns:
            raise ValueError(f"Momentum column '{momentum_col}' not found. Available columns: {list(latest_data.columns)}")
        
        # Remove stocks with NaN momentum (not enough history)
        valid_stocks = latest_data.dropna(subset=[momentum_col])
        
        if len(valid_stocks) == 0:
            # No valid stocks for this date
            return pd.DataFrame(columns=['Symbol', 'signal', 'momentum', 'rank'])
        
        # Rank stocks by momentum (higher = better)
        valid_stocks = valid_stocks.copy()
        valid_stocks['rank'] = valid_stocks[momentum_col].rank(ascending=False, method='first')
        
        # Select top N stocks
        valid_stocks['signal'] = (valid_stocks['rank'] <= self.top_n).astype(int)
        
        # Normalize signal to 0-1 (equal weight for all selected stocks)
        # If stock is in top N, give it signal = 1/top_n
        # If not in top N, give it signal = 0
        valid_stocks['signal'] = valid_stocks['signal'] * (1.0 / self.top_n)
        
        # Prepare output
        output = valid_stocks[['Symbol', 'signal', momentum_col, 'rank']].copy()
        output = output.rename(columns={momentum_col: 'momentum'})
        
        return output
    
    def backtest(self, data, start_date=None, end_date=None):
        """
        Run strategy over historical data
        
        Args:
            data: DataFrame with cleaned stock data
            start_date: Start date for backtest (default: earliest date with valid signals)
            end_date: End date for backtest (default: latest date in data)
            
        Returns:
            DataFrame with signals for each date
        """
        # Get unique dates
        all_dates = sorted(data['date'].unique())
        
        # Filter dates if specified
        if start_date:
            all_dates = [d for d in all_dates if d >= pd.to_datetime(start_date)]
        if end_date:
            all_dates = [d for d in all_dates if d <= pd.to_datetime(end_date)]
        
        # Skip initial dates that don't have enough data for momentum calculation
        min_required_days = self.lookback_period + 50  # Buffer
        all_dates = all_dates[min_required_days:]
        
        print(f"\n{'='*60}")
        print(f"Backtesting {self.name}")
        print(f"Date range: {all_dates[0]} to {all_dates[-1]}")
        print(f"Total days: {len(all_dates)}")
        print(f"{'='*60}\n")
        
        # Generate signals for each date
        all_signals = []
        
        for i, date in enumerate(all_dates):
            if i % 50 == 0:  # Progress update every 50 days
                print(f"Processing {i}/{len(all_dates)} days... ({date})")
            
            signals = self.generate_signals(data, date)
            signals['date'] = date
            all_signals.append(signals)
        
        # Combine all signals
        result = pd.concat(all_signals, ignore_index=True)
        
        print(f"\n✓ Backtest complete!")
        print(f"  Total signal rows: {len(result)}")
        print(f"  Dates processed: {len(all_dates)}")
        
        return result
    
    def get_summary(self, signals):
        """
        Get summary statistics of generated signals
        
        Args:
            signals: DataFrame from backtest()
            
        Returns:
            Dictionary with summary stats
        """
        total_signals = signals[signals['signal'] > 0]
        
        summary = {
            'strategy_name': self.name,
            'total_days': signals['date'].nunique(),
            'total_stock_picks': len(total_signals),
            'unique_stocks_picked': total_signals['Symbol'].nunique(),
            'avg_picks_per_day': len(total_signals) / signals['date'].nunique(),
            'top_5_most_picked': total_signals['Symbol'].value_counts().head(5).to_dict()
        }
        
        return summary