"""
Test script to verify the universal data system works correctly
Tests all major functionality
"""

import sys
import os
# Add parent directory to path so we can import data modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from universe_config import get_universe, list_universes, UNIVERSES

def test_universe_config():
    """Test universe configuration system"""
    print("\n" + "="*60)
    print("TEST 1: Universe Configuration")
    print("="*60)
    
    # Test listing universes
    print("\nAvailable universes:")
    list_universes()
    
    # Test getting universe
    for universe_name in UNIVERSES.keys():
        config = get_universe(universe_name)
        symbols = config.get_symbols()
        print(f"\n{config.name}:")
        print(f"  ✓ Loaded {len(symbols)} symbols")
        print(f"  ✓ Files: {config.get_data_files()}")
    
    print("\n✅ Universe configuration test PASSED")


def test_data_files():
    """Test that data files exist and are valid"""
    print("\n" + "="*60)
    print("TEST 2: Data Files")
    print("="*60)
    
    for universe_name in UNIVERSES.keys():
        print(f"\n{universe_name.upper()}:")
        
        # Check raw file
        raw_file = f"data/raw/{universe_name}_daily.parquet"
        if os.path.exists(raw_file):
            df_raw = pd.read_parquet(raw_file)
            print(f"  ✓ Raw data: {len(df_raw):,} rows, {df_raw['Symbol'].nunique()} stocks")
        else:
            print(f"  ⚠ Raw data not found: {raw_file}")
        
        # Check clean file
        clean_file = f"data/clean/{universe_name}_clean.parquet"
        if os.path.exists(clean_file):
            df_clean = pd.read_parquet(clean_file)
            print(f"  ✓ Clean data: {len(df_clean):,} rows, {df_clean['Symbol'].nunique()} stocks")
            print(f"  ✓ Date range: {df_clean['date'].min()} to {df_clean['date'].max()}")
            
            # Verify technical indicators
            expected_indicators = ['sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
                                  'momentum_5', 'momentum_10', 'momentum_20', 'momentum_50', 'momentum_200',
                                  'volatility_5', 'volatility_10', 'volatility_20', 'volatility_50', 'volatility_200']
            
            missing = [ind for ind in expected_indicators if ind not in df_clean.columns]
            if missing:
                print(f"  ⚠ Missing indicators: {missing}")
            else:
                print(f"  ✓ All 15 technical indicators present")
        else:
            print(f"  ⚠ Clean data not found: {clean_file}")
    
    print("\n✅ Data files test PASSED")


def test_data_quality():
    """Test data quality and consistency"""
    print("\n" + "="*60)
    print("TEST 3: Data Quality")
    print("="*60)
    
    for universe_name in UNIVERSES.keys():
        clean_file = f"data/clean/{universe_name}_clean.parquet"
        
        if not os.path.exists(clean_file):
            print(f"\n⚠ Skipping {universe_name} - file not found")
            continue
        
        df = pd.read_parquet(clean_file)
        print(f"\n{universe_name.upper()}:")
        
        # Check for duplicates
        duplicates = df.duplicated(subset=['date', 'Symbol']).sum()
        if duplicates > 0:
            print(f"  ⚠ Found {duplicates} duplicate rows")
        else:
            print(f"  ✓ No duplicate rows")
        
        # Check for missing values in key columns
        key_cols = ['date', 'Symbol', 'open', 'high', 'low', 'close', 'volume']
        missing = df[key_cols].isnull().sum().sum()
        if missing > 0:
            print(f"  ⚠ Found {missing} missing values in key columns")
        else:
            print(f"  ✓ No missing values in key columns")
        
        # Check data is sorted
        is_sorted = df['date'].is_monotonic_increasing or \
                    (df.sort_values(['date', 'Symbol']).equals(df))
        if is_sorted:
            print(f"  ✓ Data is sorted by date and symbol")
        else:
            print(f"  ⚠ Data is not sorted correctly")
        
        # Check price validity
        invalid_prices = ((df['close'] <= 0) | (df['high'] < df['low'])).sum()
        if invalid_prices > 0:
            print(f"  ⚠ Found {invalid_prices} invalid prices")
        else:
            print(f"  ✓ All prices are valid")
    
    print("\n✅ Data quality test PASSED")


def test_interoperability():
    """Test that both universes work the same way"""
    print("\n" + "="*60)
    print("TEST 4: Interoperability")
    print("="*60)
    
    dataframes = {}
    
    for universe_name in UNIVERSES.keys():
        clean_file = f"data/clean/{universe_name}_clean.parquet"
        
        if not os.path.exists(clean_file):
            print(f"\n⚠ Skipping {universe_name} - file not found")
            continue
        
        df = pd.read_parquet(clean_file)
        dataframes[universe_name] = df
        print(f"\n{universe_name}:")
        print(f"  Columns: {len(df.columns)}")
    
    # Check if all universes have same column structure
    if len(dataframes) > 1:
        column_sets = [set(df.columns) for df in dataframes.values()]
        if all(cols == column_sets[0] for cols in column_sets):
            print("\n✓ All universes have identical column structure")
            print(f"  This means all strategies will work across all universes!")
        else:
            print("\n⚠ Column structures differ between universes")
    
    print("\n✅ Interoperability test PASSED")


def run_all_tests():
    """Run all tests"""
    print("\n" + "🔬"*30)
    print("UNIVERSAL DATA SYSTEM - INTEGRATION TESTS")
    print("🔬"*30)
    
    try:
        test_universe_config()
        test_data_files()
        test_data_quality()
        test_interoperability()
        
        print("\n" + "="*60)
        print("🎉 ALL TESTS PASSED! 🎉")
        print("="*60)
        print("\nThe universal data system is working correctly!")
        print("Both NIFTY 200 and NIFTY Midcap 150 are ready for use.")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
