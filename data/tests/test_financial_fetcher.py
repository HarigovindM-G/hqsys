"""
Test Financial Data Fetcher
Tests the financial data fetching functionality
"""

import sys
import os

# Add parent directory to path so we can import data modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from financial_data_fetcher import FinancialDataFetcher

def test_fetch_single_stock():
    """Test fetching data for a single well-known stock"""
    print("\n" + "="*60)
    print("TEST: Fetch Single Stock (TCS)")
    print("="*60)
    
    fetcher = FinancialDataFetcher(universe='nifty200')
    
    # Test TCS
    data = fetcher._fetch_stock_financials('TCS')
    
    if data:
        print("\n✓ Successfully fetched TCS data")
        print("\nLatest Metrics:")
        if 'latest' in data:
            for key, value in data['latest'].items():
                print(f"  {key}: {value}")
        
        print("\nQuarterly Data:")
        if 'quarterly' in data and data['quarterly']:
            print(f"  Number of quarters: {len(data['quarterly'])}")
            if data['quarterly']:
                print(f"  Sample quarter: {data['quarterly'][0]}")
        
        return True
    else:
        print("\n✗ Failed to fetch TCS data")
        return False


def test_url_generation():
    """Test URL generation for different symbols"""
    print("\n" + "="*60)
    print("TEST: URL Generation")
    print("="*60)
    
    fetcher = FinancialDataFetcher(universe='nifty200')
    
    test_symbols = ['TCS', 'RELIANCE', 'INFY', 'HDFCBANK']
    
    for symbol in test_symbols:
        url = fetcher._get_screener_url(symbol)
        print(f"{symbol}: {url}")
    
    return True


def test_value_parsing():
    """Test value parsing from different formats"""
    print("\n" + "="*60)
    print("TEST: Value Parsing")
    print("="*60)
    
    fetcher = FinancialDataFetcher(universe='nifty200')
    
    test_cases = [
        ("1,234", 1234),
        ("45.67%", 45.67),
        ("Rs 100", 100),
        ("-", None),
        ("12,345.67", 12345.67),
        ("NA", None),
    ]
    
    all_passed = True
    for input_val, expected in test_cases:
        result = fetcher._parse_value(input_val)
        passed = result == expected
        status = "✓" if passed else "✗"
        print(f"{status} '{input_val}' -> {result} (expected {expected})")
        if not passed:
            all_passed = False
    
    return all_passed


def test_small_batch():
    """Test fetching data for a small batch of stocks"""
    print("\n" + "="*60)
    print("TEST: Small Batch Fetch (5 stocks)")
    print("="*60)
    
    # Create a temporary fetcher with limited symbols
    fetcher = FinancialDataFetcher(universe='nifty200')
    
    # Temporarily override with just 5 stocks
    test_symbols = ['TCS.NS', 'INFY.NS', 'WIPRO.NS', 'RELIANCE.NS', 'HDFCBANK.NS']
    fetcher.symbols = test_symbols
    
    result = fetcher.fetch_all_financials()
    
    print(f"\nResults:")
    print(f"  Latest data: {len(result['latest'])} stocks")
    print(f"  Quarterly data: {len(result['quarterly'])} records")
    print(f"  Failed: {len(result['failed'])} stocks")
    
    if not result['latest'].empty:
        print("\nSample latest data:")
        print(result['latest'].head())
    
    if not result['quarterly'].empty:
        print("\nSample quarterly data:")
        print(result['quarterly'].head())
    
    # Check if we got data for most stocks
    success_rate = len(result['latest']) / len(test_symbols)
    print(f"\nSuccess rate: {success_rate*100:.1f}%")
    
    return success_rate >= 0.6  # At least 60% should succeed


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("FINANCIAL DATA FETCHER TESTS")
    print("="*60)
    
    tests = [
        ("URL Generation", test_url_generation),
        ("Value Parsing", test_value_parsing),
        ("Single Stock Fetch", test_fetch_single_stock),
        ("Small Batch Fetch", test_small_batch),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ Test '{test_name}' failed with exception: {e}")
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
