"""
Financial Metrics Data Fetcher
Downloads quarterly financial data from screener.in for quality momentum strategy

Data fetched:
- Revenue (TTM - Trailing Twelve Months)
- Net Profit (TTM)
- Total Debt
- Total Equity
- Operating Margin
- Cash Flow (optional)
- Book Value (optional)
"""

import pandas as pd
import requests
from bs4 import BeautifulSoup
import time
import os
from datetime import datetime
import json
from universe_config import get_universe

class FinancialDataFetcher:
    def __init__(self, universe='nifty200', data_dir="data/financials"):
        """
        Initialize the financial data fetcher
        
        Args:
            universe: Name of the universe to fetch data for (e.g., 'nifty200', 'nifty150midcap')
            data_dir: Directory to store financial data files
        """
        self.universe_config = get_universe(universe)
        self.universe_name = universe
        self.data_dir = data_dir
        self.symbols = self.universe_config.get_symbols()
        
        # Create directory structure
        os.makedirs(os.path.join(self.data_dir, 'raw'), exist_ok=True)
        os.makedirs(os.path.join(self.data_dir, 'clean'), exist_ok=True)
        os.makedirs(os.path.join(self.data_dir, 'quarterly'), exist_ok=True)
        
        # Session for persistent connections
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
        print(f"Initialized financial data fetcher for {self.universe_config.name}")
        print(f"  Total symbols: {len(self.symbols)}")
        
    def _get_screener_url(self, symbol):
        """
        Generate screener.in URL for a symbol
        
        Args:
            symbol: Stock symbol without .NS suffix (e.g., 'TCS', 'RELIANCE')
            
        Returns:
            URL string
        """
        # Remove any exchange suffix if present
        clean_symbol = symbol.replace('.NS', '').replace('.BSE', '')
        return f"https://www.screener.in/company/{clean_symbol}/consolidated/"
    
    def _fetch_stock_financials(self, symbol):
        """
        Fetch financial data for a single stock from screener.in
        
        Args:
            symbol: Stock symbol (e.g., 'TCS')
            
        Returns:
            Dictionary with financial metrics or None if failed
        """
        try:
            url = self._get_screener_url(symbol)
            print(f"Fetching {symbol} from {url}")
            
            # Add delay to avoid rate limiting
            time.sleep(2)
            
            response = self.session.get(url, timeout=30)
            
            if response.status_code != 200:
                print(f"  Failed to fetch {symbol}: HTTP {response.status_code}")
                return None
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract financial metrics
            financials = {
                'symbol': symbol,
                'fetch_date': datetime.now().strftime('%Y-%m-%d'),
                'url': url
            }
            
            # Method 1: Try to extract from the top section (latest values)
            financials.update(self._extract_top_metrics(soup))
            
            # Method 2: Extract quarterly data from tables
            quarterly_data = self._extract_quarterly_data(soup)
            
            return {
                'latest': financials,
                'quarterly': quarterly_data
            }
            
        except Exception as e:
            print(f"  Error fetching {symbol}: {str(e)}")
            return None
    
    def _extract_top_metrics(self, soup):
        """
        Extract latest financial metrics from top section of screener.in page
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary with metrics
        """
        metrics = {}
        
        try:
            # Find the top ratios section
            top_ratios = soup.find('ul', {'id': 'top-ratios'})
            
            if top_ratios:
                for li in top_ratios.find_all('li', class_='flex flex-space-between'):
                    name_elem = li.find('span', class_='name')
                    value_elem = li.find('span', class_='number')
                    
                    if name_elem and value_elem:
                        name = name_elem.get_text(strip=True)
                        value = value_elem.get_text(strip=True)
                        
                        # Map screener.in names to our standard names
                        metric_mapping = {
                            'Market Cap': 'market_cap',
                            'Current Price': 'current_price',
                            'High / Low': 'high_low',
                            'Stock P/E': 'pe_ratio',
                            'Book Value': 'book_value',
                            'Dividend Yield': 'dividend_yield',
                            'ROCE': 'roce',
                            'ROE': 'roe',
                            'Face Value': 'face_value',
                            'Debt to Equity': 'debt_to_equity'
                        }
                        
                        if name in metric_mapping:
                            metrics[metric_mapping[name]] = self._parse_value(value)
        
        except Exception as e:
            print(f"  Error extracting top metrics: {str(e)}")
        
        return metrics
    
    def _extract_quarterly_data(self, soup):
        """
        Extract quarterly financial data from tables
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            List of dictionaries with quarterly data
        """
        quarterly_data = []
        
        try:
            # Find the quarterly section (section with id='quarters')
            quarterly_section = soup.find('section', id='quarters')
            
            if quarterly_section:
                table = quarterly_section.find('table')
                if table:
                    quarterly_data = self._parse_quarterly_table(table)
                    
            if not quarterly_data:
                # Fallback: Try to find table with 'Quarters' in previous heading
                tables = soup.find_all('table')
                for table in tables:
                    header = table.find_previous('h2')
                    if header and 'Quarters' in header.get_text():
                        quarterly_data = self._parse_quarterly_table(table)
                        break
        
        except Exception as e:
            print(f"  Error extracting quarterly data: {str(e)}")
        
        return quarterly_data
    
    def _parse_quarterly_table(self, table):
        """
        Parse a quarterly financial data table
        
        Args:
            table: BeautifulSoup table element
            
        Returns:
            List of dictionaries with quarterly metrics
        """
        data = []
        
        try:
            # Get headers (quarters)
            headers = []
            header_row = table.find('tr')
            if header_row:
                for th in header_row.find_all('th'):
                    headers.append(th.get_text(strip=True))
            
            # Remove empty first header if present
            if headers and not headers[0]:
                headers = headers[1:]
            
            if not headers:
                return data
            
            # Get rows
            rows = table.find_all('tr')[1:]  # Skip header row
            
            # Create a dictionary for each quarter
            num_quarters = len(headers)
            quarterly_records = [{'quarter': headers[i]} for i in range(num_quarters)]
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) < 2:
                    continue
                
                metric_name = cells[0].get_text(strip=True)
                
                # Map metric names to our standard format
                metric_mapping = {
                    'Sales': 'revenue',
                    'Sales+': 'revenue',
                    'Revenue': 'revenue',
                    'Expenses': 'expenses',
                    'Expenses+': 'expenses',
                    'Operating Profit': 'operating_profit',
                    'OPM %': 'operating_margin',
                    'Other Income': 'other_income',
                    'Other Income+': 'other_income',
                    'Interest': 'interest',
                    'Depreciation': 'depreciation',
                    'Profit before tax': 'profit_before_tax',
                    'Tax %': 'tax_rate',
                    'Net Profit': 'net_profit',
                    'Net Profit+': 'net_profit',
                    'EPS in Rs': 'eps'
                }
                
                if metric_name in metric_mapping:
                    std_name = metric_mapping[metric_name]
                    
                    # Parse values for each quarter
                    for i in range(min(num_quarters, len(cells) - 1)):
                        if i < len(quarterly_records):
                            value = self._parse_value(cells[i + 1].get_text(strip=True))
                            quarterly_records[i][std_name] = value
            
            data = quarterly_records
        
        except Exception as e:
            print(f"  Error parsing quarterly table: {str(e)}")
        
        return data
    
    def _parse_value(self, value_str):
        """
        Parse numeric values from strings
        Handles formats like: "1,234", "45.67%", "Rs 100", "-", etc.
        
        Args:
            value_str: String value
            
        Returns:
            Float value or None
        """
        try:
            # Remove common characters
            cleaned = value_str.replace(',', '').replace('Rs', '').replace('%', '').strip()
            
            # Handle special cases
            if cleaned in ['-', '', 'N/A', 'NA']:
                return None
            
            # Convert to float
            return float(cleaned)
        
        except:
            return None
    
    def fetch_all_financials(self):
        """
        Fetch financial data for all stocks in the universe
        
        Returns:
            Dictionary with latest and quarterly data
        """
        print(f"\n{'='*60}")
        print(f"Fetching financial data for {len(self.symbols)} stocks")
        print(f"{'='*60}\n")
        
        all_latest = []
        all_quarterly = []
        failed_symbols = []
        
        for i, symbol_ns in enumerate(self.symbols, 1):
            symbol = symbol_ns.replace('.NS', '')
            print(f"\n[{i}/{len(self.symbols)}] Processing {symbol}...")
            
            data = self._fetch_stock_financials(symbol)
            
            if data:
                if 'latest' in data and data['latest']:
                    all_latest.append(data['latest'])
                
                if 'quarterly' in data and data['quarterly']:
                    for quarter_data in data['quarterly']:
                        quarter_data['symbol'] = symbol
                        all_quarterly.append(quarter_data)
                
                print(f"  ✓ Successfully fetched {symbol}")
            else:
                failed_symbols.append(symbol)
                print(f"  ✗ Failed to fetch {symbol}")
        
        # Convert to DataFrames
        df_latest = pd.DataFrame(all_latest) if all_latest else pd.DataFrame()
        df_quarterly = pd.DataFrame(all_quarterly) if all_quarterly else pd.DataFrame()
        
        # Save raw data
        self._save_raw_data(df_latest, df_quarterly)
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"SUMMARY")
        print(f"{'='*60}")
        print(f"Successful: {len(all_latest)}/{len(self.symbols)} stocks")
        print(f"Failed: {len(failed_symbols)} stocks")
        if failed_symbols:
            print(f"Failed symbols: {', '.join(failed_symbols)}")
        print(f"Quarterly records: {len(all_quarterly)}")
        
        return {
            'latest': df_latest,
            'quarterly': df_quarterly,
            'failed': failed_symbols
        }
    
    def _save_raw_data(self, df_latest, df_quarterly):
        """
        Save raw financial data to CSV files
        
        Args:
            df_latest: DataFrame with latest metrics
            df_quarterly: DataFrame with quarterly data
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save latest data
        if not df_latest.empty:
            latest_path = os.path.join(
                self.data_dir, 
                'raw', 
                f'{self.universe_name}_latest_{timestamp}.csv'
            )
            df_latest.to_csv(latest_path, index=False)
            print(f"\n✓ Saved latest data to: {latest_path}")
        
        # Save quarterly data
        if not df_quarterly.empty:
            quarterly_path = os.path.join(
                self.data_dir,
                'raw',
                f'{self.universe_name}_quarterly_{timestamp}.csv'
            )
            df_quarterly.to_csv(quarterly_path, index=False)
            print(f"✓ Saved quarterly data to: {quarterly_path}")


if __name__ == "__main__":
    # Example usage
    fetcher = FinancialDataFetcher(universe='nifty200')
    result = fetcher.fetch_all_financials()
    
    print("\n" + "="*60)
    print("SAMPLE DATA")
    print("="*60)
    
    if not result['latest'].empty:
        print("\nLatest Metrics (first 5 stocks):")
        print(result['latest'].head())
    
    if not result['quarterly'].empty:
        print("\nQuarterly Data (first 5 records):")
        print(result['quarterly'].head())
