"""
Strategy Correlation Analysis
Comprehensive correlation testing between strategies
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import pearsonr, spearmanr

class StrategyCorrelationAnalyzer:
    def __init__(self, data):
        """
        Initialize analyzer with cleaned data
        
        Args:
            data: DataFrame with cleaned stock data
        """
        self.data = data
        
    def calculate_strategy_returns(self, signals_df, rebalance_days=20):
        """
        Calculate daily returns for a strategy based on its signals
        
        Args:
            signals_df: Output from strategy.backtest() with columns: date, Symbol, signal
            rebalance_days: How often strategy rebalances
            
        Returns:
            DataFrame with date and daily_return
        """
        # Get all unique dates
        dates = sorted(signals_df['date'].unique())
        
        returns_list = []
        
        for i, date in enumerate(dates):
            # Get signals for this date (portfolio composition)
            day_signals = signals_df[signals_df['date'] == date].copy()
            
            if len(day_signals) == 0:
                continue
            
            # Get positions (stocks with signal > 0)
            positions = day_signals[day_signals['signal'] > 0].copy()
            
            if len(positions) == 0:
                # No positions, return = 0
                returns_list.append({
                    'date': date,
                    'daily_return': 0.0
                })
                continue
            
            # Calculate portfolio return for this day
            # Get next day's return for each position
            portfolio_return = 0.0
            
            for _, position in positions.iterrows():
                symbol = position['Symbol']
                weight = position['signal']  # Signal is the weight (0-1)
                
                # Get stock data for this symbol
                stock_data = self.data[self.data['Symbol'] == symbol].sort_values('date')
                
                # Find current date in stock data
                stock_today = stock_data[stock_data['date'] == date]
                
                if len(stock_today) == 0:
                    continue
                
                # Get next trading day
                current_idx = stock_data[stock_data['date'] == date].index[0]
                
                if current_idx + 1 < len(stock_data):
                    next_day = stock_data.loc[current_idx + 1]
                    
                    # Calculate return
                    stock_return = (next_day['close'] - stock_today['close'].values[0]) / stock_today['close'].values[0]
                    
                    # Add to portfolio return (weighted)
                    portfolio_return += weight * stock_return
            
            returns_list.append({
                'date': date,
                'daily_return': portfolio_return
            })
        
        returns_df = pd.DataFrame(returns_list)
        return returns_df
    
    def calculate_return_correlation(self, strategy1_returns, strategy2_returns):
        """
        Calculate correlation between strategy returns
        
        Args:
            strategy1_returns: DataFrame with date and daily_return
            strategy2_returns: DataFrame with date and daily_return
            
        Returns:
            Dictionary with correlation metrics
        """
        # Merge on date
        merged = pd.merge(
            strategy1_returns,
            strategy2_returns,
            on='date',
            suffixes=('_s1', '_s2')
        )
        
        if len(merged) < 30:
            return {
                'error': 'Not enough overlapping days',
                'n_days': len(merged)
            }
        
        # Calculate correlations
        pearson_corr, pearson_pval = pearsonr(
            merged['daily_return_s1'],
            merged['daily_return_s2']
        )
        
        spearman_corr, spearman_pval = spearmanr(
            merged['daily_return_s1'],
            merged['daily_return_s2']
        )
        
        return {
            'n_days': len(merged),
            'pearson_correlation': pearson_corr,
            'pearson_pvalue': pearson_pval,
            'spearman_correlation': spearman_corr,
            'spearman_pvalue': spearman_pval,
            'mean_return_s1': merged['daily_return_s1'].mean(),
            'mean_return_s2': merged['daily_return_s2'].mean(),
            'std_return_s1': merged['daily_return_s1'].std(),
            'std_return_s2': merged['daily_return_s2'].std()
        }
    
    def calculate_signal_overlap(self, signals1_df, signals2_df):
        """
        Calculate how often strategies pick the same stocks
        
        Args:
            signals1_df: Strategy 1 signals (from backtest())
            signals2_df: Strategy 2 signals (from backtest())
            
        Returns:
            Dictionary with overlap metrics
        """
        # Get all dates
        common_dates = set(signals1_df['date'].unique()) & set(signals2_df['date'].unique())
        
        overlap_stats = []
        
        for date in common_dates:
            s1_picks = set(signals1_df[
                (signals1_df['date'] == date) & 
                (signals1_df['signal'] > 0)
            ]['Symbol'])
            
            s2_picks = set(signals2_df[
                (signals2_df['date'] == date) & 
                (signals2_df['signal'] > 0)
            ]['Symbol'])
            
            # Calculate overlap
            overlap = s1_picks & s2_picks
            union = s1_picks | s2_picks
            
            overlap_pct = len(overlap) / len(union) if len(union) > 0 else 0
            
            overlap_stats.append({
                'date': date,
                's1_picks': len(s1_picks),
                's2_picks': len(s2_picks),
                'overlap': len(overlap),
                'overlap_pct': overlap_pct
            })
        
        overlap_df = pd.DataFrame(overlap_stats)
        
        return {
            'n_days': len(overlap_df),
            'avg_overlap_pct': overlap_df['overlap_pct'].mean(),
            'median_overlap_pct': overlap_df['overlap_pct'].median(),
            'max_overlap_pct': overlap_df['overlap_pct'].max(),
            'min_overlap_pct': overlap_df['overlap_pct'].min(),
            'avg_s1_picks': overlap_df['s1_picks'].mean(),
            'avg_s2_picks': overlap_df['s2_picks'].mean(),
            'avg_overlap_stocks': overlap_df['overlap'].mean()
        }
    
    def calculate_signal_direction_agreement(self, signals1_df, signals2_df):
        """
        For overlapping stocks, do strategies agree on direction?
        (Both BUY or both SELL, vs opposite signals)
        
        Args:
            signals1_df: Strategy 1 signals
            signals2_df: Strategy 2 signals
            
        Returns:
            Dictionary with agreement metrics
        """
        # Get common dates
        common_dates = set(signals1_df['date'].unique()) & set(signals2_df['date'].unique())
        
        agreement_stats = []
        
        for date in common_dates:
            s1_day = signals1_df[signals1_df['date'] == date].set_index('Symbol')
            s2_day = signals2_df[signals2_df['date'] == date].set_index('Symbol')
            
            # Find overlapping stocks
            common_stocks = set(s1_day.index) & set(s2_day.index)
            
            if len(common_stocks) == 0:
                continue
            
            for stock in common_stocks:
                sig1 = s1_day.loc[stock, 'signal']
                sig2 = s2_day.loc[stock, 'signal']
                
                # Both positive (agree on BUY)
                # Both zero (agree on no position)
                # Both negative (agree on SELL)
                # Opposite signs (disagree)
                
                if sig1 * sig2 > 0:
                    agreement = 'agree'
                elif sig1 * sig2 < 0:
                    agreement = 'disagree'
                else:
                    agreement = 'partial'  # One is 0
                
                agreement_stats.append({
                    'date': date,
                    'Symbol': stock,
                    'sig1': sig1,
                    'sig2': sig2,
                    'agreement': agreement
                })
        
        if len(agreement_stats) == 0:
            return {'error': 'No overlapping signals'}
        
        agreement_df = pd.DataFrame(agreement_stats)
        
        return {
            'n_overlaps': len(agreement_df),
            'agree_pct': (agreement_df['agreement'] == 'agree').sum() / len(agreement_df),
            'disagree_pct': (agreement_df['agreement'] == 'disagree').sum() / len(agreement_df),
            'partial_pct': (agreement_df['agreement'] == 'partial').sum() / len(agreement_df)
        }
    
    def rolling_correlation(self, strategy1_returns, strategy2_returns, window=60):
        """
        Calculate rolling correlation over time
        
        Args:
            strategy1_returns: DataFrame with date and daily_return
            strategy2_returns: DataFrame with date and daily_return
            window: Rolling window in days
            
        Returns:
            DataFrame with date and rolling_correlation
        """
        # Merge
        merged = pd.merge(
            strategy1_returns,
            strategy2_returns,
            on='date',
            suffixes=('_s1', '_s2')
        ).sort_values('date')
        
        # Calculate rolling correlation
        merged['rolling_corr'] = merged['daily_return_s1'].rolling(window).corr(
            merged['daily_return_s2']
        )
        
        return merged[['date', 'rolling_corr']].dropna()
    
    def plot_correlation_analysis(self, strategy1_returns, strategy2_returns,
                                  strategy1_name='Strategy 1', strategy2_name='Strategy 2'):
        """
        Create comprehensive correlation visualizations
        """
        # Merge returns
        merged = pd.merge(
            strategy1_returns,
            strategy2_returns,
            on='date',
            suffixes=('_s1', '_s2')
        ).sort_values('date')
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # Plot 1: Scatter plot of returns
        axes[0, 0].scatter(merged['daily_return_s1'], 
                          merged['daily_return_s2'],
                          alpha=0.5, s=10)
        axes[0, 0].set_xlabel(f'{strategy1_name} Daily Return')
        axes[0, 0].set_ylabel(f'{strategy2_name} Daily Return')
        axes[0, 0].set_title('Return Scatter Plot')
        axes[0, 0].axhline(y=0, color='r', linestyle='--', alpha=0.3)
        axes[0, 0].axvline(x=0, color='r', linestyle='--', alpha=0.3)
        
        # Add correlation value
        corr = merged['daily_return_s1'].corr(merged['daily_return_s2'])
        axes[0, 0].text(0.05, 0.95, f'Correlation: {corr:.3f}',
                       transform=axes[0, 0].transAxes,
                       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # Plot 2: Cumulative returns
        merged['cumret_s1'] = (1 + merged['daily_return_s1']).cumprod()
        merged['cumret_s2'] = (1 + merged['daily_return_s2']).cumprod()
        
        axes[0, 1].plot(merged['date'], merged['cumret_s1'], label=strategy1_name)
        axes[0, 1].plot(merged['date'], merged['cumret_s2'], label=strategy2_name)
        axes[0, 1].set_xlabel('Date')
        axes[0, 1].set_ylabel('Cumulative Return')
        axes[0, 1].set_title('Cumulative Returns Over Time')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Plot 3: Rolling correlation
        rolling_corr = merged['daily_return_s1'].rolling(60).corr(merged['daily_return_s2'])
        axes[1, 0].plot(merged['date'], rolling_corr)
        axes[1, 0].set_xlabel('Date')
        axes[1, 0].set_ylabel('60-Day Rolling Correlation')
        axes[1, 0].set_title('Correlation Over Time')
        axes[1, 0].axhline(y=0, color='r', linestyle='--', alpha=0.3)
        axes[1, 0].axhline(y=0.5, color='orange', linestyle='--', alpha=0.3, label='High Correlation')
        axes[1, 0].grid(True, alpha=0.3)
        axes[1, 0].legend()
        
        # Plot 4: Return distribution comparison
        axes[1, 1].hist(merged['daily_return_s1'], bins=50, alpha=0.5, label=strategy1_name)
        axes[1, 1].hist(merged['daily_return_s2'], bins=50, alpha=0.5, label=strategy2_name)
        axes[1, 1].set_xlabel('Daily Return')
        axes[1, 1].set_ylabel('Frequency')
        axes[1, 1].set_title('Return Distribution Comparison')
        axes[1, 1].legend()
        axes[1, 1].axvline(x=0, color='r', linestyle='--', alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('correlation_analysis.png', dpi=150)
        plt.show()
        
        return fig
    
    def full_analysis(self, strategy1_signals, strategy2_signals,
                     strategy1_name='Strategy 1', strategy2_name='Strategy 2'):
        """
        Run complete correlation analysis
        
        Args:
            strategy1_signals: Output from strategy1.backtest()
            strategy2_signals: Output from strategy2.backtest()
            strategy1_name: Name for plotting
            strategy2_name: Name for plotting
            
        Returns:
            Dictionary with all correlation metrics
        """
        print(f"\n{'='*70}")
        print(f"CORRELATION ANALYSIS: {strategy1_name} vs {strategy2_name}")
        print(f"{'='*70}\n")
        
        # 1. Calculate returns for both strategies
        print("1. Calculating strategy returns...")
        s1_returns = self.calculate_strategy_returns(strategy1_signals)
        s2_returns = self.calculate_strategy_returns(strategy2_signals)
        
        print(f"   Strategy 1: {len(s1_returns)} days")
        print(f"   Strategy 2: {len(s2_returns)} days")
        
        # 2. Return correlation
        print("\n2. Calculating return correlation...")
        return_corr = self.calculate_return_correlation(s1_returns, s2_returns)
        
        print(f"   Pearson Correlation: {return_corr.get('pearson_correlation', 'N/A'):.4f}")
        print(f"   Spearman Correlation: {return_corr.get('spearman_correlation', 'N/A'):.4f}")
        print(f"   P-value: {return_corr.get('pearson_pvalue', 'N/A'):.4f}")
        
        # 3. Signal overlap
        print("\n3. Calculating signal overlap...")
        overlap = self.calculate_signal_overlap(strategy1_signals, strategy2_signals)
        
        print(f"   Average overlap: {overlap['avg_overlap_pct']*100:.1f}%")
        print(f"   Average {strategy1_name} picks: {overlap['avg_s1_picks']:.1f}")
        print(f"   Average {strategy2_name} picks: {overlap['avg_s2_picks']:.1f}")
        print(f"   Average overlapping stocks: {overlap['avg_overlap_stocks']:.1f}")
        
        # 4. Signal direction agreement
        print("\n4. Calculating signal agreement...")
        agreement = self.calculate_signal_direction_agreement(strategy1_signals, strategy2_signals)
        
        if 'error' not in agreement:
            print(f"   Agreement (both BUY): {agreement['agree_pct']*100:.1f}%")
            print(f"   Disagreement (opposite): {agreement['disagree_pct']*100:.1f}%")
            print(f"   Partial agreement: {agreement['partial_pct']*100:.1f}%")
        
        # 5. Create visualizations
        print("\n5. Creating visualizations...")
        self.plot_correlation_analysis(s1_returns, s2_returns, 
                                      strategy1_name, strategy2_name)
        
        # Summary
        print(f"\n{'='*70}")
        print("SUMMARY:")
        print(f"{'='*70}")
        
        corr = return_corr.get('pearson_correlation', 0)
        
        if corr < 0.3:
            interpretation = "LOW correlation - Good diversification ✅"
        elif corr < 0.6:
            interpretation = "MODERATE correlation - Decent diversification"
        elif corr < 0.8:
            interpretation = "HIGH correlation - Limited diversification ⚠️"
        else:
            interpretation = "VERY HIGH correlation - Redundant strategies ❌"
        
        print(f"\nCorrelation: {corr:.3f} → {interpretation}")
        print(f"Signal overlap: {overlap['avg_overlap_pct']*100:.1f}%")
        
        if 'error' not in agreement:
            if agreement['disagree_pct'] > 0.3:
                print(f"⚠️  WARNING: {agreement['disagree_pct']*100:.1f}% disagreement - strategies fighting each other!")
            else:
                print(f"✅ Low disagreement ({agreement['disagree_pct']*100:.1f}%) - strategies complement each other")
        
        print(f"\n{'='*70}\n")
        
        return {
            'return_correlation': return_corr,
            'signal_overlap': overlap,
            'signal_agreement': agreement,
            'strategy1_returns': s1_returns,
            'strategy2_returns': s2_returns
        }


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

if __name__ == "__main__":
    # Load data
    data = pd.read_parquet('../data/data/clean/nifty200_clean.parquet')
    
    # Import strategies
    import sys
    sys.path.append('..')
    from strategies.momentum_strategy import MomentumStrategy
    from strategies.mean_reversion_strategy import MeanReversionStrategy
    
    # Create strategies
    momentum = MomentumStrategy(lookback_period=20, top_n=10)
    mean_rev = MeanReversionStrategy(lookback_period=20, top_n=10)
    
    # Generate signals
    print("Generating momentum signals...")
    momentum_signals = momentum.backtest(data, start_date='2022-01-01', end_date='2024-12-31')
    
    print("Generating mean reversion signals...")
    mean_rev_signals = mean_rev.backtest(data, start_date='2022-01-01', end_date='2024-12-31')
    
    # Analyze correlation
    analyzer = StrategyCorrelationAnalyzer(data)
    results = analyzer.full_analysis(
        momentum_signals,
        mean_rev_signals,
        strategy1_name='Momentum (20d)',
        strategy2_name='Mean Reversion (20d)'
    )
    
    # Save results
    print("\nSaving detailed results...")
    results['strategy1_returns'].to_csv('momentum_returns.csv', index=False)
    results['strategy2_returns'].to_csv('mean_reversion_returns.csv', index=False)
    
    print("✅ Analysis complete! Check correlation_analysis.png")