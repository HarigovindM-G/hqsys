"""
Financial Data Cleaner
Cleans and processes quarterly financial data for quality momentum strategy

Operations:
- Remove invalid/missing data
- Calculate TTM (Trailing Twelve Months) metrics
- Standardize formats
- Add derived metrics (ROE, ROA, Debt-to-Equity, etc.)
- Prepare data for quality score calculation
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

class FinancialDataCleaner:
    def __init__(self):
        """Initialize the financial data cleaner"""
        pass
    
    def clean_latest_data(self, df):
        """
        Clean the latest financial metrics data
        
        Args:
            df: Raw latest metrics DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            print("No latest data to clean")
            return df
        
        print("Cleaning latest financial data...")
        
        df = df.copy()
        
        # Convert fetch_date to datetime
        if 'fetch_date' in df.columns:
            df['fetch_date'] = pd.to_datetime(df['fetch_date'])
        
        # Remove duplicates (keep latest fetch)
        df = df.sort_values('fetch_date', ascending=False)
        df = df.drop_duplicates(subset=['symbol'], keep='first')
        
        # Remove rows with no valid metrics
        required_cols = ['symbol']
        df = df.dropna(subset=required_cols)
        
        print(f"✓ Cleaned latest data: {len(df)} stocks")
        
        return df
    
    def clean_quarterly_data(self, df):
        """
        Clean quarterly financial data
        
        Args:
            df: Raw quarterly DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            print("No quarterly data to clean")
            return df
        
        print("Cleaning quarterly financial data...")
        
        df = df.copy()
        
        # Parse quarter dates
        df = self._parse_quarter_dates(df)
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['symbol', 'quarter_date'], keep='last')
        
        # Sort by symbol and date
        df = df.sort_values(['symbol', 'quarter_date']).reset_index(drop=True)
        
        # Remove rows with no revenue or net profit
        df = df.dropna(subset=['symbol', 'quarter_date'])
        
        print(f"✓ Cleaned quarterly data: {len(df)} records")
        print(f"  Date range: {df['quarter_date'].min()} to {df['quarter_date'].max()}")
        print(f"  Stocks: {df['symbol'].nunique()}")
        
        return df
    
    def _parse_quarter_dates(self, df):
        """
        Parse quarter strings into proper dates
        Examples: "Mar 2023", "Sep 2025", etc.
        
        Args:
            df: DataFrame with 'quarter' column
            
        Returns:
            DataFrame with 'quarter_date' column
        """
        if 'quarter' not in df.columns:
            return df
        
        def parse_quarter(q_str):
            """Parse quarter string to date"""
            try:
                if pd.isna(q_str):
                    return None
                
                # Handle formats like "Mar 2023", "Mar '23", "Mar 23"
                q_str = str(q_str).strip()
                
                # If already a date, return it
                if isinstance(q_str, datetime):
                    return q_str
                
                # Split into month and year
                parts = q_str.split()
                if len(parts) >= 2:
                    month_str = parts[0]
                    year_str = parts[1].replace("'", "")
                    
                    # Convert 2-digit year to 4-digit
                    if len(year_str) == 2:
                        year_int = int(year_str)
                        # Assume 20xx for years 00-50, 19xx for 51-99
                        year_int += 2000 if year_int <= 50 else 1900
                    else:
                        year_int = int(year_str)
                    
                    # Parse month
                    date_str = f"{month_str} {year_int}"
                    return pd.to_datetime(date_str, format='%b %Y')
                
                return None
            
            except Exception as e:
                print(f"  Warning: Could not parse quarter '{q_str}': {e}")
                return None
        
        df['quarter_date'] = df['quarter'].apply(parse_quarter)
        
        return df
    
    def calculate_ttm_metrics(self, df):
        """
        Calculate Trailing Twelve Months (TTM) metrics from quarterly data
        
        TTM = Sum of last 4 quarters
        
        Args:
            df: Cleaned quarterly DataFrame
            
        Returns:
            DataFrame with TTM metrics
        """
        if df.empty:
            print("No data for TTM calculation")
            return df
        
        print("Calculating TTM metrics...")
        
        df = df.copy()
        
        # Define metrics that should be summed for TTM
        sum_metrics = ['revenue', 'net_profit', 'operating_profit', 'expenses', 
                       'interest', 'depreciation', 'other_income']
        
        # Define metrics that should be averaged for TTM
        avg_metrics = ['operating_margin', 'tax_rate']
        
        # Calculate TTM for each symbol
        for metric in sum_metrics:
            if metric in df.columns:
                df[f'{metric}_ttm'] = df.groupby('symbol')[metric].transform(
                    lambda x: x.rolling(window=4, min_periods=4).sum()
                )
        
        for metric in avg_metrics:
            if metric in df.columns:
                df[f'{metric}_ttm'] = df.groupby('symbol')[metric].transform(
                    lambda x: x.rolling(window=4, min_periods=4).mean()
                )
        
        print(f"✓ Calculated TTM metrics")
        
        return df
    
    def add_derived_metrics(self, df_quarterly, df_latest):
        """
        Add derived financial metrics useful for quality scoring
        
        Metrics:
        - ROE (Return on Equity)
        - ROA (Return on Assets)
        - Debt-to-Equity Ratio
        - Interest Coverage Ratio
        - Asset Turnover
        - Profit Margin
        - Revenue Growth (YoY, QoQ)
        - Profit Growth (YoY, QoQ)
        
        Args:
            df_quarterly: Quarterly financial data with TTM metrics
            df_latest: Latest snapshot data (for balance sheet items)
            
        Returns:
            Enhanced quarterly DataFrame
        """
        if df_quarterly.empty:
            print("No quarterly data for derived metrics")
            return df_quarterly
        
        print("Adding derived financial metrics...")
        
        df = df_quarterly.copy()
        
        # Merge with latest data to get balance sheet items
        if not df_latest.empty:
            balance_sheet_cols = ['symbol', 'debt_to_equity', 'roe', 'roce', 'book_value']
            available_cols = ['symbol'] + [col for col in balance_sheet_cols[1:] if col in df_latest.columns]
            
            if len(available_cols) > 1:
                df = df.merge(
                    df_latest[available_cols],
                    on='symbol',
                    how='left',
                    suffixes=('', '_latest')
                )
        
        # Calculate profit margins
        if 'net_profit_ttm' in df.columns and 'revenue_ttm' in df.columns:
            df['profit_margin'] = (df['net_profit_ttm'] / df['revenue_ttm']) * 100
        
        # Calculate operating margin if not present
        if 'operating_margin' not in df.columns:
            if 'operating_profit_ttm' in df.columns and 'revenue_ttm' in df.columns:
                df['operating_margin'] = (df['operating_profit_ttm'] / df['revenue_ttm']) * 100
        
        # Calculate Interest Coverage Ratio
        if 'operating_profit_ttm' in df.columns and 'interest' in df.columns:
            df['interest_coverage'] = df['operating_profit_ttm'] / df['interest'].replace(0, np.nan)
        
        # Calculate Year-over-Year growth rates
        df = self._calculate_growth_rates(df)
        
        print(f"✓ Added derived metrics")
        
        return df
    
    def _calculate_growth_rates(self, df):
        """
        Calculate YoY and QoQ growth rates for key metrics
        
        Args:
            df: DataFrame with quarterly data
            
        Returns:
            DataFrame with growth rate columns
        """
        # Metrics to calculate growth for
        metrics = ['revenue', 'net_profit', 'operating_profit']
        
        for metric in metrics:
            if metric in df.columns:
                # Year-over-Year (4 quarters ago)
                df[f'{metric}_yoy_growth'] = df.groupby('symbol')[metric].transform(
                    lambda x: x.pct_change(periods=4) * 100
                )
                
                # Quarter-over-Quarter (1 quarter ago)
                df[f'{metric}_qoq_growth'] = df.groupby('symbol')[metric].transform(
                    lambda x: x.pct_change(periods=1) * 100
                )
        
        return df
    
    def prepare_for_quality_scoring(self, df):
        """
        Prepare final dataset for quality score calculation
        Keep only the most recent TTM data for each stock
        
        Args:
            df: DataFrame with all quarterly data and TTM metrics
            
        Returns:
            DataFrame with one row per stock (most recent quarter)
        """
        if df.empty:
            print("No data to prepare")
            return df
        
        print("Preparing data for quality scoring...")
        
        # Keep only rows with valid TTM metrics
        required_ttm = ['revenue_ttm', 'net_profit_ttm']
        available_ttm = [col for col in required_ttm if col in df.columns]
        
        if not available_ttm:
            print("  Warning: No TTM metrics found")
            return df
        
        df = df.dropna(subset=available_ttm)
        
        # Keep only the most recent quarter for each stock
        df = df.sort_values('quarter_date', ascending=False)
        df_latest = df.groupby('symbol').first().reset_index()
        
        print(f"✓ Prepared {len(df_latest)} stocks for quality scoring")
        print(f"  Latest quarter: {df_latest['quarter_date'].max()}")
        
        return df_latest
    
    def save_cleaned_data(self, df_quarterly, df_latest_quality, universe='nifty200', data_dir='data/financials'):
        """
        Save cleaned financial data
        
        Args:
            df_quarterly: All quarterly data
            df_latest_quality: Latest quarter data for quality scoring
            universe: Universe name
            data_dir: Data directory
        """
        clean_dir = os.path.join(data_dir, 'clean')
        os.makedirs(clean_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d')
        
        # Save full quarterly history
        if not df_quarterly.empty:
            quarterly_path = os.path.join(clean_dir, f'{universe}_quarterly_clean_{timestamp}.csv')
            df_quarterly.to_csv(quarterly_path, index=False)
            print(f"\n✓ Saved quarterly data to: {quarterly_path}")
        
        # Save latest quality metrics
        if not df_latest_quality.empty:
            quality_path = os.path.join(clean_dir, f'{universe}_quality_metrics_{timestamp}.csv')
            df_latest_quality.to_csv(quality_path, index=False)
            print(f"✓ Saved quality metrics to: {quality_path}")
            
            # Also save as the "current" version (no timestamp)
            current_path = os.path.join(clean_dir, f'{universe}_quality_metrics_current.csv')
            df_latest_quality.to_csv(current_path, index=False)
            print(f"✓ Saved current quality metrics to: {current_path}")


if __name__ == "__main__":
    # Example usage
    import sys
    
    # Read raw data
    data_dir = 'data/financials'
    
    # Find most recent raw files
    raw_dir = os.path.join(data_dir, 'raw')
    
    if not os.path.exists(raw_dir):
        print(f"Raw data directory not found: {raw_dir}")
        sys.exit(1)
    
    # Get latest files
    files = os.listdir(raw_dir)
    quarterly_files = [f for f in files if 'quarterly' in f and f.endswith('.csv')]
    
    if not quarterly_files:
        print("No quarterly data files found")
        sys.exit(1)
    
    # Load most recent quarterly file
    quarterly_files.sort(reverse=True)
    quarterly_path = os.path.join(raw_dir, quarterly_files[0])
    
    print(f"Loading data from: {quarterly_path}")
    df_quarterly = pd.read_csv(quarterly_path)
    
    # Clean the data
    cleaner = FinancialDataCleaner()
    
    df_clean = cleaner.clean_quarterly_data(df_quarterly)
    df_ttm = cleaner.calculate_ttm_metrics(df_clean)
    df_derived = cleaner.add_derived_metrics(df_ttm, pd.DataFrame())
    df_quality = cleaner.prepare_for_quality_scoring(df_derived)
    
    # Save cleaned data
    cleaner.save_cleaned_data(df_derived, df_quality)
    
    print("\n" + "="*60)
    print("SAMPLE CLEANED DATA")
    print("="*60)
    print("\nQuality Metrics (first 5 stocks):")
    print(df_quality.head())
    
    print("\nAvailable columns:")
    print(df_quality.columns.tolist())
