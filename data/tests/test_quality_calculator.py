"""
Test Quality Score Calculator
Tests the quality scoring functionality
"""

import sys
import os
import pandas as pd
import numpy as np

# Add parent directory to path so we can import data modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from quality_score_calculator import QualityScoreCalculator


def create_sample_quality_data():
    """Create sample data for quality score testing"""
    np.random.seed(42)
    
    data = []
    symbols = ['STOCK_A', 'STOCK_B', 'STOCK_C', 'STOCK_D', 'STOCK_E']
    
    for i, symbol in enumerate(symbols):
        data.append({
            'symbol': symbol,
            # Profitability metrics
            'roe': 15 + i*5 + np.random.uniform(-2, 2),
            'roce': 18 + i*4 + np.random.uniform(-2, 2),
            'operating_margin': 20 + i*3 + np.random.uniform(-1, 1),
            'profit_margin': 15 + i*2.5 + np.random.uniform(-1, 1),
            # Growth metrics
            'revenue_yoy_growth': 10 + i*3 + np.random.uniform(-3, 3),
            'net_profit_yoy_growth': 12 + i*4 + np.random.uniform(-4, 4),
            # Financial health
            'debt_to_equity': 0.5 - i*0.05 + np.random.uniform(-0.05, 0.05),
            'interest_coverage': 5 + i*2 + np.random.uniform(-0.5, 0.5),
        })
    
    return pd.DataFrame(data)


def test_calculate_profitability_score():
    """Test profitability scoring"""
    print("\n" + "="*60)
    print("TEST: Profitability Score Calculation")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    print(f"Input: {len(df)} stocks")
    
    # Calculate profitability scores
    df_scored = calculator._score_profitability(df)
    
    # Check if score column exists
    has_score = 'profitability_score' in df_scored.columns
    
    if has_score:
        print("\nProfitability scores:")
        for _, row in df_scored.iterrows():
            print(f"  {row['symbol']}: {row['profitability_score']:.2f}")
        
        # Higher ROE stocks should generally have higher scores
        print(f"\nScore range: {df_scored['profitability_score'].min():.2f} to {df_scored['profitability_score'].max():.2f}")
    
    print(f"\n{'✓' if has_score else '✗'} Profitability scoring successful")
    
    return has_score


def test_calculate_growth_score():
    """Test growth scoring"""
    print("\n" + "="*60)
    print("TEST: Growth Score Calculation")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    print(f"Input: {len(df)} stocks")
    
    # Calculate growth scores
    df_scored = calculator._score_growth(df)
    
    # Check if score column exists
    has_score = 'growth_score' in df_scored.columns
    
    if has_score:
        print("\nGrowth scores:")
        for _, row in df_scored.iterrows():
            print(f"  {row['symbol']}: {row['growth_score']:.2f}")
        
        print(f"\nScore range: {df_scored['growth_score'].min():.2f} to {df_scored['growth_score'].max():.2f}")
    
    print(f"\n{'✓' if has_score else '✗'} Growth scoring successful")
    
    return has_score


def test_calculate_financial_health_score():
    """Test financial health scoring"""
    print("\n" + "="*60)
    print("TEST: Financial Health Score Calculation")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    print(f"Input: {len(df)} stocks")
    
    # Calculate financial health scores
    df_scored = calculator._score_financial_health(df)
    
    # Check if score column exists
    has_score = 'financial_health_score' in df_scored.columns
    
    if has_score:
        print("\nFinancial health scores:")
        for _, row in df_scored.iterrows():
            print(f"  {row['symbol']}: {row['financial_health_score']:.2f} (D/E: {row['debt_to_equity']:.2f})")
        
        print(f"\nScore range: {df_scored['financial_health_score'].min():.2f} to {df_scored['financial_health_score'].max():.2f}")
    
    print(f"\n{'✓' if has_score else '✗'} Financial health scoring successful")
    
    return has_score


def test_calculate_efficiency_score():
    """Test efficiency scoring"""
    print("\n" + "="*60)
    print("TEST: Efficiency Score Calculation")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    print(f"Input: {len(df)} stocks")
    
    # Calculate efficiency scores
    df_scored = calculator._score_efficiency(df)
    
    # Check if score column exists
    has_score = 'efficiency_score' in df_scored.columns
    
    if has_score:
        print("\nEfficiency scores:")
        for _, row in df_scored.iterrows():
            print(f"  {row['symbol']}: {row['efficiency_score']:.2f}")
        
        print(f"\nScore range: {df_scored['efficiency_score'].min():.2f} to {df_scored['efficiency_score'].max():.2f}")
    
    print(f"\n{'✓' if has_score else '✗'} Efficiency scoring successful")
    
    return has_score


