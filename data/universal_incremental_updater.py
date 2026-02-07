"""
Universal Incremental Data Updater
Only downloads new data since last update - works with any universe
"""

import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import os
import logging
from universe_config import get_universe
from universal_data_cleaner import UniversalDataCleaner

logger = logging.getLogger(__name__)

class UniversalIncrementalUpdater:
    """
    Updates data incrementally instead of re-downloading everything
    Works with any configured stock universe
    """
    
    def __init__(self, universe='nifty200'):
        """
        Initialize the updater for a specific universe
        
        Args:
            universe: Name of the universe (e.g., 'nifty200', 'nifty150midcap')
        """
        self.universe = universe
        self.config = get_universe(universe)
        self.symbols = self.config.get_symbols()
        
        self.raw_file = f"data/raw/{universe}_daily.parquet"
        self.clean_file = f"data/clean/{universe}_clean.parquet"
    
    def needs_update(self):
        """
        Check if data needs updating
        
        Returns:
            tuple: (needs_update: bool, last_date: datetime, days_old: int)
        """
        if not os.path.exists(self.raw_file):
            logger.info(f"No existing data file for {self.config.name} - full download needed")
            return True, None, None
        
        # Load existing data
        data = pd.read_parquet(self.raw_file)
        last_date = pd.to_datetime(data['date'].max())
        
        # Remove timezone if present
        if last_date.tz is not None:
            last_date = last_date.tz_localize(None)
        
        days_old = (datetime.now() - last_date).days
        
        logger.info(f"{self.config.name} - Last date: {last_date}, Days old: {days_old}")
        
        # Need update if data is more than 1 day old
        return days_old >= 1, last_date, days_old
    
    def download_incremental_data(self, start_date):
        """
        Download only new data since start_date
        
        Args:
            start_date: Date to start download from
            
        Returns:
            DataFrame with new data
        """
        logger.info(f"Downloading incremental data for {self.config.name} since {start_date}...")
        
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date_str = start_date.strftime('%Y-%m-%d')
        
        all_data = []
        successful = 0
        failed = 0
        
        for symbol in self.symbols:
            try:
                print(f"Updating {symbol}...")
                stock = yf.Ticker(symbol)
                df = stock.history(start=start_date_str, end=end_date)
                
                if df.empty:
                    failed += 1
                    continue
                
                # Clean up dataframe
                df = df.reset_index()
                df['Symbol'] = symbol.replace('.NS', '')
                
                df = df.rename(columns={
                    'Date': 'date',
                    'Open': 'open',
                    'High': 'high',
                    'Low': 'low',
                    'Close': 'close',
                    'Volume': 'volume'
                })
                
                df = df[['date', 'Symbol', 'open', 'high', 'low', 'close', 'volume']]
                df = df.dropna()
                
                all_data.append(df)
                successful += 1
                
            except Exception as e:
                logger.error(f"Error downloading {symbol}: {e}")
                failed += 1
        
        logger.info(f"Incremental download complete - Success: {successful}, Failed: {failed}")
        
        if not all_data:
            return None
        
        # Combine all data
        combined = pd.concat(all_data, ignore_index=True)
        combined = combined.sort_values(['date', 'Symbol']).reset_index(drop=True)
        
        return combined
    
    def update(self):
        """
        Main update function - checks if update needed and performs it
        
        Returns:
            bool: True if update was performed, False otherwise
        """
        print(f"\n{'='*60}")
        print(f"Checking for updates - {self.config.name}")
        print(f"{'='*60}\n")
        
        needs_update, last_date, days_old = self.needs_update()
        
        if not needs_update:
            print(f"✓ Data is up to date (last updated: {last_date})")
            return False
        
        if last_date is None:
            print("  No existing data found - use universal_pipeline.py for initial download")
            return False
        
        print(f"Data is {days_old} days old - updating...")
        
        # Download new data
        new_data = self.download_incremental_data(last_date + timedelta(days=1))
        
        if new_data is None:
            print("\n  No new data downloaded (might be weekend/holiday)")
            return False
        
        # Load existing data
        existing_data = pd.read_parquet(self.raw_file)
        
        # Combine with existing
        combined = pd.concat([existing_data, new_data], ignore_index=True)
        
        # Remove duplicates (keep latest)
        combined = combined.drop_duplicates(subset=['date', 'Symbol'], keep='last')
        combined = combined.sort_values(['date', 'Symbol']).reset_index(drop=True)
        
        # Save updated raw data
        combined.to_parquet(self.raw_file, index=False)
        print(f"\n✓ Updated raw data: {self.raw_file}")
        
        # Re-clean all data
        print("\nRe-processing data with indicators...")
        cleaner = UniversalDataCleaner()
        
        cleaned = cleaner.clean_raw_data(combined)
        cleaned = cleaner.remove_dead_stocks(cleaned, min_recent_days=30, max_gap_days=90)
        cleaned = cleaner.remove_low_liquidity_stocks(cleaned, min_avg_volume=10000, min_avg_value=1000000)
        cleaned = cleaner.remove_extreme_movers(cleaned, max_daily_return=0.5, max_daily_drop=-0.5)
        cleaned = cleaner.add_technical_features(cleaned, windows=[5, 10, 20, 50, 200])
        cleaned = cleaner.filter_valid_data(cleaned, min_data_points=200)
        
        # Save cleaned data
        os.makedirs(os.path.dirname(self.clean_file), exist_ok=True)
        cleaned.to_parquet(self.clean_file, index=False)
        
        print(f"\n✓ Updated clean data: {self.clean_file}")
        print(f"  Total rows: {len(cleaned):,}")
        print(f"  Date range: {cleaned['date'].min()} to {cleaned['date'].max()}")
        print(f"  Stocks: {cleaned['Symbol'].nunique()}")
        
        print(f"\n{'='*60}")
        print("Update complete!")
        print(f"{'='*60}")
        
        return True


def update_universe_data(universe='nifty200'):
    """
    Convenience function to update a universe's data
    
    Args:
        universe: Name of the universe to update
    
    Returns:
        bool: True if update was performed
    """
    updater = UniversalIncrementalUpdater(universe=universe)
    return updater.update()


def update_all_universes():
    """
    Update all configured universes
    """
    from universe_config import UNIVERSES
    
    print("\n" + "="*70)
    print("UPDATING ALL UNIVERSES")
    print("="*70)
    
    results = {}
    
    for universe_name in UNIVERSES.keys():
        print(f"\n{'─'*70}")
        results[universe_name] = update_universe_data(universe_name)
    
    print("\n" + "="*70)
    print("ALL UPDATES COMPLETE")
    print("="*70)
    
    for name, updated in results.items():
        status = "✓ Updated" if updated else "○ No update needed"
        print(f"  {status}: {name}")
    
    return results


if __name__ == "__main__":
    import sys
    from universe_config import list_universes
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--all':
            update_all_universes()
        else:
            update_universe_data(sys.argv[1])
    else:
        print("Universal Incremental Updater")
        print()
        list_universes()
        print("\nUsage:")
        print("  python universal_incremental_updater.py <universe>  # Update specific universe")
        print("  python universal_incremental_updater.py --all       # Update all universes")
        print("\nExamples:")
        print("  python universal_incremental_updater.py nifty200")
        print("  python universal_incremental_updater.py nifty150midcap")
        print("  python universal_incremental_updater.py --all")
