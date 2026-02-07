"""
Financial Data Incremental Updater
Updates financial data incrementally (quarterly basis)

Since financial data is released quarterly, we only need to update:
- When a new quarter is released
- For new stocks added to the universe
- To fill missing data
"""

import pandas as pd
import os
from datetime import datetime, timedelta
from financial_data_fetcher import FinancialDataFetcher
from financial_data_cleaner import FinancialDataCleaner

class FinancialIncrementalUpdater:
    def __init__(self, universe='nifty200', data_dir='data/financials'):
        """
        Initialize the incremental updater
        
        Args:
            universe: Name of the universe
            data_dir: Financial data directory
        """
        self.universe = universe
        self.data_dir = data_dir
        self.fetcher = FinancialDataFetcher(universe=universe, data_dir=data_dir)
        self.cleaner = FinancialDataCleaner()
        
    def get_latest_data_date(self):
        """
        Get the date of the most recent financial data we have
        
        Returns:
            datetime object or None if no data exists
        """
        clean_dir = os.path.join(self.data_dir, 'clean')
        current_file = os.path.join(clean_dir, f'{self.universe}_quality_metrics_current.csv')
        
        if not os.path.exists(current_file):
            print("No existing data found")
            return None
        
        try:
            df = pd.read_csv(current_file)
            if 'quarter_date' in df.columns:
                df['quarter_date'] = pd.to_datetime(df['quarter_date'])
                latest_date = df['quarter_date'].max()
                print(f"Latest financial data date: {latest_date}")
                return latest_date
        except Exception as e:
            print(f"Error reading existing data: {e}")
            return None
    
    def get_existing_symbols(self):
        """
        Get list of symbols we already have data for
        
        Returns:
            Set of symbols
        """
        clean_dir = os.path.join(self.data_dir, 'clean')
        current_file = os.path.join(clean_dir, f'{self.universe}_quality_metrics_current.csv')
        
        if not os.path.exists(current_file):
            return set()
        
        try:
            df = pd.read_csv(current_file)
            return set(df['symbol'].unique())
        except Exception as e:
            print(f"Error reading existing symbols: {e}")
            return set()
    
    def identify_missing_symbols(self):
        """
        Identify symbols in universe that don't have financial data
        
        Returns:
            List of missing symbols
        """
        all_symbols = set([s.replace('.NS', '') for s in self.fetcher.symbols])
        existing_symbols = self.get_existing_symbols()
        
        missing = all_symbols - existing_symbols
        
        print(f"\nSymbol Coverage:")
        print(f"  Total in universe: {len(all_symbols)}")
        print(f"  Have data for: {len(existing_symbols)}")
        print(f"  Missing data for: {len(missing)}")
        
        return list(missing)
    
    def needs_update(self, force=False):
        """
        Check if we need to update financial data
        
        Financial data is typically released:
        - Q1 (Apr-Jun): Released in July/August
        - Q2 (Jul-Sep): Released in October/November
        - Q3 (Oct-Dec): Released in January/February
        - Q4 (Jan-Mar): Released in April/May
        
        Args:
            force: Force update regardless of date
            
        Returns:
            Boolean indicating if update is needed
        """
        if force:
            print("Force update requested")
            return True
        
        latest_date = self.get_latest_data_date()
        
        if latest_date is None:
            print("No existing data - update needed")
            return True
        
        # Check if we're likely in a new quarter
        today = datetime.now()
        months_since_update = (today.year - latest_date.year) * 12 + (today.month - latest_date.month)
        
        if months_since_update >= 3:
            print(f"Last update was {months_since_update} months ago - update recommended")
            return True
        
        # Check for missing symbols
        missing = self.identify_missing_symbols()
        if missing:
            print(f"Found {len(missing)} symbols without data - update needed")
            return True
        
        print("Data is up to date")
        return False
    
    def update_missing_symbols(self, symbols=None):
        """
        Fetch data only for specified symbols or missing symbols
        
        Args:
            symbols: List of symbols to update, or None to update all missing
            
        Returns:
            Dictionary with fetched data
        """
        if symbols is None:
            symbols = self.identify_missing_symbols()
        
        if not symbols:
            print("No symbols to update")
            return None
        
        print(f"\nUpdating {len(symbols)} symbols...")
        
        # Temporarily override the fetcher's symbol list
        original_symbols = self.fetcher.symbols
        self.fetcher.symbols = [f"{s}.NS" for s in symbols]
        
        # Fetch data
        result = self.fetcher.fetch_all_financials()
        
        # Restore original symbols
        self.fetcher.symbols = original_symbols
        
        return result
    
    def full_update(self, force=False):
        """
        Perform a full update of financial data
        
        Steps:
        1. Check if update is needed
        2. Fetch all data
        3. Clean and process
        4. Merge with existing data
        5. Save updated files
        
        Args:
            force: Force update even if not needed
            
        Returns:
            Updated DataFrame
        """
        if not force and not self.needs_update():
            print("No update needed - use force=True to update anyway")
            return self.load_current_data()
        
        print("\n" + "="*60)
        print("FINANCIAL DATA UPDATE")
        print("="*60)
        
        # Fetch all data
        print("\nStep 1: Fetching data...")
        result = self.fetcher.fetch_all_financials()
        
        if result['quarterly'].empty:
            print("No data fetched - aborting update")
            return None
        
        # Clean data
        print("\nStep 2: Cleaning data...")
        df_clean = self.cleaner.clean_quarterly_data(result['quarterly'])
        df_ttm = self.cleaner.calculate_ttm_metrics(df_clean)
        df_derived = self.cleaner.add_derived_metrics(df_ttm, result['latest'])
        df_quality = self.cleaner.prepare_for_quality_scoring(df_derived)
        
        # Merge with existing data
        print("\nStep 3: Merging with existing data...")
        df_merged = self._merge_with_existing(df_derived, df_quality)
        
        # Save updated data
        print("\nStep 4: Saving updated data...")
        self.cleaner.save_cleaned_data(
            df_merged['quarterly'],
            df_merged['quality'],
            universe=self.universe,
            data_dir=self.data_dir
        )
        
        print("\n" + "="*60)
        print("UPDATE COMPLETE")
        print("="*60)
        print(f"Total stocks: {df_merged['quality']['symbol'].nunique()}")
        print(f"Latest quarter: {df_merged['quality']['quarter_date'].max()}")
        
        return df_merged['quality']
    
    def _merge_with_existing(self, df_quarterly_new, df_quality_new):
        """
        Merge new data with existing historical data
        
        Args:
            df_quarterly_new: New quarterly data
            df_quality_new: New quality metrics
            
        Returns:
            Dictionary with merged quarterly and quality data
        """
        clean_dir = os.path.join(self.data_dir, 'clean')
        
        # Try to load existing quarterly data
        existing_quarterly = None
        quarterly_files = []
        
        if os.path.exists(clean_dir):
            files = os.listdir(clean_dir)
            quarterly_files = [f for f in files if 'quarterly_clean' in f and f.endswith('.csv')]
        
        if quarterly_files:
            quarterly_files.sort(reverse=True)
            existing_path = os.path.join(clean_dir, quarterly_files[0])
            
            try:
                print(f"  Loading existing data from: {quarterly_files[0]}")
                existing_quarterly = pd.read_csv(existing_path)
                existing_quarterly['quarter_date'] = pd.to_datetime(existing_quarterly['quarter_date'])
            except Exception as e:
                print(f"  Error loading existing data: {e}")
        
        # Merge quarterly data
        if existing_quarterly is not None:
            # Combine old and new data
            df_quarterly_combined = pd.concat([existing_quarterly, df_quarterly_new], ignore_index=True)
            
            # Remove duplicates (keep newer data)
            df_quarterly_combined = df_quarterly_combined.sort_values('quarter_date', ascending=False)
            df_quarterly_combined = df_quarterly_combined.drop_duplicates(
                subset=['symbol', 'quarter_date'],
                keep='first'
            )
            
            # Re-sort
            df_quarterly_combined = df_quarterly_combined.sort_values(
                ['symbol', 'quarter_date']
            ).reset_index(drop=True)
            
            print(f"  Merged quarterly data: {len(df_quarterly_combined)} records")
        else:
            df_quarterly_combined = df_quarterly_new
            print(f"  No existing data to merge")
        
        # Quality metrics is always the latest
        df_quality_final = df_quality_new
        
        return {
            'quarterly': df_quarterly_combined,
            'quality': df_quality_final
        }
    
    def load_current_data(self):
        """
        Load the current quality metrics data
        
        Returns:
            DataFrame with current quality metrics
        """
        clean_dir = os.path.join(self.data_dir, 'clean')
        current_file = os.path.join(clean_dir, f'{self.universe}_quality_metrics_current.csv')
        
        if not os.path.exists(current_file):
            print(f"No current data file found: {current_file}")
            return None
        
        df = pd.read_csv(current_file)
        df['quarter_date'] = pd.to_datetime(df['quarter_date'])
        
        print(f"Loaded current data: {len(df)} stocks")
        print(f"Latest quarter: {df['quarter_date'].max()}")
        
        return df


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Update financial data incrementally')
    parser.add_argument('--universe', default='nifty200', help='Stock universe')
    parser.add_argument('--force', action='store_true', help='Force update')
    parser.add_argument('--missing-only', action='store_true', help='Update only missing symbols')
    
    args = parser.parse_args()
    
    updater = FinancialIncrementalUpdater(universe=args.universe)
    
    if args.missing_only:
        updater.update_missing_symbols()
    else:
        updater.full_update(force=args.force)
