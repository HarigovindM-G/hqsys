"""
Quality Momentum Strategy Example

Combines:
1. Quality Score (from financial metrics)
2. Momentum Score (from price data)

Strategy:
- Select top 50 stocks by combined Quality-Momentum score
- Rebalance monthly
- Equal weight or quality-weighted portfolio
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

class QualityMomentumStrategy:
    def __init__(self, 
                 quality_weight=0.5,
                 momentum_weight=0.5,
                 top_n=50,
                 momentum_period=126):  # 6 months
        """
        Initialize Quality Momentum Strategy
        
        Args:
            quality_weight: Weight for quality score (0-1)
            momentum_weight: Weight for momentum score (0-1)
            top_n: Number of stocks to select
            momentum_period: Lookback period for momentum (in days)
        """
        self.quality_weight = quality_weight
        self.momentum_weight = momentum_weight
        self.top_n = top_n
        self.momentum_period = momentum_period
        
        print(f"Quality Momentum Strategy initialized")
        print(f"  Quality weight: {quality_weight}")
        print(f"  Momentum weight: {momentum_weight}")
        print(f"  Top N stocks: {top_n}")
        print(f"  Momentum period: {momentum_period} days")
    
    def load_quality_data(self, universe='nifty200'):
        """
        Load quality scores
        
        Args:
            universe: Stock universe
            
        Returns:
            DataFrame with quality scores
        """
        quality_file = f'data/financials/clean/{universe}_quality_scores_current.csv'
        
        if not os.path.exists(quality_file):
            raise FileNotFoundError(
                f"Quality scores not found: {quality_file}\n"
                f"Please run the financial data pipeline first."
            )
        
        df = pd.read_csv(quality_file)
        print(f"✓ Loaded quality scores for {len(df)} stocks")
        
        return df
    
    def load_price_data(self, universe='nifty200'):
        """
        Load price data
        
        Args:
            universe: Stock universe
            
        Returns:
            DataFrame with OHLCV data
        """
        price_file = f'data/data/clean/{universe}_clean.csv'
        
        if not os.path.exists(price_file):
            raise FileNotFoundError(
                f"Price data not found: {price_file}\n"
                f"Please run the OHLCV data pipeline first."
            )
        
        df = pd.read_csv(price_file)
        df['date'] = pd.to_datetime(df['date'])
        
        print(f"✓ Loaded price data: {len(df)} rows")
        
        return df
    
    def calculate_momentum_scores(self, df_prices, as_of_date=None):
        """
        Calculate momentum scores for all stocks
        
        Args:
            df_prices: DataFrame with price data
            as_of_date: Calculate momentum as of this date (None = latest)
            
        Returns:
            DataFrame with momentum scores
        """
        if as_of_date is None:
            as_of_date = df_prices['date'].max()
        else:
            as_of_date = pd.to_datetime(as_of_date)
        
        print(f"\nCalculating momentum as of {as_of_date}")
        
        # Filter data up to as_of_date
        df = df_prices[df_prices['date'] <= as_of_date].copy()
        
        # Calculate momentum for each stock
        momentum_scores = []
        
        for symbol in df['Symbol'].unique():
            symbol_data = df[df['Symbol'] == symbol].sort_values('date')
            
            if len(symbol_data) < self.momentum_period + 1:
                continue  # Not enough data
            
            # Get latest price
            latest_price = symbol_data.iloc[-1]['close']
            
            # Get price N days ago
            past_price = symbol_data.iloc[-self.momentum_period]['close']
            
            # Calculate return
            momentum_return = (latest_price / past_price - 1) * 100
            
            momentum_scores.append({
                'symbol': symbol,
                'momentum_return': momentum_return,
                'latest_price': latest_price,
                'latest_date': symbol_data.iloc[-1]['date']
            })
        
        df_momentum = pd.DataFrame(momentum_scores)
        
        # Rank and normalize to percentile
        df_momentum['momentum_rank'] = df_momentum['momentum_return'].rank(ascending=False)
        df_momentum['momentum_percentile'] = df_momentum['momentum_return'].rank(pct=True) * 100
        
        print(f"✓ Calculated momentum for {len(df_momentum)} stocks")
        
        return df_momentum
    
    def generate_signals(self, df_quality, df_momentum):
        """
        Generate buy signals based on combined quality-momentum score
        
        Args:
            df_quality: DataFrame with quality scores
            df_momentum: DataFrame with momentum scores
            
        Returns:
            DataFrame with selected stocks and their scores
        """
        print("\nGenerating signals...")
        
        # Merge quality and momentum
        df_combined = df_quality[['symbol', 'quality_score', 'quality_percentile']].merge(
            df_momentum[['symbol', 'momentum_return', 'momentum_percentile']],
            on='symbol',
            how='inner'
        )
        
        print(f"  Combined dataset: {len(df_combined)} stocks")
        
        # Calculate combined score
        df_combined['qm_score'] = (
            df_combined['quality_percentile'] * self.quality_weight +
            df_combined['momentum_percentile'] * self.momentum_weight
        )
        
        # Rank by combined score
        df_combined['qm_rank'] = df_combined['qm_score'].rank(ascending=False)
        
        # Select top N
        df_selected = df_combined.nlargest(self.top_n, 'qm_score').copy()
        
        # Assign equal weights
        df_selected['weight'] = 1.0 / self.top_n
        
        print(f"✓ Selected top {self.top_n} stocks")
        
        return df_selected
    
    def get_portfolio(self, universe='nifty200', as_of_date=None):
        """
        Get current portfolio based on quality and momentum
        
        Args:
            universe: Stock universe
            as_of_date: Portfolio date (None = latest)
            
        Returns:
            DataFrame with portfolio holdings
        """
        print("\n" + "="*60)
        print("QUALITY MOMENTUM PORTFOLIO")
        print("="*60)
        
        # Load data
        df_quality = self.load_quality_data(universe)
        df_prices = self.load_price_data(universe)
        
        # Calculate momentum
        df_momentum = self.calculate_momentum_scores(df_prices, as_of_date)
        
        # Generate signals
        portfolio = self.generate_signals(df_quality, df_momentum)
        
        # Sort by rank
        portfolio = portfolio.sort_values('qm_rank')
        
        return portfolio
    
    def display_portfolio(self, portfolio):
        """
        Display portfolio in a nice format
        
        Args:
            portfolio: DataFrame with portfolio holdings
        """
        print("\n" + "="*60)
        print("PORTFOLIO HOLDINGS")
        print("="*60)
        
        # Display columns
        display_cols = [
            'symbol', 
            'qm_rank', 
            'qm_score',
            'quality_percentile', 
            'momentum_percentile',
            'weight'
        ]
        
        print(portfolio[display_cols].to_string(index=False))
        
        print("\n" + "="*60)
        print("PORTFOLIO STATISTICS")
        print("="*60)
        print(f"Number of holdings: {len(portfolio)}")
        print(f"Avg quality percentile: {portfolio['quality_percentile'].mean():.1f}")
        print(f"Avg momentum percentile: {portfolio['momentum_percentile'].mean():.1f}")
        print(f"Avg combined score: {portfolio['qm_score'].mean():.1f}")
        print(f"Total weight: {portfolio['weight'].sum():.2%}")


def example_usage():
    """Example: Generate a quality momentum portfolio"""
    
    # Initialize strategy
    strategy = QualityMomentumStrategy(
        quality_weight=0.6,      # 60% weight to quality
        momentum_weight=0.4,     # 40% weight to momentum
        top_n=30,                # Select top 30 stocks
        momentum_period=126      # 6-month momentum
    )
    
    # Get current portfolio
    portfolio = strategy.get_portfolio(universe='nifty200')
    
    # Display
    strategy.display_portfolio(portfolio)
    
    # Save portfolio
    output_file = 'portfolio/quality_momentum_portfolio.csv'
    portfolio.to_csv(output_file, index=False)
    print(f"\n✓ Portfolio saved to: {output_file}")
    
    return portfolio


def compare_strategies():
    """Compare different quality-momentum weight combinations"""
    
    print("\n" + "="*60)
    print("COMPARING DIFFERENT QUALITY-MOMENTUM WEIGHTS")
    print("="*60)
    
    weight_combinations = [
        (1.0, 0.0, "Pure Quality"),
        (0.8, 0.2, "Quality-Focused"),
        (0.6, 0.4, "Quality-Tilt"),
        (0.5, 0.5, "Balanced"),
        (0.4, 0.6, "Momentum-Tilt"),
        (0.2, 0.8, "Momentum-Focused"),
        (0.0, 1.0, "Pure Momentum"),
    ]
    
    results = []
    
    for q_weight, m_weight, name in weight_combinations:
        print(f"\n{name} (Q:{q_weight:.0%}, M:{m_weight:.0%})")
        
        strategy = QualityMomentumStrategy(
            quality_weight=q_weight,
            momentum_weight=m_weight,
            top_n=30
        )
        
        portfolio = strategy.get_portfolio(universe='nifty200')
        
        results.append({
            'strategy': name,
            'quality_weight': q_weight,
            'momentum_weight': m_weight,
            'avg_quality_pct': portfolio['quality_percentile'].mean(),
            'avg_momentum_pct': portfolio['momentum_percentile'].mean(),
            'avg_qm_score': portfolio['qm_score'].mean(),
            'num_stocks': len(portfolio)
        })
    
    # Display comparison
    df_results = pd.DataFrame(results)
    
    print("\n" + "="*60)
    print("STRATEGY COMPARISON")
    print("="*60)
    print(df_results.to_string(index=False))


if __name__ == "__main__":
    import sys
    
    # Check if data exists
    if not os.path.exists('data/financials/clean/nifty200_quality_scores_current.csv'):
        print("\n" + "="*60)
        print("ERROR: Financial data not found")
        print("="*60)
        print("\nPlease run the financial data pipeline first:")
        print("  1. python data/financial_data_fetcher.py")
        print("  2. python data/financial_data_cleaner.py")
        print("  3. python data/quality_score_calculator.py")
        print("\nOr use the incremental updater:")
        print("  python data/financial_incremental_updater.py --force")
        sys.exit(1)
    
    # Run example
    print("\n" + "="*60)
    print("QUALITY MOMENTUM STRATEGY EXAMPLE")
    print("="*60)
    
    # Single portfolio
    portfolio = example_usage()
    
    # Uncomment to compare different weight combinations
    # compare_strategies()
