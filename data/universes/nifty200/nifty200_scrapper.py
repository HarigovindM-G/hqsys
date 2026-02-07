"""
Simple NIFTY 200 Ticker List Scraper
Gets just the ticker symbols as a Python list
"""

import requests
import time

def get_nifty200_tickers():
    """
    Scrape NIFTY 200 ticker symbols
    Returns a list of ticker symbols
    """
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': '*/*',
        'Referer': 'https://www.nseindia.com/'
    }
    
    session = requests.Session()
    session.headers.update(headers)
    
    # Get cookies
    print("Fetching NIFTY 200 tickers...")
    session.get('https://www.nseindia.com', timeout=10)
    time.sleep(2)
    
    # API endpoint
    url = 'https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%20200'
    
    try:
        response = session.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        # Extract just the symbols
        tickers = [stock['symbol'] for stock in data['data']]
        
        print(f"Successfully fetched {len(tickers)} tickers!")
        return tickers
        
    except Exception as e:
        print(f"Error: {e}")
        return None


if __name__ == "__main__":
    # Get the ticker list
    nifty200_tickers = get_nifty200_tickers()
    
    if nifty200_tickers:
        # Print the list
        print("\nNIFTY 200 Tickers:")
        print(nifty200_tickers)
        
        # Print count
        print(f"\nTotal: {len(nifty200_tickers)} tickers")
        
        # Save to a text file (one ticker per line)
        with open('nifty200_tickers.txt', 'w') as f:
            for ticker in nifty200_tickers:
                f.write(f"{ticker}\n")
        print("\n✓ Saved to nifty200_tickers.txt")
        
        # Also save as Python list format
        with open('nifty200_tickers_list.py', 'w') as f:
            f.write("# NIFTY 200 Ticker Symbols\n")
            f.write("nifty200_tickers = ")
            f.write(str(nifty200_tickers))
        print("✓ Saved to nifty200_tickers_list.py")