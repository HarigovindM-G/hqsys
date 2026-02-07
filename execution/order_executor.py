"""
Order Executor
Converts target portfolio positions into actual Zerodha orders
"""

import pandas as pd
import logging
from typing import Dict, List
from zerodha_broker import ZerodhaBroker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OrderExecutor:
    """
    Executes orders to match target portfolio with current holdings
    """
    
    def __init__(self, broker: ZerodhaBroker, dry_run=False):
        """
        Initialize order executor
        
        Args:
            broker: Connected ZerodhaBroker instance
            dry_run: If True, don't place real orders (paper trading)
        """
        self.broker = broker
        self.dry_run = dry_run
        
        if dry_run:
            logger.info("🧪 DRY RUN MODE - No real orders will be placed")
    
    def get_current_holdings(self):
        """
        Get current holdings from Zerodha
        
        Returns:
            dict: {symbol: quantity}
        """
        result = self.broker.get_holdings()
        
        if not result['success']:
            logger.error(f"Failed to fetch holdings: {result['message']}")
            return {}
        
        holdings = {}
        for holding in result['data']:
            symbol = holding['tradingsymbol']
            quantity = holding['quantity']
            holdings[symbol] = quantity
        
        return holdings
    
    def calculate_orders(self, target_positions, current_holdings, total_capital):
        """
        Calculate what orders need to be placed
        
        Args:
            target_positions: DataFrame with Symbol and signal (from portfolio/risk layer)
            current_holdings: dict {symbol: current_quantity}
            total_capital: Total portfolio value in rupees
            
        Returns:
            List of order dictionaries
        """
        orders = []
        
        # Convert target positions to quantities
        # Assume we'll fetch prices separately or use market orders
        logger.info("\n" + "="*70)
        logger.info("CALCULATING REQUIRED ORDERS")
        logger.info("="*70)
        logger.info(f"Total Capital: ₹{total_capital:,.2f}")
        logger.info(f"Current Holdings: {len(current_holdings)} positions")
        logger.info(f"Target Positions: {len(target_positions)} positions")
        
        # Step 1: Sell positions not in target
        logger.info("\nStep 1: Identifying positions to SELL")
        for symbol, current_qty in current_holdings.items():
            if symbol not in target_positions['Symbol'].values:
                # Need to sell this position
                orders.append({
                    'symbol': symbol,
                    'action': 'SELL',
                    'quantity': current_qty,
                    'reason': 'Not in target portfolio'
                })
                logger.info(f"  → SELL {current_qty} {symbol} (not in target)")
        
        if len([o for o in orders if o['action'] == 'SELL']) == 0:
            logger.info("  No positions to sell")
        
        # Step 2: Buy new positions or adjust existing ones
        logger.info("\nStep 2: Identifying positions to BUY")
        
        # We need to convert target signals to actual quantities
        # For simplicity, we'll calculate based on latest available prices
        # In production, you'd fetch live prices or use limit orders
        
        for _, row in target_positions.iterrows():
            symbol = row['Symbol']
            target_allocation = row['signal']  # e.g., 0.1 = 10% of capital
            
            target_value = total_capital * target_allocation
            
            # Get approximate price (you can improve this with live data)
            # For now, we'll estimate based on a rough price
            # In practice, you should fetch the latest price or use your data
            
            # Placeholder: assume ₹1000 per share (you should fetch real price)
            # TODO: Integrate with your data or use broker.get_ltp() if you have subscription
            estimated_price = 1500  # This should be fetched from your data
            
            target_quantity = int(target_value / estimated_price)
            current_quantity = current_holdings.get(symbol, 0)
            
            quantity_diff = target_quantity - current_quantity
            
            if quantity_diff > 0:
                # Need to buy more
                orders.append({
                    'symbol': symbol,
                    'action': 'BUY',
                    'quantity': quantity_diff,
                    'reason': f'Target: {target_quantity}, Current: {current_quantity}'
                })
                logger.info(f"  → BUY {quantity_diff} {symbol} (target allocation: {target_allocation*100:.1f}%)")
            elif quantity_diff < 0:
                # Need to sell some
                orders.append({
                    'symbol': symbol,
                    'action': 'SELL',
                    'quantity': abs(quantity_diff),
                    'reason': f'Reduce position (target: {target_quantity}, current: {current_quantity})'
                })
                logger.info(f"  → SELL {abs(quantity_diff)} {symbol} (reducing position)")
            else:
                logger.info(f"  ✓ {symbol} already at target ({current_quantity} shares)")
        
        if len([o for o in orders if o['action'] == 'BUY']) == 0:
            logger.info("  No positions to buy")
        
        logger.info(f"\nTotal orders to execute: {len(orders)}")
        
        return orders
    
    def calculate_orders_simple(self, target_symbols, current_holdings, shares_per_position):
        """
        Simplified order calculation - equal shares per position
        Useful when you don't have live prices
        
        Args:
            target_symbols: List of symbols to hold
            current_holdings: dict {symbol: current_quantity}
            shares_per_position: Number of shares for each position
            
        Returns:
            List of order dictionaries
        """
        orders = []
        
        logger.info("\n" + "="*70)
        logger.info("CALCULATING ORDERS (SIMPLE MODE - EQUAL SHARES)")
        logger.info("="*70)
        logger.info(f"Target: {shares_per_position} shares per position")
        logger.info(f"Target symbols: {len(target_symbols)}")
        
        # Sell positions not in target
        for symbol, qty in current_holdings.items():
            if symbol not in target_symbols:
                orders.append({
                    'symbol': symbol,
                    'action': 'SELL',
                    'quantity': qty,
                    'reason': 'Not in target'
                })
                logger.info(f"  → SELL {qty} {symbol}")
        
        # Buy or adjust target positions
        for symbol in target_symbols:
            current_qty = current_holdings.get(symbol, 0)
            diff = shares_per_position - current_qty
            
            if diff > 0:
                orders.append({
                    'symbol': symbol,
                    'action': 'BUY',
                    'quantity': diff,
                    'reason': f'Target: {shares_per_position}, Current: {current_qty}'
                })
                logger.info(f"  → BUY {diff} {symbol}")
            elif diff < 0:
                orders.append({
                    'symbol': symbol,
                    'action': 'SELL',
                    'quantity': abs(diff),
                    'reason': 'Reduce position'
                })
                logger.info(f"  → SELL {abs(diff)} {symbol}")
        
        logger.info(f"\nTotal orders: {len(orders)}")
        return orders
    
    def execute_orders(self, orders, order_type="MARKET", product="CNC"):
        """
        Execute the calculated orders
        
        Args:
            orders: List of order dictionaries from calculate_orders()
            order_type: "MARKET" or "LIMIT"
            product: "CNC" (delivery), "MIS" (intraday), "NRML"
            
        Returns:
            dict: Execution results
        """
        logger.info("\n" + "="*70)
        logger.info("EXECUTING ORDERS")
        logger.info("="*70)
        
        if self.dry_run:
            logger.info("🧪 DRY RUN MODE - Simulating order execution")
        
        results = {
            'successful': [],
            'failed': [],
            'total': len(orders)
        }
        
        if len(orders) == 0:
            logger.info("No orders to execute")
            return results
        
        for i, order in enumerate(orders, 1):
            symbol = order['symbol']
            action = order['action']
            quantity = order['quantity']
            
            logger.info(f"\n[{i}/{len(orders)}] {action} {quantity} {symbol}")
            logger.info(f"  Reason: {order['reason']}")
            
            if self.dry_run:
                logger.info(f"  🧪 DRY RUN - Would place {order_type} order")
                results['successful'].append({
                    'order': order,
                    'order_id': f'DRY_RUN_{i}',
                    'status': 'SIMULATED'
                })
                continue
            
            # Place real order
            if order_type == "MARKET":
                result = self.broker.place_market_order(
                    symbol=symbol,
                    transaction_type=action,
                    quantity=quantity,
                    product=product
                )
            else:
                # TODO: Add limit order support
                logger.warning("  Limit orders not yet implemented, using market order")
                result = self.broker.place_market_order(
                    symbol=symbol,
                    transaction_type=action,
                    quantity=quantity,
                    product=product
                )
            
            if result['success']:
                order_id = result['data']['order_id']
                logger.info(f"  ✓ Order placed successfully. Order ID: {order_id}")
                results['successful'].append({
                    'order': order,
                    'order_id': order_id,
                    'status': 'PLACED'
                })
            else:
                logger.error(f"  ✗ Order failed: {result['message']}")
                results['failed'].append({
                    'order': order,
                    'error': result['message']
                })
        
        # Summary
        logger.info("\n" + "="*70)
        logger.info("EXECUTION SUMMARY")
        logger.info("="*70)
        logger.info(f"Total orders: {results['total']}")
        logger.info(f"Successful: {len(results['successful'])}")
        logger.info(f"Failed: {len(results['failed'])}")
        
        if len(results['failed']) > 0:
            logger.info("\nFailed orders:")
            for failed in results['failed']:
                logger.info(f"  - {failed['order']['action']} {failed['order']['quantity']} "
                          f"{failed['order']['symbol']}: {failed['error']}")
        
        return results
    
    def rebalance_portfolio(self, target_positions, total_capital, 
                           order_type="MARKET", product="CNC"):
        """
        Full rebalancing workflow
        
        Args:
            target_positions: DataFrame with Symbol and signal
            total_capital: Total portfolio value
            order_type: "MARKET" or "LIMIT"
            product: "CNC", "MIS", "NRML"
            
        Returns:
            dict: Execution results
        """
        logger.info("\n" + "="*70)
        logger.info("PORTFOLIO REBALANCING")
        logger.info("="*70)
        
        # Get current holdings
        current_holdings = self.get_current_holdings()
        
        # Calculate required orders
        orders = self.calculate_orders(target_positions, current_holdings, total_capital)
        
        # Execute orders
        results = self.execute_orders(orders, order_type=order_type, product=product)
        
        return results