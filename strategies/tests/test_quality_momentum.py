"""
Test Quality-Filtered Momentum Strategy
Tests the quality filtering and momentum selection logic
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from quality_momentum_strategy import QualityMomentumStrategy


def create_sample_financial_data():
    """Create sample financial data for testing"""
    
    symbols = ['STOCK_A', 'STOCK_B', 'STOCK_C', 'STOCK_D', 'STOCK_E', 
               'STOCK_F', 'STOCK_G', 'STOCK_H', 'STOCK_I', 'STOCK_J']
    
    # Create diverse quality profiles
    data = {
        'symbol': symbols,
        'roe': [15, 25, 10, 30, 5, 20, 12, 18, 22, 8],  # Higher is better
        'debt_to_equity': [0.5, 0.2, 1.5, 0.3, 2.0, 0.4, 1.2, 0.6, 0.3, 1.8],  # Lower is better
        'revenue_yoy_growth': [10, 20, 5, 25, 0, 15, 8, 12, 18, 3],  # Higher is better
        'operating_margin': [15, 20, 10, 25, 5, 18, 12, 14, 22, 8],  # Higher is better
    }
    
    return pd.DataFrame(data)


def create_sample_price_data():
    """Create sample price data for testing"""
    
    symbols = ['STOCK_A', 'STOCK_B', 'STOCK_C', 'STOCK_D', 'STOCK_E',
               'STOCK_F', 'STOCK_G', 'STOCK_H', 'STOCK_I', 'STOCK_J']
    
    # Create 60 days of price data
    dates = pd.date_range(end=datetime.now(), periods=60, freq='D')
    
    data = []
    for symbol in symbols:
        # Each stock has different momentum
        base_price = 100
        if symbol == 'STOCK_A':
            prices = base_price * (1 + np.linspace(0, 0.30, 60))  # +30% momentum
        elif symbol == 'STOCK_B':
            prices = base_price * (1 + np.linspace(0, 0.25, 60))  # +25% momentum
        elif symbol == 'STOCK_C':
            prices = base_price * (1 + np.linspace(0, 0.15, 60))  # +15% momentum
        elif symbol == 'STOCK_D':
            prices = base_price * (1 + np.linspace(0, 0.20, 60))  # +20% momentum
        elif symbol == 'STOCK_E':
            prices = base_price * (1 + np.linspace(0, -0.10, 60))  # -10% momentum
        elif symbol == 'STOCK_F':
            prices = base_price * (1 + np.linspace(0, 0.18, 60))  # +18% momentum
        elif symbol == 'STOCK_G':
            prices = base_price * (1 + np.linspace(0, 0.12, 60))  # +12% momentum
        elif symbol == 'STOCK_H':
            prices = base_price * (1 + np.linspace(0, 0.22, 60))  # +22% momentum
        elif symbol == 'STOCK_I':
            prices = base_price * (1 + np.linspace(0, 0.28, 60))  # +28% momentum
        else:  # STOCK_J
            prices = base_price * (1 + np.linspace(0, 0.05, 60))  # +5% momentum
        
        for date, price in zip(dates, prices):
            data.append({
                'date': date,
                'Symbol': symbol,
                'close': price,
                'open': price * 0.99,
                'high': price * 1.01,
                'low': price * 0.98,
                'volume': 100000
            })
    
    return pd.DataFrame(data)


def test_quality_score_calculation():
    """Test quality score calculation"""
    print("\n" + "="*60)
    print("TEST: Quality Score Calculation")
    print("="*60)
    
    strategy = QualityMomentumStrategy()
    df_financials = create_sample_financial_data()
    
    df_quality = strategy.calculate_quality_scores(df_financials)
    
    print("\nQuality Scores:")
    df_display = df_quality[['symbol', 'roe', 'debt_to_equity', 'quality_score']].copy()
    df_display = df_display.sort_values('quality_score', ascending=False)
    print(df_display.to_string(index=False))
    
    # Verify
    assert 'quality_score' in df_quality.columns, "Missing quality_score column"
    assert df_quality['quality_score'].min() >= 0, "Quality score below 0"
    assert df_quality['quality_score'].max() <= 100, "Quality score above 100"
    
    print("\n✓ Quality score calculation successful")
    print(f"  Score range: {df_quality['quality_score'].min():.1f} - {df_quality['quality_score'].max():.1f}")
    
    return df_quality


def test_quality_filter():
    """Test quality filtering"""
    print("\n" + "="*60)
    print("TEST: Quality Filtering")
    print("="*60)
    
    strategy = QualityMomentumStrategy(quality_threshold=50)
    df_financials = create_sample_financial_data()
    
    df_quality = strategy.calculate_quality_scores(df_financials)
    df_filtered = strategy.filter_by_quality(df_quality)
    
    print("\nFiltered stocks:")
    print(df_filtered[['symbol', 'quality_score']].sort_values('quality_score', ascending=False).to_string(index=False))
    
    # Verify
    assert len(df_filtered) <= len(df_quality), "Filtered size incorrect"
    assert df_filtered['quality_score'].min() >= 50, "Quality filter failed"
    
    print(f"\n✓ Quality filter successful: {len(df_quality)} → {len(df_filtered)} stocks")
    
    return df_filtered


def test_momentum_calculation():
    """Test momentum calculation"""
    print("\n" + "="*60)
    print("TEST: Momentum Calculation")
    print("="*60)
    
    strategy = QualityMomentumStrategy(momentum_lookback=20)
    df_prices = create_sample_price_data()
    
    df_momentum = strategy.calculate_momentum(df_prices)
    
    print("\nMomentum scores:")
    df_display = df_momentum[['Symbol', 'momentum']].sort_values('momentum', ascending=False)
    print(df_display.to_string(index=False))
    
    # Verify
    assert 'momentum' in df_momentum.columns, "Missing momentum column"
    assert len(df_momentum) > 0, "No momentum calculated"
    
    print(f"\n✓ Momentum calculation successful")
    print(f"  Stocks: {len(df_momentum)}")
    print(f"  Momentum range: {df_momentum['momentum'].min():.2%} - {df_momentum['momentum'].max():.2%}")
    
    return df_momentum


def test_top_selection():
    """Test top N selection"""
    print("\n" + "="*60)
    print("TEST: Top N Selection")
    print("="*60)
    
    strategy = QualityMomentumStrategy(top_n=5, momentum_lookback=20)
    df_prices = create_sample_price_data()
    
    df_momentum = strategy.calculate_momentum(df_prices)
    df_top = strategy.select_top_momentum(df_momentum, n=5)
    
    # Verify
    assert len(df_top) == 5, f"Expected 5 stocks, got {len(df_top)}"
    
    # Verify sorting (descending momentum)
    momentums = df_top['momentum'].values
    assert all(momentums[i] >= momentums[i+1] for i in range(len(momentums)-1)), "Not sorted by momentum"
    
    print(f"\n✓ Top selection successful: Selected {len(df_top)} stocks")
    
    return df_top


def test_signal_generation():
    """Test full signal generation pipeline"""
    print("\n" + "="*60)
    print("TEST: Signal Generation Pipeline")
    print("="*60)
    
    strategy = QualityMomentumStrategy(
        quality_threshold=50,
        momentum_lookback=20,
        top_n=5
    )
    
    df_prices = create_sample_price_data()
    df_financials = create_sample_financial_data()
    
    df_signals = strategy.generate_signals(df_prices, df_financials)
    
    print("\nGenerated signals:")
    print(df_signals[['Symbol', 'momentum', 'quality_score', 'signal', 'weight']].to_string(index=False))
    
    # Verify
    assert len(df_signals) == 5, f"Expected 5 signals, got {len(df_signals)}"
    assert all(df_signals['signal'] == 1), "Not all signals are buy (1)"
    assert abs(df_signals['weight'].sum() - 1.0) < 0.01, "Weights don't sum to 1"
    assert all(df_signals['quality_score'] >= 50), "Some stocks below quality threshold"
    
    print(f"\n✓ Signal generation successful")
    print(f"  Stocks selected: {len(df_signals)}")
    print(f"  Total weight: {df_signals['weight'].sum():.2f}")
    
    return df_signals


def test_strategy_logic():
    """Test the complete strategy logic"""
    print("\n" + "="*60)
    print("TEST: Complete Strategy Logic")
    print("="*60)
    
    strategy = QualityMomentumStrategy(
        quality_threshold=50,
        momentum_lookback=20,
        top_n=5
    )
    
    df_prices = create_sample_price_data()
    df_financials = create_sample_financial_data()
    
    # Step 1: Quality scores
    df_quality = strategy.calculate_quality_scores(df_financials)
    print(f"Step 1: {len(df_quality)} stocks evaluated for quality")
    
    # Step 2: Filter by quality
    df_filtered = strategy.filter_by_quality(df_quality)
    quality_stocks = set(df_filtered['symbol'].str.upper())
    print(f"Step 2: {len(quality_stocks)} stocks passed quality filter")
    
    # Step 3: Calculate momentum on quality stocks only
    df_prices_filtered = df_prices[df_prices['Symbol'].isin(quality_stocks)]
    df_momentum = strategy.calculate_momentum(df_prices_filtered)
    print(f"Step 3: {len(df_momentum)} stocks with momentum calculated")
    
    # Step 4: Select top by momentum
    df_top = strategy.select_top_momentum(df_momentum, n=5)
    print(f"Step 4: {len(df_top)} stocks selected")
    
    # Verify logic
    assert len(df_top) == 5, "Incorrect number of stocks selected"
    
    # All selected stocks should be high quality (normalize case for comparison)
    selected_stocks = set(df_top['Symbol'].str.lower())
    quality_stocks_lower = set(df_filtered['symbol'].str.lower())
    assert selected_stocks.issubset(quality_stocks_lower), "Selected stock not in quality universe"
    
    # Should be sorted by momentum
    assert df_top.iloc[0]['momentum'] >= df_top.iloc[-1]['momentum'], "Not sorted by momentum"
    
    print("\n✓ Complete strategy logic verified")
    print(f"  Quality universe: {len(quality_stocks)} stocks")
    print(f"  Final selection: {len(df_top)} stocks")
    
    return df_top


if __name__ == '__main__':
    print("="*60)
    print("QUALITY-FILTERED MOMENTUM STRATEGY TESTS")
    print("="*60)
    
    try:
        # Run tests
        test_quality_score_calculation()
        test_quality_filter()
        test_momentum_calculation()
        test_top_selection()
        test_signal_generation()
        test_strategy_logic()
        
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print("✓ PASS: Quality Score Calculation")
        print("✓ PASS: Quality Filtering")
        print("✓ PASS: Momentum Calculation")
        print("✓ PASS: Top N Selection")
        print("✓ PASS: Signal Generation")
        print("✓ PASS: Complete Strategy Logic")
        print("\nTotal: 6/6 tests passed")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
