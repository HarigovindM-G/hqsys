"""
Universal data cleaning utilities
Takes raw data and prepares it for analysis
Works with any stock universe
"""

import pandas as pd
import numpy as np
import os

class UniversalDataCleaner:
    def __init__(self):
        pass
    
    def clean_raw_data(self, df):
        """
        Clean raw OHLCV data
        
        Args:
            df: Raw dataframe from data_fetcher
            
        Returns:
            Cleaned dataframe
        """
        print("Cleaning data...")
        
        # Make a copy to avoid modifying original
        df = df.copy()
        
        # Remove timezone from dates (makes life easier)
        df['date'] = pd.to_datetime(df['date']).dt.tz_localize(None)
        
        # Sort by date and symbol
        df = df.sort_values(['date', 'Symbol']).reset_index(drop=True)
        
        # Remove any duplicate rows (same date + symbol)
        df = df.drop_duplicates(subset=['date', 'Symbol'], keep='last')
        
        # Remove any rows with missing or invalid prices
        df = df.dropna(subset=['open', 'high', 'low', 'close', 'volume'])
        df = df[df['close'] > 0]  # Price must be positive
        df = df[df['volume'] >= 0]  # Volume can't be negative
        
        # Add some useful derived columns
        df['returns'] = df.groupby('Symbol')['close'].pct_change()  # Daily returns
        
        print(f"✓ Cleaned {len(df)} rows")
        print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"  Stocks: {df['Symbol'].nunique()}")
        
        return df
    
    def add_technical_features(self, df, windows=[5, 10, 20, 50]):
        """
        Add technical indicators that strategies might need
        
        Args:
            df: Cleaned dataframe
            windows: List of lookback periods for moving averages
            
        Returns:
            Dataframe with additional technical features
        """
        print(f"Adding technical features (windows: {windows})...")
        
        df = df.copy()
        
        # For each stock separately, calculate indicators
        for window in windows:
            # Moving average of close price
            df[f'sma_{window}'] = df.groupby('Symbol')['close'].transform(
                lambda x: x.rolling(window=window, min_periods=window).mean()
            )
            
            # Momentum: price today vs price N days ago
            df[f'momentum_{window}'] = df.groupby('Symbol')['close'].transform(
                lambda x: x.pct_change(periods=window)
            )
            
            # Volatility: standard deviation of returns
            df[f'volatility_{window}'] = df.groupby('Symbol')['returns'].transform(
                lambda x: x.rolling(window=window, min_periods=window).std()
            )
        
        print(f"✓ Added technical features")
        
        return df
    
    def filter_valid_data(self, df, min_data_points=50):
        """
        Remove stocks that don't have enough historical data
        
        Args:
            df: Dataframe with stock data
            min_data_points: Minimum number of days required per stock
            
        Returns:
            Filtered dataframe
        """
        print(f"Filtering stocks with at least {min_data_points} days of data...")
        
        # Count data points per stock
        counts = df.groupby('Symbol').size()
        valid_stocks = counts[counts >= min_data_points].index
        
        df_filtered = df[df['Symbol'].isin(valid_stocks)].copy()
        
        removed = len(counts) - len(valid_stocks)
        print(f"✓ Kept {len(valid_stocks)} stocks, removed {removed} stocks")
        
        return df_filtered
    
    def remove_dead_stocks(self, df, min_recent_days=30, max_gap_days=90):
        """
        Remove delisted/dead stocks that have no recent trading activity
        
        Args:
            df: Dataframe with stock data
            min_recent_days: Must have data within this many days from latest date
            max_gap_days: Maximum allowed gap in trading (detects delisting)
            
        Returns:
            Filtered dataframe with active stocks only
        """
        print(f"Removing dead/delisted stocks...")
        
        # Get the latest date in dataset
        latest_date = df['date'].max()
        
        # For each stock, get the last trading date
        last_dates = df.groupby('Symbol')['date'].max()
        
        # Filter 1: Stock must have recent data (within min_recent_days)
        cutoff_date = latest_date - pd.Timedelta(days=min_recent_days)
        active_stocks = last_dates[last_dates >= cutoff_date].index
        
        # Filter 2: Check for large gaps (possible delisting)
        stocks_to_remove = []
        for symbol in active_stocks:
            stock_data = df[df['Symbol'] == symbol]['date'].sort_values()
            if len(stock_data) < 2:
                continue
            
            # Calculate gaps between consecutive trading dates
            gaps = stock_data.diff().dt.days
            max_gap = gaps.max()
            
            # If there's a gap larger than max_gap_days, likely delisted then relisted
            if max_gap > max_gap_days:
                stocks_to_remove.append(symbol)
        
        # Remove stocks with large gaps
        active_stocks = [s for s in active_stocks if s not in stocks_to_remove]
        
        df_filtered = df[df['Symbol'].isin(active_stocks)].copy()
        
        removed = df['Symbol'].nunique() - len(active_stocks)
        print(f"✓ Kept {len(active_stocks)} active stocks, removed {removed} dead/delisted stocks")
        
        if removed > 0:
            removed_symbols = set(df['Symbol'].unique()) - set(active_stocks)
            print(f"  Removed: {sorted(list(removed_symbols))[:10]}{'...' if len(removed_symbols) > 10 else ''}")
        
        return df_filtered
    
    def remove_low_liquidity_stocks(self, df, min_avg_volume=10000, min_avg_value=1000000):
        """
        Remove illiquid stocks that can't be traded in practice
        
        Args:
            df: Dataframe with stock data
            min_avg_volume: Minimum average daily volume
            min_avg_value: Minimum average daily traded value (price * volume)
            
        Returns:
            Filtered dataframe with liquid stocks only
        """
        print(f"Removing low liquidity stocks...")
        
        # Calculate average volume and value per stock
        df['traded_value'] = df['close'] * df['volume']
        
        stock_stats = df.groupby('Symbol').agg({
            'volume': 'mean',
            'traded_value': 'mean'
        })
        
        # Filter stocks by liquidity
        liquid_stocks = stock_stats[
            (stock_stats['volume'] >= min_avg_volume) & 
            (stock_stats['traded_value'] >= min_avg_value)
        ].index
        
        df_filtered = df[df['Symbol'].isin(liquid_stocks)].copy()
        
        # Remove temporary column
        df_filtered = df_filtered.drop(columns=['traded_value'])
        
        removed = df['Symbol'].nunique() - len(liquid_stocks)
        print(f"✓ Kept {len(liquid_stocks)} liquid stocks, removed {removed} illiquid stocks")
        
        return df_filtered
    
    def remove_extreme_movers(self, df, max_daily_return=0.5, max_daily_drop=-0.5):
        """
        Remove or fix data with extreme price movements (likely errors or penny stocks)
        
        Args:
            df: Dataframe with stock data
            max_daily_return: Maximum acceptable daily return (50% default)
            max_daily_drop: Maximum acceptable daily drop (-50% default)
            
        Returns:
            Filtered dataframe
        """
        print(f"Checking for extreme price movements...")
        
        # Find stocks with suspicious extreme movements
        extreme_stocks = set()
        
        for symbol in df['Symbol'].unique():
            stock_data = df[df['Symbol'] == symbol].copy()
            
            # Calculate daily returns if not present
            if 'returns' not in stock_data.columns:
                stock_data['returns'] = stock_data['close'].pct_change()
            
            # Check for extreme movements
            extreme_up = (stock_data['returns'] > max_daily_return).sum()
            extreme_down = (stock_data['returns'] < max_daily_drop).sum()
            
            # If more than 2 extreme movements, likely a penny stock or bad data
            if extreme_up + extreme_down > 2:
                extreme_stocks.add(symbol)
        
        if extreme_stocks:
            df_filtered = df[~df['Symbol'].isin(extreme_stocks)].copy()
            print(f"✓ Removed {len(extreme_stocks)} stocks with extreme movements")
            print(f"  Removed: {sorted(list(extreme_stocks))[:10]}{'...' if len(extreme_stocks) > 10 else ''}")
        else:
            df_filtered = df.copy()
            print(f"✓ No extreme movers found")
        
        return df_filtered


