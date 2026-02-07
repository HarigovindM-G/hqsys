"""
Simple NIFTY Midcap 150 Ticker List Scraper
Gets just the ticker symbols as a Python list
"""

import requests
import time

def get_nifty150midcap_tickers():
    """
    Scrape NIFTY Midcap 150 ticker symbols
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
    print("Fetching NIFTY Midcap 150 tickers...")
    session.get('https://www.nseindia.com', timeout=10)
    time.sleep(2)
    
    # API endpoint for Nifty Midcap 150
    url = 'https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%20MIDCAP%20150'
    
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
    nifty150midcap_tickers = get_nifty150midcap_tickers()
    
    if nifty150midcap_tickers:
        # Print the list in a format you can copy-paste
        print("\n" + "="*60)
        print("Copy this list to nifty150midcap_tickers_list.py:")
        print("="*60)
        print(f"nifty150midcap_tickers = {nifty150midcap_tickers}")
        print("="*60)
        
        # Save to text file too
        with open('nifty150midcap_tickers.txt', 'w') as f:
            for ticker in nifty150midcap_tickers:
                f.write(f"{ticker}\n")
        
        print(f"\n✓ Also saved to nifty150midcap_tickers.txt")
