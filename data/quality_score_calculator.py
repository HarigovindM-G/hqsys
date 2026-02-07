"""
Quality Score Calculator
Calculates quality scores for stocks based on financial metrics

Quality Momentum Strategy combines:
1. Quality Score: Fundamental quality of the business
2. Momentum Score: Price momentum
3. Combined Score: Quality * Momentum

Quality Metrics:
├─ Profitability
│  ├─ ROE (Return on Equity)
│  ├─ ROA (Return on Assets) 
│  ├─ Operating Margin
│  └─ Profit Margin
├─ Growth
│  ├─ Revenue Growth (YoY)
│  ├─ Profit Growth (YoY)
│  └─ Earnings Growth
├─ Financial Health
│  ├─ Debt-to-Equity Ratio
│  ├─ Interest Coverage
│  └─ Current Ratio
└─ Efficiency
   ├─ Asset Turnover
   └─ Operating Efficiency

Each component is normalized and weighted to create a composite quality score.
"""

import pandas as pd
import numpy as np
from scipy import stats

class QualityScoreCalculator:
    def __init__(self, weights=None):
        """
        Initialize quality score calculator
        
        Args:
            weights: Dictionary with weights for each quality component
                    If None, uses default equal weights
        """
        # Default weights (can be customized)
        self.weights = weights or {
            'profitability': 0.35,
            'growth': 0.25,
            'financial_health': 0.25,
            'efficiency': 0.15
        }
        
        # Normalize weights to sum to 1
        total = sum(self.weights.values())
        self.weights = {k: v/total for k, v in self.weights.items()}
        
        print("Quality Score Calculator initialized")
        print(f"Weights: {self.weights}")
    
    def calculate_quality_scores(self, df):
        """
        Calculate quality scores for all stocks in the dataframe
        
        Args:
            df: DataFrame with financial metrics
            
        Returns:
            DataFrame with quality scores added
        """
        print("\nCalculating quality scores...")
        
        df = df.copy()
        
        # Calculate individual component scores
        df = self._score_profitability(df)
        df = self._score_growth(df)
        df = self._score_financial_health(df)
        df = self._score_efficiency(df)
        
        # Calculate composite quality score
        df['quality_score'] = (
            df['profitability_score'] * self.weights['profitability'] +
            df['growth_score'] * self.weights['growth'] +
            df['financial_health_score'] * self.weights['financial_health'] +
            df['efficiency_score'] * self.weights['efficiency']
        )
        
        # Rank stocks by quality score
        df['quality_rank'] = df['quality_score'].rank(ascending=False, method='min')
        df['quality_percentile'] = df['quality_score'].rank(pct=True) * 100
        
        print(f"✓ Calculated quality scores for {len(df)} stocks")
        print(f"  Quality score range: {df['quality_score'].min():.2f} to {df['quality_score'].max():.2f}")
        print(f"  Mean quality score: {df['quality_score'].mean():.2f}")
        
        return df
    
    def _score_profitability(self, df):
        """
        Score profitability metrics
        
        Metrics:
        - ROE (Return on Equity)
        - Operating Margin
        - Profit Margin
        - Net Profit (normalized by market cap)
        
        Args:
            df: DataFrame with financial data
            
        Returns:
            DataFrame with profitability_score column
        """
        metrics = []
        weights = []
        
        # ROE
        if 'roe' in df.columns:
            df['roe_zscore'] = self._winsorize_and_normalize(df['roe'])
            metrics.append('roe_zscore')
            weights.append(0.35)
        
        # Operating Margin
        if 'operating_margin' in df.columns:
            df['operating_margin_zscore'] = self._winsorize_and_normalize(df['operating_margin'])
            metrics.append('operating_margin_zscore')
            weights.append(0.30)
        elif 'operating_margin_ttm' in df.columns:
            df['operating_margin_zscore'] = self._winsorize_and_normalize(df['operating_margin_ttm'])
            metrics.append('operating_margin_zscore')
            weights.append(0.30)
        
        # Profit Margin
        if 'profit_margin' in df.columns:
            df['profit_margin_zscore'] = self._winsorize_and_normalize(df['profit_margin'])
            metrics.append('profit_margin_zscore')
            weights.append(0.35)
        
        # Combine metrics
        if metrics:
            # Normalize weights
            total_weight = sum(weights)
            weights = [w/total_weight for w in weights]
            
            # Calculate weighted average
            df['profitability_score'] = sum(
                df[metric] * weight 
                for metric, weight in zip(metrics, weights)
            )
        else:
            df['profitability_score'] = 0
            print("  Warning: No profitability metrics available")
        
        return df
    
    def _score_growth(self, df):
        """
        Score growth metrics
        
        Metrics:
        - Revenue Growth (YoY)
        - Profit Growth (YoY)
        
        Args:
            df: DataFrame with financial data
            
        Returns:
            DataFrame with growth_score column
        """
        metrics = []
        weights = []
        
        # Revenue Growth YoY
        if 'revenue_yoy_growth' in df.columns:
            df['revenue_growth_zscore'] = self._winsorize_and_normalize(df['revenue_yoy_growth'])
            metrics.append('revenue_growth_zscore')
            weights.append(0.40)
        
        # Profit Growth YoY
        if 'net_profit_yoy_growth' in df.columns:
            df['profit_growth_zscore'] = self._winsorize_and_normalize(df['net_profit_yoy_growth'])
            metrics.append('profit_growth_zscore')
            weights.append(0.60)
        
        # Combine metrics
        if metrics:
            total_weight = sum(weights)
            weights = [w/total_weight for w in weights]
            
            df['growth_score'] = sum(
                df[metric] * weight 
                for metric, weight in zip(metrics, weights)
            )
        else:
            df['growth_score'] = 0
            print("  Warning: No growth metrics available")
        
        return df
    
    def _score_financial_health(self, df):
        """
        Score financial health metrics
        
        Metrics:
        - Debt-to-Equity Ratio (lower is better)
        - Interest Coverage (higher is better)
        
        Args:
            df: DataFrame with financial data
            
        Returns:
            DataFrame with financial_health_score column
        """
        metrics = []
        weights = []
        
        # Debt-to-Equity (invert - lower is better)
        if 'debt_to_equity' in df.columns:
            # Invert the score (higher debt = lower score)
            df['debt_to_equity_inv'] = -df['debt_to_equity']
            df['debt_to_equity_zscore'] = self._winsorize_and_normalize(df['debt_to_equity_inv'])
            metrics.append('debt_to_equity_zscore')
            weights.append(0.50)
        
        # Interest Coverage (higher is better)
        if 'interest_coverage' in df.columns:
            df['interest_coverage_zscore'] = self._winsorize_and_normalize(df['interest_coverage'])
            metrics.append('interest_coverage_zscore')
            weights.append(0.50)
        
        # Combine metrics
        if metrics:
            total_weight = sum(weights)
            weights = [w/total_weight for w in weights]
            
            df['financial_health_score'] = sum(
                df[metric] * weight 
                for metric, weight in zip(metrics, weights)
            )
        else:
            df['financial_health_score'] = 0
            print("  Warning: No financial health metrics available")
        
        return df
    
    def _score_efficiency(self, df):
        """
        Score operational efficiency metrics
        
        Metrics:
        - ROCE (Return on Capital Employed)
        - Operating Margin (already used in profitability, but also indicates efficiency)
        
        Args:
            df: DataFrame with financial data
            
        Returns:
            DataFrame with efficiency_score column
        """
        metrics = []
        weights = []
        
        # ROCE
        if 'roce' in df.columns:
            df['roce_zscore'] = self._winsorize_and_normalize(df['roce'])
            metrics.append('roce_zscore')
            weights.append(1.0)
        
        # Combine metrics
        if metrics:
            total_weight = sum(weights)
            weights = [w/total_weight for w in weights]
            
            df['efficiency_score'] = sum(
                df[metric] * weight 
                for metric, weight in zip(metrics, weights)
            )
        else:
            df['efficiency_score'] = 0
            print("  Warning: No efficiency metrics available")
        
        return df
    
    def _winsorize_and_normalize(self, series, limits=(0.05, 0.05)):
        """
        Winsorize outliers and normalize to z-scores
        
        Winsorization caps extreme values to reduce impact of outliers
        Z-score normalization makes metrics comparable across different scales
        
        Args:
            series: Pandas series
            limits: Tuple of (lower, upper) percentiles to winsorize
            
        Returns:
            Normalized series
        """
        # Remove NaN values
        clean_series = series.dropna()
        
        if len(clean_series) == 0:
            return pd.Series(0, index=series.index)
        
        # Winsorize (cap extreme values)
        winsorized = stats.mstats.winsorize(clean_series, limits=limits)
        
        # Calculate z-scores
        mean = np.mean(winsorized)
        std = np.std(winsorized)
        
        if std == 0:
            # All values are the same
            return pd.Series(0, index=series.index)
        
        # Create z-score series
        z_scores = (series - mean) / std
        
        # Replace NaN with 0 (neutral score)
        z_scores = z_scores.fillna(0)
        
        return z_scores
    
    def get_top_quality_stocks(self, df, n=50):
        """
        Get top N stocks by quality score
        
        Args:
            df: DataFrame with quality scores
            n: Number of top stocks to return
            
        Returns:
            DataFrame with top quality stocks
        """
        if 'quality_score' not in df.columns:
            print("Quality scores not calculated")
            return None
        
        df_sorted = df.sort_values('quality_score', ascending=False)
        top_stocks = df_sorted.head(n)
        
        print(f"\nTop {n} Quality Stocks:")
        print(top_stocks[['symbol', 'quality_score', 'quality_rank']].to_string(index=False))
        
        return top_stocks
    
    def analyze_quality_distribution(self, df):
        """
        Analyze and print quality score distribution
        
        Args:
            df: DataFrame with quality scores
        """
        if 'quality_score' not in df.columns:
            print("Quality scores not calculated")
            return
        
        print("\n" + "="*60)
        print("QUALITY SCORE DISTRIBUTION")
        print("="*60)
        
        print("\nOverall Statistics:")
        print(df['quality_score'].describe())
        
        print("\nComponent Scores:")
        for component in ['profitability', 'growth', 'financial_health', 'efficiency']:
            score_col = f'{component}_score'
            if score_col in df.columns:
                print(f"\n{component.title()}:")
                print(f"  Mean: {df[score_col].mean():.2f}")
                print(f"  Std: {df[score_col].std():.2f}")
                print(f"  Min: {df[score_col].min():.2f}")
                print(f"  Max: {df[score_col].max():.2f}")


if __name__ == "__main__":
    import os
    
    # Load cleaned financial data
    data_dir = 'data/financials/clean'
    current_file = 'nifty200_quality_metrics_current.csv'
    file_path = os.path.join(data_dir, current_file)
    
    if not os.path.exists(file_path):
        print(f"Data file not found: {file_path}")
        print("Please run financial data fetcher and cleaner first")
        exit(1)
    
    # Load data
    print(f"Loading data from: {file_path}")
    df = pd.read_csv(file_path)
    
    # Calculate quality scores
    calculator = QualityScoreCalculator()
    df_scored = calculator.calculate_quality_scores(df)
    
    # Analyze distribution
    calculator.analyze_quality_distribution(df_scored)
    
    # Get top quality stocks
    top_stocks = calculator.get_top_quality_stocks(df_scored, n=20)
    
    # Save scored data
    output_path = os.path.join(data_dir, 'nifty200_quality_scores_current.csv')
    df_scored.to_csv(output_path, index=False)
    print(f"\n✓ Saved quality scores to: {output_path}")
