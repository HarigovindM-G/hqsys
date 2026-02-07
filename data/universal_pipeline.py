"""
Universal Data Pipeline
Complete pipeline for any stock universe: fetch → clean → prepare for backtest

This script makes it easy to set up data for any universe with a single command.
"""

import sys
import os
from datetime import datetime, timedelta
from universe_config import list_universes, get_universe
from universal_data_fetcher import UniversalDataFetcher, download_universe_data
from universal_data_cleaner import prepare_universe_data


def run_full_pipeline(universe='nifty200', start_date=None, end_date=None, force_download=False):
    """
    Run the complete data pipeline for a universe
    
    Args:
        universe: Name of the universe (e.g., 'nifty200', 'nifty150midcap')
        start_date: Start date for data download (YYYY-MM-DD)
        end_date: End date for data download (YYYY-MM-DD)
        force_download: If True, re-download even if data exists
    
    Returns:
        Cleaned dataframe ready for backtesting
    """
    print("\n" + "="*70)
    print(f"UNIVERSAL DATA PIPELINE - {universe.upper()}")
    print("="*70 + "\n")
    
    # Get universe configuration
    config = get_universe(universe)
    print(f"Universe: {config.name}")
    print(f"Symbols: {len(config.get_symbols())}")
    print()
    
    # Check if raw data already exists
    raw_file = f"data/raw/{universe}_daily.parquet"
    
    if os.path.exists(raw_file) and not force_download:
        print(f"✓ Raw data already exists: {raw_file}")
        print("  Skipping download (use --force to re-download)")
    else:
        # Step 1: Download data
        print("STEP 1: Downloading raw data...")
        print("-" * 70)
        df_raw = download_universe_data(universe, start_date, end_date)
        
        if df_raw is None:
            print("\n  Error: Failed to download data!")
            return None
        
        print()
    
    # Step 2: Clean and prepare data
    print("STEP 2: Cleaning and preparing data...")
    print("-" * 70)
    df_clean = prepare_universe_data(
        universe=universe,
        windows=[5, 10, 20, 50, 200],
        min_data_points=200
    )
    
    if df_clean is None:
        print("\n  Error: Failed to prepare data!")
        return None
    
    print("\n" + "="*70)
    print("PIPELINE COMPLETE!")
    print("="*70)
    print(f"\nYour {config.name} data is ready for backtesting:")
    print(f"  Clean data: data/clean/{universe}_clean.parquet")
    print(f"  Stocks: {df_clean['Symbol'].nunique()}")
    print(f"  Date range: {df_clean['date'].min()} to {df_clean['date'].max()}")
    print(f"  Total rows: {len(df_clean)}")
    
    return df_clean


def main():
    """
    Command-line interface for the pipeline
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Universal Data Pipeline - Fetch and prepare data for any stock universe',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download and prepare NIFTY 200 data
  python universal_pipeline.py nifty200
  
  # Download and prepare NIFTY Midcap 150 data
  python universal_pipeline.py nifty150midcap
  
  # Specify date range
  python universal_pipeline.py nifty200 --start 2020-01-01 --end 2023-12-31
  
  # Force re-download even if data exists
  python universal_pipeline.py nifty200 --force
  
  # List available universes
  python universal_pipeline.py --list
        """
    )
    
    parser.add_argument('universe', nargs='?', help='Universe name (e.g., nifty200, nifty150midcap)')
    parser.add_argument('--start', help='Start date (YYYY-MM-DD)', default=None)
    parser.add_argument('--end', help='End date (YYYY-MM-DD)', default=None)
    parser.add_argument('--force', action='store_true', help='Force re-download even if data exists')
    parser.add_argument('--list', action='store_true', help='List available universes')
    
    args = parser.parse_args()
    
    # List universes
    if args.list:
        list_universes()
        return
    
    # Check if universe was provided
    if not args.universe:
        print("Error: Please specify a universe name\n")
        list_universes()
        print("\nUsage: python universal_pipeline.py <universe_name>")
        print("Example: python universal_pipeline.py nifty150midcap")
        sys.exit(1)
    
    # Run the pipeline
    run_full_pipeline(
        universe=args.universe,
        start_date=args.start,
        end_date=args.end,
        force_download=args.force
    )


if __name__ == "__main__":
    main()
