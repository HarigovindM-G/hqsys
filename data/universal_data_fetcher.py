"""
Universal data fetcher for downloading historical stock data
Works with any configured stock universe (NIFTY 200, NIFTY Midcap 150, etc.)
Uses yfinance to download OHLCV data
"""

import yfinance as yf
import pandas as pd
import os
from datetime import datetime, timedelta
from universe_config import get_universe, list_universes

class UniversalDataFetcher:
    def __init__(self, universe='nifty200', data_dir="data/raw"):
        """
        Initialize the universal data fetcher
        
        Args:
            universe: Name of the universe to fetch data for (e.g., 'nifty200', 'nifty150midcap')
            data_dir: Directory to store raw data files
        """
        self.universe_config = get_universe(universe)
        self.universe_name = universe
        self.data_dir = data_dir
        self.symbols = self.universe_config.get_symbols()
        
        # Create directory if it doesn't exist
        os.makedirs(self.data_dir, exist_ok=True)
        
        print(f"Initialized fetcher for {self.universe_config.name}")
        print(f"  Total symbols: {len(self.symbols)}")
        
    def download_stock_data(self, symbol, start_date, end_date):
        """
        Download historical data for a single stock
        
        Args:
            symbol: Stock symbol (e.g., 'RELIANCE.NS')
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            
        Returns:
            DataFrame with OHLCV data or None if failed
        """
        try:
            print(f"Downloading {symbol}...")
            
            # Download data using yfinance
            stock = yf.Ticker(symbol)
            df = stock.history(start=start_date, end=end_date)
            
            # Check if we got data
            if df.empty:
                print(f"  No data for {symbol}")
                return None
            
            # Clean up the dataframe
            df = df.reset_index()
            df['Symbol'] = symbol.replace('.NS', '')  # Remove .NS suffix for cleaner storage
            
            # Rename columns to our standard format
            df = df.rename(columns={
                'Date': 'date',
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            # Keep only the columns we need
            df = df[['date', 'Symbol', 'open', 'high', 'low', 'close', 'volume']]
            
            # Remove any rows with missing data
            df = df.dropna()
            
            print(f"  Downloaded {len(df)} days of data for {symbol}")
            return df
            
        except Exception as e:
            print(f"  Error downloading {symbol}: {str(e)}")
            return None
    
    def download_all_stocks(self, start_date=None, end_date=None):
        """
        Download data for all stocks in the universe
        
        Args:
            start_date: Start date (YYYY-MM-DD). Defaults to 3 years ago
            end_date: End date (YYYY-MM-DD). Defaults to today
            
        Returns:
            Combined DataFrame with all stock data
        """
        # Set default dates if not provided
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        if start_date is None:
            # Default to 3 years of history
            start = datetime.now() - timedelta(days=3*365)
            start_date = start.strftime('%Y-%m-%d')
        
        print(f"\n{'='*60}")
        print(f"Downloading {self.universe_config.name} data")
        print(f"From {start_date} to {end_date}")
        print(f"Total symbols: {len(self.symbols)}")
        print(f"{'='*60}\n")
        
        all_data = []
        successful = 0
        failed = 0
        
        for symbol in self.symbols:
            df = self.download_stock_data(symbol, start_date, end_date)
            
            if df is not None:
                all_data.append(df)
                successful += 1
            else:
                failed += 1
        
        print(f"\n{'='*60}")
        print(f"Download complete!")
        print(f"Successful: {successful} | Failed: {failed}")
        print(f"{'='*60}\n")
        
        if not all_data:
            print("  No data downloaded!")
            return None
        
        # Combine all dataframes
        combined_df = pd.concat(all_data, ignore_index=True)
        
        # Sort by date and symbol
        combined_df = combined_df.sort_values(['date', 'Symbol']).reset_index(drop=True)
        
        return combined_df
    
    def save_to_parquet(self, df, filename=None):
        """
        Save dataframe to parquet format
        
        Args:
            df: DataFrame to save
            filename: Name of the file (optional, auto-generated if not provided)
        """
        if filename is None:
            filename = f"{self.universe_name}_daily.parquet"
        
        filepath = os.path.join(self.data_dir, filename)
        df.to_parquet(filepath, index=False)
        print(f"✓ Data saved to {filepath}")
        print(f"  Total rows: {len(df)}")
        print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"  Unique stocks: {df['Symbol'].nunique()}")
        
    def load_from_parquet(self, filename=None):
        """
        Load data from parquet file
        
        Args:
            filename: Name of the file to load (optional, auto-generated if not provided)
            
        Returns:
            DataFrame with stock data
        """
        if filename is None:
            filename = f"{self.universe_name}_daily.parquet"
        
        filepath = os.path.join(self.data_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"  File not found: {filepath}")
            return None
        
        df = pd.read_parquet(filepath)
        print(f"✓ Data loaded from {filepath}")
        print(f"  Total rows: {len(df)}")
        print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"  Unique stocks: {df['Symbol'].nunique()}")
        
        return df


def download_universe_data(universe='nifty200', start_date=None, end_date=None):
    """
    Quick function to download and save data for any universe
    
    Args:
        universe: Name of the universe (e.g., 'nifty200', 'nifty150midcap')
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
    """
    fetcher = UniversalDataFetcher(universe=universe)
    df = fetcher.download_all_stocks(start_date, end_date)
    
    if df is not None:
        fetcher.save_to_parquet(df)
        return df
    
    return None


if __name__ == "__main__":
    import sys
    
    # Show available universes
    list_universes()
    
    # Allow command-line usage
    if len(sys.argv) > 1:
        universe = sys.argv[1]
        print(f"\nDownloading data for {universe}...")
        download_universe_data(universe)
    else:
        print("\nUsage: python universal_data_fetcher.py <universe_name>")
        print("Example: python universal_data_fetcher.py nifty150midcap")
