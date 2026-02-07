"""
Quality-Filtered Momentum Strategy

Strategy Logic:
1. Calculate quality scores for all stocks (ROE, Debt, Sales Growth, OPM)
2. Filter: Keep only quality_score > 50 (top 50%)
3. Apply momentum on filtered universe
4. Select top N by momentum
5. Rebalance every N days

Quality Score Calculation:
    quality_score = (
        0.30 × ROE_percentile +
        0.25 × (1 - Debt_percentile) +
        0.25 × Sales_Growth_percentile +
        0.20 × OPM_percentile
    )

Default Parameters (all optimizable):
- quality_threshold: 50 (top 50%)
- momentum_lookback: 20 days
- rebalance_period: 20 days
- top_n: 5 stocks
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta


class QualityMomentumStrategy:
    def __init__(self,
                 quality_threshold=50,
                 momentum_lookback=20,
                 rebalance_period=20,
                 top_n=5,
                 universe='nifty150midcap',
                 verbose=True):
        """
        Initialize Quality-Filtered Momentum Strategy
        
        Args:
            quality_threshold: Minimum quality score (0-100). Default 50 = top 50%
            momentum_lookback: Days for momentum calculation. Default 20
            rebalance_period: Days between rebalances. Default 20
            top_n: Number of stocks to hold. Default 5
            universe: Stock universe. Default 'nifty150midcap'
            verbose: Print progress messages. Default True
        """
        self.quality_threshold = quality_threshold
        self.momentum_lookback = momentum_lookback
        self.rebalance_period = rebalance_period
        self.top_n = top_n
        self.universe = universe
        self.verbose = verbose
        
        if self.verbose:
            print(f"Quality-Filtered Momentum Strategy")
            print(f"  Universe: {universe}")
            print(f"  Quality threshold: {quality_threshold} (top {100-quality_threshold}%)")
            print(f"  Momentum lookback: {momentum_lookback} days")
            print(f"  Rebalance period: {rebalance_period} days")
            print(f"  Top N stocks: {top_n}")
    
    def calculate_quality_scores(self, df_financials):
        """
        Calculate quality scores from financial metrics
        
        Formula:
            quality_score = 0.30*ROE + 0.25*(1-Debt) + 0.25*Sales_Growth + 0.20*OPM
        
        Args:
            df_financials: DataFrame with columns [roe, debt_to_equity, revenue_yoy_growth, operating_margin]
            
        Returns:
            DataFrame with quality_score column (0-100 scale)
        """
        df = df_financials.copy()
        
        # Calculate percentile ranks (0-100)
        df['roe_pct'] = df['roe'].rank(pct=True) * 100
        df['debt_pct'] = df['debt_to_equity'].rank(pct=True) * 100
        df['growth_pct'] = df['revenue_yoy_growth'].rank(pct=True) * 100
        df['opm_pct'] = df['operating_margin'].rank(pct=True) * 100
        
        # Quality score = weighted percentiles
        df['quality_score'] = (
            0.30 * df['roe_pct'] +
            0.25 * (100 - df['debt_pct']) +  # Lower debt is better
            0.25 * df['growth_pct'] +
            0.20 * df['opm_pct']
        )
        
        return df
    
    def filter_by_quality(self, df_quality, threshold=None):
        """
        Filter stocks by quality score
        
        Args:
            df_quality: DataFrame with quality_score column
            threshold: Minimum quality score (uses self.quality_threshold if None)
            
        Returns:
            DataFrame with only quality stocks
        """
        if threshold is None:
            threshold = self.quality_threshold
        
        df_filtered = df_quality[df_quality['quality_score'] >= threshold].copy()
        
        if self.verbose:
            print(f"Quality Filter: {len(df_quality)} → {len(df_filtered)} stocks")
            print(f"  Threshold: {threshold}")
            print(f"  Quality range: {df_filtered['quality_score'].min():.1f} - {df_filtered['quality_score'].max():.1f}")
        
        return df_filtered
    
    def calculate_momentum(self, df_prices, lookback=None):
        """
        Calculate momentum for each stock
        
        Args:
            df_prices: DataFrame with columns [date, Symbol, close]
            lookback: Lookback period in days (uses self.momentum_lookback if None)
            
        Returns:
            DataFrame with momentum column (returns over lookback period)
        """
        if lookback is None:
            lookback = self.momentum_lookback
        
        df = df_prices.copy()
        df = df.sort_values(['Symbol', 'date'])
        
        # Calculate momentum = (current_price / price_N_days_ago) - 1
        df['momentum'] = df.groupby('Symbol')['close'].pct_change(periods=lookback)
        
        # Get latest momentum for each stock
        latest_date = df['date'].max()
        df_latest = df[df['date'] == latest_date][['Symbol', 'momentum', 'close']].copy()
        df_latest = df_latest.dropna()
        
        if self.verbose:
            print(f"Momentum calculated for {len(df_latest)} stocks")
            print(f"  Lookback: {lookback} days")
            print(f"  Latest date: {latest_date}")
        
        return df_latest
    
    def select_top_momentum(self, df_momentum, n=None):
        """
        Select top N stocks by momentum
        
        Args:
            df_momentum: DataFrame with momentum column
            n: Number of stocks to select (uses self.top_n if None)
            
        Returns:
            DataFrame with top N stocks
        """
        if n is None:
            n = self.top_n
        
        df_sorted = df_momentum.sort_values('momentum', ascending=False)
        df_top = df_sorted.head(n).copy()
        
        if self.verbose:
            print(f"Selected top {n} by momentum:")
            for idx, row in df_top.iterrows():
                print(f"  {row['Symbol']}: {row['momentum']:.2%}")
        
        return df_top
    
    def generate_signals(self, df_prices, df_financials, current_date=None):
        """
        Generate trading signals for a specific date
        
        Args:
            df_prices: Price data with columns [date, Symbol, close]
            df_financials: Financial data with columns [symbol, roe, debt_to_equity, revenue_yoy_growth, operating_margin]
            current_date: Date for signal generation (uses latest if None)
            
        Returns:
            DataFrame with selected stocks and signals
        """
        if self.verbose:
            print("\n" + "="*60)
            print("GENERATING SIGNALS")
            print("="*60)
        
        # Step 1: Calculate quality scores
        if self.verbose:
            print("\nStep 1: Calculate Quality Scores")
        df_quality = self.calculate_quality_scores(df_financials)
        
        # Step 2: Filter by quality
        if self.verbose:
            print("\nStep 2: Filter by Quality")
        df_filtered = self.filter_by_quality(df_quality)
        quality_stocks = set(df_filtered['symbol'].str.upper())
        
        # Step 3: Calculate momentum (only for quality stocks)
        if self.verbose:
            print("\nStep 3: Calculate Momentum (Quality Stocks Only)")
        df_prices_filtered = df_prices[df_prices['Symbol'].isin(quality_stocks)].copy()
        df_momentum = self.calculate_momentum(df_prices_filtered)
        
        # Step 4: Select top N by momentum
        if self.verbose:
            print("\nStep 4: Select Top N by Momentum")
        df_selected = self.select_top_momentum(df_momentum)
        
        # Step 5: Create signals
        df_selected['signal'] = 1  # Buy signal
        df_selected['weight'] = 1.0 / len(df_selected)  # Equal weight
        df_selected['date'] = current_date if current_date else df_prices['date'].max()
        
        # Merge quality scores for reference
        # Create mapping with normalized keys (uppercase)
        df_quality_normalized = df_quality.copy()
        df_quality_normalized['symbol_upper'] = df_quality_normalized['symbol'].str.upper()
        quality_map = df_quality_normalized.set_index('symbol_upper')['quality_score'].to_dict()
        df_selected['quality_score'] = df_selected['Symbol'].map(quality_map)
        
        if self.verbose:
            print("\n" + "="*60)
            print(f"PORTFOLIO: {len(df_selected)} stocks selected")
            print("="*60)
        
        return df_selected
    
    def backtest(self, df_prices, df_financials, start_date=None, end_date=None):
        """
        Backtest the strategy
        
        Args:
            df_prices: Price data
            df_financials: Financial data
            start_date: Start date for backtest
            end_date: End date for backtest
            
        Returns:
            Dictionary with backtest results
        """
        print("\n" + "="*60)
        print("BACKTESTING QUALITY-FILTERED MOMENTUM")
        print("="*60)
        
        # Prepare data
        df_prices['date'] = pd.to_datetime(df_prices['date'])
        if start_date:
            df_prices = df_prices[df_prices['date'] >= start_date]
        if end_date:
            df_prices = df_prices[df_prices['date'] <= end_date]
        
        # Get rebalance dates
        dates = sorted(df_prices['date'].unique())
        rebalance_dates = dates[::self.rebalance_period]
        
        print(f"Backtest period: {dates[0]} to {dates[-1]}")
        print(f"Rebalances: {len(rebalance_dates)}")
        
        # Track portfolio over time
        portfolio_history = []
        
        for rebal_date in rebalance_dates:
            print(f"\n--- Rebalance: {rebal_date} ---")
            
            # Generate signals for this date
            df_signals = self.generate_signals(df_prices, df_financials, rebal_date)
            df_signals['rebalance_date'] = rebal_date
            
            portfolio_history.append(df_signals)
        
        # Combine all rebalances
        df_portfolio_history = pd.concat(portfolio_history, ignore_index=True)
        
        return {
            'portfolio_history': df_portfolio_history,
            'rebalance_dates': rebalance_dates,
            'n_rebalances': len(rebalance_dates)
        }
    
    def load_data(self):
        """
        Load price and financial data for the universe
        
        Returns:
            Tuple of (df_prices, df_financials)
        """
        # Load price data
        price_file = f'data/data/clean/{self.universe}_clean.csv'
        if not os.path.exists(price_file):
            raise FileNotFoundError(f"Price data not found: {price_file}")
        
        df_prices = pd.read_csv(price_file)
        df_prices['date'] = pd.to_datetime(df_prices['date'])
        print(f"✓ Loaded price data: {len(df_prices)} rows, {df_prices['Symbol'].nunique()} stocks")
        
        # Load financial data
        financial_file = f'data/financials/clean/{self.universe}_quality_metrics_current.csv'
        if not os.path.exists(financial_file):
            raise FileNotFoundError(f"Financial data not found: {financial_file}")
        
        df_financials = pd.read_csv(financial_file)
        print(f"✓ Loaded financial data: {len(df_financials)} stocks")
        
        return df_prices, df_financials


def example_usage():
    """Example: Run the quality-filtered momentum strategy"""
    
    # Initialize strategy with default parameters
    strategy = QualityMomentumStrategy(
        quality_threshold=50,      # Top 50% by quality
        momentum_lookback=20,      # 20-day momentum
        rebalance_period=20,       # Rebalance every 20 days
        top_n=5,                   # Hold 5 stocks
        universe='nifty150midcap'
    )
    
    # Load data
    df_prices, df_financials = strategy.load_data()
    
    # Generate current signals
    df_signals = strategy.generate_signals(df_prices, df_financials)
    
    print("\n" + "="*60)
    print("CURRENT PORTFOLIO")
    print("="*60)
    print(df_signals[['Symbol', 'momentum', 'quality_score', 'weight']])
    
    return df_signals


def run_backtest_example():
    """Example: Backtest the strategy"""
    
    strategy = QualityMomentumStrategy(
        quality_threshold=50,
        momentum_lookback=20,
        rebalance_period=20,
        top_n=5,
        universe='nifty150midcap'
    )
    
    # Load data
    df_prices, df_financials = strategy.load_data()
    
    # Run backtest
    results = strategy.backtest(df_prices, df_financials)
    
    print("\n" + "="*60)
    print("BACKTEST RESULTS")
    print("="*60)
    print(f"Total rebalances: {results['n_rebalances']}")
    print(f"\nPortfolio history shape: {results['portfolio_history'].shape}")
    
    # Show sample rebalances
    print("\nSample rebalances:")
    for date in results['rebalance_dates'][:3]:
        rebal_portfolio = results['portfolio_history'][
            results['portfolio_history']['rebalance_date'] == date
        ]
        print(f"\n{date}:")
        print(rebal_portfolio[['Symbol', 'momentum', 'quality_score']].to_string(index=False))
    
    return results


if __name__ == '__main__':
    print("QUALITY-FILTERED MOMENTUM STRATEGY")
    print("="*60)
    print()
    
    # Run example
    try:
        example_usage()
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nPlease run the data pipelines first:")
        print("  1. python data/universal_pipeline.py --universe nifty150midcap")
        print("  2. python data/financial_incremental_updater.py --universe nifty150midcap --force")
