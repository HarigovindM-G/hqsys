"""
NIFTY Midcap 150 constituents list
This should be updated periodically from NSE website
Last updated: Jan 2026 - All 150 constituents
"""

# Import the complete ticker list
from nifty150midcap_tickers_list import nifty150midcap_tickers

# Convert tickers to Yahoo Finance format (add .NS suffix)
NIFTY_MIDCAP150_SYMBOLS = [f"{ticker}.NS" for ticker in nifty150midcap_tickers]

def get_nifty150midcap_symbols():
    """
    Returns list of NIFTY Midcap 150 stock symbols in Yahoo Finance format
    Format: SYMBOL.NS (NS = National Stock Exchange)
    """
    return NIFTY_MIDCAP150_SYMBOLS

def validate_symbol(symbol):
    """
    Check if a symbol is in NIFTY Midcap 150
    """
    return symbol in NIFTY_MIDCAP150_SYMBOLS