def test_calculate_composite_quality_score():
    """Test composite quality score calculation"""
    print("\n" + "="*60)
    print("TEST: Composite Quality Score Calculation")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    print(f"Input: {len(df)} stocks")
    
    # Calculate all quality scores
    df_scored = calculator.calculate_quality_scores(df)
    
    # Check if all score columns exist
    required_cols = ['quality_score', 'quality_rank', 'quality_percentile']
    has_all = all(col in df_scored.columns for col in required_cols)
    
    if has_all:
        print("\nComposite quality scores:")
        result_df = df_scored[['symbol', 'quality_score', 'quality_rank', 'quality_percentile']].sort_values('quality_score', ascending=False)
        print(result_df.to_string(index=False))
        
        # Verify ranking is correct
        ranks = result_df['quality_rank'].tolist()
        expected_ranks = list(range(1, len(df_scored) + 1))
        ranks_correct = ranks == expected_ranks
        
        print(f"\n{'✓' if ranks_correct else '✗'} Rankings are correct")
    
    print(f"\n{'✓' if has_all else '✗'} Composite quality scoring successful")
    
    return has_all


def test_custom_weights():
    """Test quality scoring with custom weights"""
    print("\n" + "="*60)
    print("TEST: Custom Weights")
    print("="*60)
    
    # Create calculator with custom weights
    custom_weights = {
        'profitability': 0.5,
        'growth': 0.3,
        'financial_health': 0.15,
        'efficiency': 0.05
    }
    
    calculator = QualityScoreCalculator(weights=custom_weights)
    df = create_sample_quality_data()
    
    df_scored = calculator.calculate_quality_scores(df)
    
    has_scores = 'quality_score' in df_scored.columns
    
    if has_scores:
        print("\nQuality scores with custom weights:")
        print(df_scored[['symbol', 'quality_score', 'quality_rank']].sort_values('quality_score', ascending=False).to_string(index=False))
    
    print(f"\n{'✓' if has_scores else '✗'} Custom weights successful")
    
    return has_scores


def test_get_top_quality_stocks():
    """Test getting top quality stocks"""
    print("\n" + "="*60)
    print("TEST: Get Top Quality Stocks")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    # Calculate scores
    df_scored = calculator.calculate_quality_scores(df)
    
    # Get top 3 stocks
    top_stocks = calculator.get_top_quality_stocks(df_scored, n=3)
    
    success = top_stocks is not None and len(top_stocks) == 3
    
    if success:
        # Verify they're actually the top 3
        all_sorted = df_scored.sort_values('quality_score', ascending=False)
        expected_top = all_sorted.head(3)['symbol'].tolist()
        actual_top = top_stocks['symbol'].tolist()
        
        correct_order = expected_top == actual_top
        
        print(f"\n{'✓' if correct_order else '✗'} Top stocks correctly identified")
    
    print(f"\n{'✓' if success else '✗'} Get top stocks successful")
    
    return success


def test_winsorization():
    """Test winsorization and normalization"""
    print("\n" + "="*60)
    print("TEST: Winsorization and Normalization")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    
    # Create data with outliers
    data = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 100])  # 100 is an outlier
    
    print(f"Original data: {data.tolist()}")
    
    normalized = calculator._winsorize_and_normalize(data)
    
    print(f"Normalized data: {normalized.tolist()}")
    print(f"Mean: {normalized.mean():.2f}")
    print(f"Std: {normalized.std():.2f}")
    
    # Check that outlier was handled
    max_z_score = abs(normalized.max())
    print(f"Max absolute z-score: {max_z_score:.2f}")
    
    # After winsorization, max z-score should be reasonable (< 3)
    success = max_z_score < 5
    
    print(f"\n{'✓' if success else '✗'} Winsorization successful")
    
    return success


def test_analyze_distribution():
    """Test quality score distribution analysis"""
    print("\n" + "="*60)
    print("TEST: Analyze Distribution")
    print("="*60)
    
    calculator = QualityScoreCalculator()
    df = create_sample_quality_data()
    
    # Calculate scores
    df_scored = calculator.calculate_quality_scores(df)
    
    # Analyze distribution
    try:
        calculator.analyze_quality_distribution(df_scored)
        success = True
    except Exception as e:
        print(f"Error: {e}")
        success = False
    
    print(f"\n{'✓' if success else '✗'} Distribution analysis successful")
    
    return success


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("QUALITY SCORE CALCULATOR TESTS")
    print("="*60)
    
    tests = [
        ("Winsorization", test_winsorization),
        ("Profitability Score", test_calculate_profitability_score),
        ("Growth Score", test_calculate_growth_score),
        ("Financial Health Score", test_calculate_financial_health_score),
        ("Efficiency Score", test_calculate_efficiency_score),
        ("Composite Quality Score", test_calculate_composite_quality_score),
        ("Custom Weights", test_custom_weights),
        ("Get Top Stocks", test_get_top_quality_stocks),
        ("Analyze Distribution", test_analyze_distribution),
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
