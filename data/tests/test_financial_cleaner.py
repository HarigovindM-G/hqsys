"""
Test Financial Data Cleaner
Tests the financial data cleaning and processing functionality
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Add parent directory to path so we can import data modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from financial_data_cleaner import FinancialDataCleaner


def create_sample_quarterly_data():
    """Create sample quarterly data for testing"""
    data = []
    
    symbols = ['TCS', 'INFY', 'WIPRO']
    
    # Create 8 quarters of data for each stock
    for symbol in symbols:
        for i in range(8):
            quarter_date = datetime(2024, 3, 31) - timedelta(days=90*i)
            
            data.append({
                'symbol': symbol,
                'quarter': quarter_date.strftime('%b %Y'),
                'revenue': 10000 + i*100 + np.random.randint(-50, 50),
                'net_profit': 2000 + i*20 + np.random.randint(-10, 10),
                'operating_profit': 2500 + i*25,
                'operating_margin': 25.0 + np.random.uniform(-2, 2),
                'expenses': 7500 + i*75,
            })
    
    return pd.DataFrame(data)


def create_sample_latest_data():
    """Create sample latest data for testing"""
    data = [
        {
            'symbol': 'TCS',
            'roe': 42.5,
            'roce': 45.3,
            'debt_to_equity': 0.15,
            'book_value': 125.50,
        },
        {
            'symbol': 'INFY',
            'roe': 28.3,
            'roce': 31.2,
            'debt_to_equity': 0.08,
            'book_value': 235.75,
        },
        {
            'symbol': 'WIPRO',
            'roe': 18.5,
            'roce': 22.1,
            'debt_to_equity': 0.22,
            'book_value': 412.25,
        },
    ]
    
    return pd.DataFrame(data)


def test_parse_quarter_dates():
    """Test quarter date parsing"""
    print("\n" + "="*60)
    print("TEST: Parse Quarter Dates")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    test_data = pd.DataFrame({
        'symbol': ['TEST'] * 5,
        'quarter': ['Mar 2023', 'Sep 2025', "Mar '23", 'Jun 24', 'Dec 2022']
    })
    
    result = cleaner._parse_quarter_dates(test_data)
    
    print("\nParsing results:")
    for i, row in result.iterrows():
        print(f"  '{row['quarter']}' -> {row['quarter_date']}")
    
    # Check if dates were parsed
    has_dates = 'quarter_date' in result.columns
    all_parsed = result['quarter_date'].notna().all()
    
    print(f"\n{'✓' if has_dates and all_parsed else '✗'} All quarters parsed successfully")
    
    return has_dates and all_parsed


def test_clean_quarterly_data():
    """Test quarterly data cleaning"""
    print("\n" + "="*60)
    print("TEST: Clean Quarterly Data")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    # Create sample data
    df = create_sample_quarterly_data()
    
    print(f"Input data: {len(df)} records")
    
    # Clean the data
    df_clean = cleaner.clean_quarterly_data(df)
    
    print(f"Output data: {len(df_clean)} records")
    print(f"Stocks: {df_clean['symbol'].nunique()}")
    
    # Check for required columns
    has_symbol = 'symbol' in df_clean.columns
    has_date = 'quarter_date' in df_clean.columns
    
    success = has_symbol and has_date and not df_clean.empty
    
    print(f"\n{'✓' if success else '✗'} Cleaning successful")
    
    if success:
        print("\nCleaned data sample:")
        print(df_clean.head())
    
    return success


def test_calculate_ttm():
    """Test TTM calculation"""
    print("\n" + "="*60)
    print("TEST: Calculate TTM Metrics")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    # Create and clean sample data
    df = create_sample_quarterly_data()
    df_clean = cleaner.clean_quarterly_data(df)
    
    print(f"Input: {len(df_clean)} quarterly records")
    
    # Calculate TTM
    df_ttm = cleaner.calculate_ttm_metrics(df_clean)
    
    # Check if TTM columns were added
    ttm_cols = [col for col in df_ttm.columns if '_ttm' in col]
    
    print(f"\nTTM columns created: {len(ttm_cols)}")
    for col in ttm_cols:
        print(f"  - {col}")
    
    # Check if TTM values are calculated (should have NaN for first 3 quarters)
    if 'revenue_ttm' in df_ttm.columns:
        print("\nRevenue TTM sample (TCS):")
        tcs_data = df_ttm[df_ttm['symbol'] == 'TCS'][['quarter_date', 'revenue', 'revenue_ttm']].head(8)
        print(tcs_data)
    
    success = len(ttm_cols) > 0
    print(f"\n{'✓' if success else '✗'} TTM calculation successful")
    
    return success


def test_add_derived_metrics():
    """Test adding derived metrics"""
    print("\n" + "="*60)
    print("TEST: Add Derived Metrics")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    # Create sample data
    df_quarterly = create_sample_quarterly_data()
    df_quarterly = cleaner.clean_quarterly_data(df_quarterly)
    df_quarterly = cleaner.calculate_ttm_metrics(df_quarterly)
    
    df_latest = create_sample_latest_data()
    
    print(f"Input quarterly: {len(df_quarterly)} records")
    print(f"Input latest: {len(df_latest)} records")
    
    # Add derived metrics
    df_derived = cleaner.add_derived_metrics(df_quarterly, df_latest)
    
    # Check for growth columns
    growth_cols = [col for col in df_derived.columns if 'growth' in col]
    
    print(f"\nGrowth columns created: {len(growth_cols)}")
    for col in growth_cols[:5]:  # Show first 5
        print(f"  - {col}")
    
    # Check for other derived metrics
    other_metrics = ['profit_margin', 'interest_coverage']
    found_metrics = [m for m in other_metrics if m in df_derived.columns]
    
    print(f"\nOther derived metrics: {len(found_metrics)}")
    for metric in found_metrics:
        print(f"  - {metric}")
    
    success = len(growth_cols) > 0 or len(found_metrics) > 0
    print(f"\n{'✓' if success else '✗'} Derived metrics added successfully")
    
    return success


def test_prepare_for_quality_scoring():
    """Test preparation for quality scoring"""
    print("\n" + "="*60)
    print("TEST: Prepare for Quality Scoring")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    # Create full pipeline
    df_quarterly = create_sample_quarterly_data()
    df_quarterly = cleaner.clean_quarterly_data(df_quarterly)
    df_quarterly = cleaner.calculate_ttm_metrics(df_quarterly)
    df_latest = create_sample_latest_data()
    df_derived = cleaner.add_derived_metrics(df_quarterly, df_latest)
    
    print(f"Input: {len(df_derived)} quarterly records for {df_derived['symbol'].nunique()} stocks")
    
    # Prepare for quality scoring
    df_quality = cleaner.prepare_for_quality_scoring(df_derived)
    
    print(f"Output: {len(df_quality)} records (one per stock)")
    
    # Should have one row per stock
    expected_stocks = df_derived['symbol'].nunique()
    actual_stocks = len(df_quality)
    
    success = expected_stocks == actual_stocks
    
    print(f"\n{'✓' if success else '✗'} Quality scoring data prepared")
    
    if success and not df_quality.empty:
        print("\nSample quality data:")
        print(df_quality[['symbol', 'quarter_date', 'revenue_ttm', 'net_profit_ttm']].head())
    
    return success


def test_full_pipeline():
    """Test the complete cleaning pipeline"""
    print("\n" + "="*60)
    print("TEST: Full Cleaning Pipeline")
    print("="*60)
    
    cleaner = FinancialDataCleaner()
    
    # Create sample data
    df_quarterly = create_sample_quarterly_data()
    df_latest = create_sample_latest_data()
    
    print("Step 1: Clean quarterly data")
    df_clean = cleaner.clean_quarterly_data(df_quarterly)
    
    print("\nStep 2: Calculate TTM metrics")
    df_ttm = cleaner.calculate_ttm_metrics(df_clean)
    
    print("\nStep 3: Add derived metrics")
    df_derived = cleaner.add_derived_metrics(df_ttm, df_latest)
    
    print("\nStep 4: Prepare for quality scoring")
    df_quality = cleaner.prepare_for_quality_scoring(df_derived)
    
    print("\n" + "="*40)
    print("PIPELINE RESULTS")
    print("="*40)
    
    print(f"Stocks processed: {df_quality['symbol'].nunique()}")
    print(f"Columns in final dataset: {len(df_quality.columns)}")
    
    print("\nAvailable metrics:")
    metrics = [col for col in df_quality.columns if not col.startswith('quarter')]
    for metric in sorted(metrics)[:15]:  # Show first 15
        print(f"  - {metric}")
    
    success = not df_quality.empty and len(df_quality) > 0
    
    print(f"\n{'✓' if success else '✗'} Full pipeline successful")
    
    return success


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("FINANCIAL DATA CLEANER TESTS")
    print("="*60)
    
    tests = [
        ("Parse Quarter Dates", test_parse_quarter_dates),
        ("Clean Quarterly Data", test_clean_quarterly_data),
        ("Calculate TTM", test_calculate_ttm),
        ("Add Derived Metrics", test_add_derived_metrics),
        ("Prepare Quality Scoring", test_prepare_for_quality_scoring),
        ("Full Pipeline", test_full_pipeline),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ Test '{test_name}' failed with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    total = len(results)
    passed = sum(1 for _, result in results if result)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
