"""
Test order executor with dry run mode
"""

import sys
sys.path.append('..')

import pandas as pd
from zerodha_broker import ZerodhaBroker
from order_executor import OrderExecutor
from zerodha_config import (
    ZERODHA_USER_ID,
    ZERODHA_PASSWORD,
    ZERODHA_TOTP_KEY,
    ZERODHA_API_KEY,
    ZERODHA_API_SECRET
)

def test_order_executor():
    """Test order executor in dry run mode"""
    print("="*70)
    print("ORDER EXECUTOR TEST (DRY RUN)")
    print("="*70)
    
    # Login
    print("\n🔐 Logging in...")
    broker = ZerodhaBroker()
    result = broker.login(
        user_id=ZERODHA_USER_ID,
        password=ZERODHA_PASSWORD,
        totp_key=ZERODHA_TOTP_KEY,
        api_key=ZERODHA_API_KEY,
        api_secret=ZERODHA_API_SECRET
    )
    
    if not result['success']:
        print(f"❌ Login failed: {result['message']}")
        return
    
    print("✅ Login successful!\n")
    
    # Create executor in DRY RUN mode
    executor = OrderExecutor(broker, dry_run=True)
    
    # Simulate target portfolio from momentum strategy
    # Let's say strategy wants these 10 stocks with equal weight
    target_positions = pd.DataFrame({
        'Symbol': ['RELIANCE', 'TCS', 'INFY', 'ICICIBANK', 'HDFCBANK',
                   'AXISBANK', 'KOTAKBANK', 'SBIN', 'BHARTIARTL', 'ITC'],
        'signal': [0.1] * 10  # 10% each = 100% total
    })
    
    print("Target Portfolio:")
    print(target_positions)
    print()
    
    # Test 1: Full rebalancing with capital allocation
    print("\n" + "="*70)
    print("TEST 1: Full Rebalancing (Capital-Based)")
    print("="*70)
    
    total_capital = 100000  # ₹1 lakh
    
    results = executor.rebalance_portfolio(
        target_positions=target_positions,
        total_capital=total_capital,
        order_type="MARKET",
        product="CNC"
    )
    
    # Test 2: Simple equal-shares approach
    print("\n\n" + "="*70)
    print("TEST 2: Simple Equal-Shares Rebalancing")
    print("="*70)
    
    target_symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK']
    shares_per_position = 5  # 5 shares of each
    
    current_holdings = executor.get_current_holdings()
    
    orders = executor.calculate_orders_simple(
        target_symbols=target_symbols,
        current_holdings=current_holdings,
        shares_per_position=shares_per_position
    )
    
    results = executor.execute_orders(orders, order_type="MARKET", product="CNC")
    
    print("\n" + "="*70)
    print("✅ ORDER EXECUTOR TEST COMPLETE!")
    print("="*70)
    print("\n💡 This was a DRY RUN - no real orders were placed")
    print("   Set dry_run=False when ready for live trading")

if __name__ == "__main__":
    test_order_executor()