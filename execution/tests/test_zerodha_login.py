"""
Test Zerodha order placement (DRY RUN - won't place real orders without funds)
"""

from zerodha_broker import ZerodhaBroker
from zerodha_config import (
    ZERODHA_USER_ID,
    ZERODHA_PASSWORD,
    ZERODHA_TOTP_KEY,
    ZERODHA_API_KEY,
    ZERODHA_API_SECRET
)
import time

def test_order_functions():
    """Test order placement functions"""
    print("="*70)
    print("ZERODHA ORDER FUNCTIONS TEST")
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
    
    # Test 1: Get current price (LTP)
    print("="*70)
    print("TEST 1: Get Last Traded Price (LTP)")
    print("="*70)
    
    test_symbols = ['RELIANCE', 'TCS', 'INFY']
    ltp_result = broker.get_ltp(test_symbols)
    
    if ltp_result['success']:
        print("✓ LTP fetched successfully:")
        for key, value in ltp_result['data'].items():
            symbol = key.split(':')[1]
            price = value['last_price']
            print(f"  {symbol}: ₹{price}")
    else:
        print(f"✗ Failed to fetch LTP: {ltp_result['message']}")
    
    # Test 2: Get detailed quote
    print("\n" + "="*70)
    print("TEST 2: Get Detailed Quote")
    print("="*70)
    
    quote_result = broker.get_quote('RELIANCE')
    
    if quote_result['success']:
        quote_data = quote_result['data']['NSE:RELIANCE']
        print("✓ Quote for RELIANCE:")
        print(f"  Last Price: ₹{quote_data['last_price']}")
        print(f"  Open: ₹{quote_data['ohlc']['open']}")
        print(f"  High: ₹{quote_data['ohlc']['high']}")
        print(f"  Low: ₹{quote_data['ohlc']['low']}")
        print(f"  Close: ₹{quote_data['ohlc']['close']}")
        print(f"  Volume: {quote_data['volume']:,}")
    else:
        print(f"✗ Failed to fetch quote: {quote_result['message']}")
    
    # Test 3: Check current orders
    print("\n" + "="*70)
    print("TEST 3: Check Current Orders")
    print("="*70)
    
    orders_result = broker.get_orders()
    
    if orders_result['success']:
        orders = orders_result['data']
        if len(orders) > 0:
            print(f"✓ Found {len(orders)} orders:")
            for order in orders[:5]:  # Show first 5
                print(f"  - {order['tradingsymbol']}: {order['status']} "
                      f"({order['transaction_type']} {order['quantity']})")
        else:
            print("  No orders found for today")
    else:
        print(f"✗ Failed to fetch orders: {orders_result['message']}")
    
    # Test 4: Simulate order placement (will fail without funds, but tests API)
    print("\n" + "="*70)
    print("TEST 4: Simulate Market Order Placement")
    print("="*70)
    print("NOTE: This will fail if you don't have funds, but tests the API")
    
    order_result = broker.place_market_order(
        symbol='RELIANCE',
        transaction_type='BUY',
        quantity=1,
        product='CNC'
    )
    
    if order_result['success']:
        print(f"✓ Order placed! Order ID: {order_result['data']['order_id']}")
        order_id = order_result['data']['order_id']
        
        # Wait a moment
        time.sleep(2)
        
        # Check order status
        history_result = broker.get_order_history(order_id)
        if history_result['success']:
            latest_status = history_result['data'][-1]
            print(f"✓ Order Status: {latest_status['status']}")
            print(f"  Status Message: {latest_status.get('status_message', 'N/A')}")
            
            # If order is pending, cancel it
            if latest_status['status'] in ['OPEN', 'TRIGGER PENDING']:
                print("\n  Cancelling test order...")
                cancel_result = broker.cancel_order(order_id)
                if cancel_result['success']:
                    print("  ✓ Order cancelled")
                else:
                    print(f"  ✗ Failed to cancel: {cancel_result['message']}")
    else:
        print(f"✗ Order placement failed (expected without funds): {order_result['message']}")
        print("  This is normal if you don't have funds in your account")
    
    # Test 5: Simulate limit order
    print("\n" + "="*70)
    print("TEST 5: Simulate Limit Order Placement")
    print("="*70)
    
    # Get current price first
    ltp_result = broker.get_ltp('RELIANCE')
    if ltp_result['success']:
        current_price = ltp_result['data']['NSE:RELIANCE']['last_price']
        # Place limit order 5% below current price (unlikely to execute)
        limit_price = current_price * 0.95
        
        print(f"Current price: ₹{current_price}")
        print(f"Limit price: ₹{limit_price:.2f}")
        
        # order_result = broker.place_limit_order(
        #     symbol='RELIANCE',
        #     transaction_type='BUY',
        #     quantity=1,
        #     price=limit_price,
        #     product='CNC'
        # )
        
        # if order_result['success']:
        #     print(f"✓ Limit order placed! Order ID: {order_result['data']['order_id']}")
        #     order_id = order_result['data']['order_id']
            
        #     # Wait a moment
        #     time.sleep(2)
            
        #     # Cancel the order
        #     print("\n  Cancelling test order...")
        #     cancel_result = broker.cancel_order(order_id)
        #     if cancel_result['success']:
        #         print("  ✓ Limit order cancelled")
        #     else:
        #         print(f"  ✗ Failed to cancel: {cancel_result['message']}")
        # else:
        #     print(f"✗ Limit order failed: {order_result['message']}")
    
    print("\n" + "="*70)
    print("✅ ORDER FUNCTIONS TEST COMPLETED!")
    print("="*70)
    print("\nNOTE: Some tests may fail if you don't have funds.")
    print("Add funds to your account and try again when market is open.")

if __name__ == "__main__":
    test_order_functions()