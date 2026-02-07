"""
NIFTY 200 constituents list
This should be updated periodically from NSE website
Last updated: Jan 2026 - All 200 constituents
"""

# Import the complete ticker list
from nifty200_tickers_list import nifty200_tickers

# Convert tickers to Yahoo Finance format (add .NS suffix)
NIFTY_200_SYMBOLS = [f"{ticker}.NS" for ticker in nifty200_tickers]

def get_nifty200_symbols():
    """
    Returns list of NIFTY 200 stock symbols in Yahoo Finance format
    Format: SYMBOL.NS (NS = National Stock Exchange)
    """
    return NIFTY_200_SYMBOLS

def validate_symbol(symbol):
    """
    Check if a symbol is in NIFTY 200
    """
    return symbol in NIFTY_200_SYMBOLS