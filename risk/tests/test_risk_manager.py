"""
Test risk management layer
"""

import pandas as pd
import numpy as np
from risk_manager import RiskManager

if __name__ == "__main__":
    print("="*70)
    print("RISK MANAGER TEST")
    print("="*70)
    
    # Create risk manager
    risk_mgr = RiskManager(
        max_position_size=0.15,
        max_total_exposure=0.95,
        max_positions=10,
        max_drawdown_threshold=0.15
    )
    
    print("\nRisk Manager Configuration:")
    print("-"*70)
    status = risk_mgr.get_status()
    for key, value in status.items():
        print(f"  {key}: {value}")
    
    # Test Case 1: Normal signals
    print("\n" + "="*70)
    print("TEST 1: Normal Signals (should pass)")
    print("="*70)
    
    signals = pd.DataFrame({
        'Symbol': ['RELIANCE', 'TCS', 'INFY', 'ICICIBANK', 'HDFCBANK'],
        'signal': [0.10, 0.10, 0.10, 0.10, 0.10]
    })
    
    approved, report = risk_mgr.check_signals(signals, 1000000, 1000000)
    print(f"\nOriginal signals: {len(signals)}")
    print(f"Approved signals: {len(approved)}")
    print(f"Total exposure: {approved['signal'].sum()*100:.1f}%")
    print(f"\nRisk Report:")
    for key, value in report.items():
        print(f"  {key}: {value}")
    
    # Test Case 2: Too many positions
    print("\n" + "="*70)
    print("TEST 2: Too Many Positions (should cap at 10)")
    print("="*70)
    
    signals = pd.DataFrame({
        'Symbol': [f'STOCK{i}' for i in range(15)],
        'signal': [0.08] * 15
    })
    
    approved, report = risk_mgr.check_signals(signals, 1000000, 1000000)
    print(f"\nOriginal signals: {len(signals)}")
    print(f"Approved signals: {len(approved)}")
    print(f"Total exposure: {approved['signal'].sum()*100:.1f}%")
    print(f"\nWarnings: {report['warnings']}")
    
    # Test Case 3: Oversized positions
    print("\n" + "="*70)
    print("TEST 3: Oversized Positions (should cap at 15%)")
    print("="*70)
    
    signals = pd.DataFrame({
        'Symbol': ['RELIANCE', 'TCS', 'INFY'],
        'signal': [0.25, 0.20, 0.18]  # All above 15% limit
    })
    
    approved, report = risk_mgr.check_signals(signals, 1000000, 1000000)
    print(f"\nOriginal signals:")
    print(signals)
    print(f"\nApproved signals:")
    print(approved[['Symbol', 'signal']])
    print(f"\nWarnings: {report['warnings']}")
    
    # Test Case 4: Excessive total exposure
    print("\n" + "="*70)
    print("TEST 4: Excessive Exposure (should scale down to 95%)")
    print("="*70)
    
    signals = pd.DataFrame({
        'Symbol': ['RELIANCE', 'TCS', 'INFY', 'ICICIBANK', 'HDFCBANK',
                   'AXISBANK', 'KOTAKBANK', 'SBIN', 'BHARTIARTL', 'ITC'],
        'signal': [0.12] * 10  # Total = 120%, should scale to 95%
    })
    
    approved, report = risk_mgr.check_signals(signals, 1000000, 1000000)
    print(f"\nOriginal total exposure: {signals['signal'].sum()*100:.1f}%")
    print(f"Approved total exposure: {approved['signal'].sum()*100:.1f}%")
    print(f"\nWarnings: {report['warnings']}")
    
    # Test Case 5: Drawdown halt
    print("\n" + "="*70)
    print("TEST 5: Drawdown Halt (should halt trading)")
    print("="*70)
    
    signals = pd.DataFrame({
        'Symbol': ['RELIANCE', 'TCS'],
        'signal': [0.10, 0.10]
    })
    
    # Simulate 20% drawdown (peak was 1M, now at 800K)
    approved, report = risk_mgr.check_signals(signals, 800000, 1000000)
    print(f"\nCurrent drawdown: {risk_mgr.current_drawdown*100:.1f}%")
    print(f"Trading halted: {risk_mgr.trading_halted}")
    print(f"Approved signals: {len(approved)}")
    print(f"Violations: {report['violations']}")
    
    print("\n" + "="*70)
    print("✅ RISK MANAGER TESTS COMPLETE")
    print("="*70)