def prepare_universe_data(universe='nifty200',
                          raw_file=None,
                          clean_file=None,
                          windows=[5, 10, 20, 50, 200],
                          min_data_points=200):
    """
    Full pipeline: load raw data, clean it, add features, save
    
    Args:
        universe: Name of the universe (e.g., 'nifty200', 'nifty150midcap')
        raw_file: Path to raw data file (optional, auto-generated if not provided)
        clean_file: Path to save cleaned data (optional, auto-generated if not provided)
        windows: Lookback periods for technical indicators
        min_data_points: Minimum days of data required per stock
    
    Returns:
        Cleaned dataframe ready for backtesting
    """
    # Auto-generate file paths if not provided
    if raw_file is None:
        raw_file = f"data/raw/{universe}_daily.parquet"
    
    if clean_file is None:
        clean_file = f"data/clean/{universe}_clean.parquet"
    
    print("\n" + "="*60)
    print(f"DATA PREPARATION PIPELINE - {universe.upper()}")
    print("="*60 + "\n")
    
    # Load raw data
    print(f"Loading raw data from {raw_file}...")
    if not os.path.exists(raw_file):
        print(f"  Error: File not found: {raw_file}")
        print("  Please run the data fetcher first!")
        return None
    
    df = pd.read_parquet(raw_file)
    print(f"✓ Loaded {len(df)} rows\n")
    
    # Clean it
    cleaner = UniversalDataCleaner()
    df = cleaner.clean_raw_data(df)
    print()
    
    # Remove dead/delisted stocks
    df = cleaner.remove_dead_stocks(df, min_recent_days=30, max_gap_days=90)
    print()
    
    # Remove low liquidity stocks
    df = cleaner.remove_low_liquidity_stocks(df, min_avg_volume=10000, min_avg_value=1000000)
    print()
    
    # Remove stocks with extreme movements (likely errors or penny stocks)
    df = cleaner.remove_extreme_movers(df, max_daily_return=0.5, max_daily_drop=-0.5)
    print()
    
    # Add technical features (momentum, moving averages, etc.)
    df = cleaner.add_technical_features(df, windows=windows)
    print()
    
    # Filter out stocks with insufficient data
    df = cleaner.filter_valid_data(df, min_data_points=min_data_points)
    print()
    
    # Save cleaned data
    os.makedirs(os.path.dirname(clean_file), exist_ok=True)
    df.to_parquet(clean_file, index=False)
    print(f"✓ Saved cleaned data to {clean_file}\n")
    
    print("="*60)
    print("DATA PREPARATION COMPLETE")
    print("="*60)
    
    return df


if __name__ == "__main__":
    import sys
    from universe_config import list_universes
    
    # Show available universes
    list_universes()
    
    # Allow command-line usage
    if len(sys.argv) > 1:
        universe = sys.argv[1]
        print(f"\nPreparing data for {universe}...")
        prepare_universe_data(universe)
    else:
        print("\nUsage: python universal_data_cleaner.py <universe_name>")
        print("Example: python universal_data_cleaner.py nifty150midcap")
