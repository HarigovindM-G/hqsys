"""
Strategy Optimization Framework
Systematically test parameter combinations and compare results
"""

import pandas as pd
import numpy as np
from itertools import product
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')


class StrategyOptimizer:
    """
    Framework for optimizing trading strategy parameters
    """
    
    def __init__(self, strategy_class, backtester_class, data):
        """
        Initialize optimizer
        
        Args:
            strategy_class: The strategy class to optimize
            backtester_class: The backtester class to use
            data: Cleaned stock data
        """
        self.strategy_class = strategy_class
        self.backtester_class = backtester_class
        self.data = data
        self.results = []
        
    def optimize_parameters(self, param_grid, initial_capital=1000000, 
                          transaction_cost=0.001, verbose=True):
        """
        Test all combinations of parameters
        
        Args:
            param_grid: Dictionary with parameter names and lists of values to test
                       Example: {
                           'lookback_period': [10, 20, 30, 60],
                           'top_n': [5, 10, 15],
                           'rebalance_freq': [5, 10, 20]
                       }
            initial_capital: Starting capital for backtest
            transaction_cost: Transaction cost as decimal (0.001 = 0.1%)
            verbose: Print progress
            
        Returns:
            DataFrame with results for all parameter combinations
        """
        # Generate all combinations
        param_names = list(param_grid.keys())
        param_values = list(param_grid.values())
        combinations = list(product(*param_values))
        
        total_combos = len(combinations)
        
        if verbose:
            print("\n" + "="*70)
            print("STRATEGY OPTIMIZATION FRAMEWORK")
            print("="*70)
            print(f"\nParameter Grid:")
            for param, values in param_grid.items():
                print(f"  {param}: {values}")
            print(f"\nTotal combinations to test: {total_combos}")
            print("="*70 + "\n")
        
        results = []
        
        for idx, combo in enumerate(combinations, 1):
            # Create parameter dictionary
            params = dict(zip(param_names, combo))
            
            if verbose:
                print(f"\n[{idx}/{total_combos}] Testing: {params}")
            
            try:
                # Create strategy with these parameters
                strategy = self.strategy_class(
                    lookback_period=params.get('lookback_period', 20),
                    top_n=params.get('top_n', 10)
                )
                
                # Create backtester
                backtester = self.backtester_class(
                    initial_capital=initial_capital,
                    transaction_cost=transaction_cost,
                    rebalance_frequency=params.get('rebalance_freq', 20)
                )
                
                # Run backtest with strategy and data
                result_dict = backtester.run(self.data, strategy)
                
                # Get performance metrics
                metrics = result_dict
                
                # Combine parameters and metrics
                result = {**params, **metrics}
                results.append(result)
                
                if verbose:
                    print(f"  ✓ Total Return: {metrics['total_return']:.2f}% | "
                          f"Sharpe: {metrics['sharpe_ratio']:.2f} | "
                          f"Max DD: {metrics['max_drawdown']:.2f}%")
                
            except Exception as e:
                if verbose:
                    print(f"  ✗ Error: {str(e)}")
                # Store failed result
                result = {**params, 'error': str(e)}
                results.append(result)
        
        # Convert to DataFrame
        self.results = pd.DataFrame(results)
        
        if verbose:
            print("\n" + "="*70)
            print("✓ OPTIMIZATION COMPLETE!")
            print("="*70 + "\n")
        
        return self.results
    
    def get_best_parameters(self, metric='sharpe_ratio', top_n=10):
        """
        Get best parameter combinations based on a metric
        
        Args:
            metric: Metric to optimize ('sharpe_ratio', 'total_return', 'max_drawdown', etc.)
            top_n: Number of top results to return
            
        Returns:
            DataFrame with top N parameter combinations
        """
        if len(self.results) == 0:
            raise ValueError("No results available. Run optimize_parameters() first.")
        
        # Remove failed runs (rows that have an 'error' column)
        if 'error' in self.results.columns:
            valid_results = self.results[self.results['error'].isna()].copy()
        else:
            valid_results = self.results.copy()
        
        # Sort by metric
        ascending = True if 'drawdown' in metric.lower() else False
        sorted_results = valid_results.sort_values(metric, ascending=ascending)
        
        return sorted_results.head(top_n)
    
    def compare_top_strategies(self, metric='sharpe_ratio', top_n=5):
        """
        Generate comparison table of top strategies
        
        Args:
            metric: Metric to rank by
            top_n: Number of strategies to compare
            
        Returns:
            Formatted comparison DataFrame
        """
        top_strategies = self.get_best_parameters(metric=metric, top_n=top_n)
        
        # Select key columns for comparison
        comparison_cols = [
            'lookback_period', 'top_n', 'rebalance_freq',
            'total_return', 'annualized_return', 'sharpe_ratio',
            'max_drawdown', 'win_rate', 'total_trades'
        ]
        
        # Filter to available columns
        available_cols = [col for col in comparison_cols if col in top_strategies.columns]
        
        comparison = top_strategies[available_cols].copy()
        comparison['rank'] = range(1, len(comparison) + 1)
        
        # Reorder columns
        comparison = comparison[['rank'] + available_cols]
        
        return comparison
    
    def generate_optimization_report(self, output_path='optimization_report.txt'):
        """
        Generate a comprehensive text report of optimization results
        
        Args:
            output_path: Path to save the report
        """
        if len(self.results) == 0:
            raise ValueError("No results available. Run optimize_parameters() first.")
        
        report = []
        report.append("="*80)
        report.append("STRATEGY OPTIMIZATION REPORT")
        report.append("="*80)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Total combinations tested: {len(self.results)}")
        report.append("")
        
        # Summary statistics
        if 'error' in self.results.columns:
            valid_results = self.results[self.results['error'].isna()]
        else:
            valid_results = self.results.copy()
        
        report.append("SUMMARY STATISTICS")
        report.append("-"*80)
        
        key_metrics = ['total_return', 'annualized_return', 'sharpe_ratio', 'max_drawdown']
        for metric in key_metrics:
            if metric in valid_results.columns:
                report.append(f"\n{metric.upper().replace('_', ' ')}:")
                report.append(f"  Best:    {valid_results[metric].max():.2f}")
                report.append(f"  Worst:   {valid_results[metric].min():.2f}")
                report.append(f"  Average: {valid_results[metric].mean():.2f}")
                report.append(f"  Median:  {valid_results[metric].median():.2f}")
        
        report.append("\n" + "="*80)
        report.append("TOP 10 STRATEGIES BY SHARPE RATIO")
        report.append("="*80)
        
        top_10 = self.compare_top_strategies(metric='sharpe_ratio', top_n=10)
        report.append(top_10.to_string(index=False))
        
        report.append("\n" + "="*80)
        report.append("TOP 10 STRATEGIES BY TOTAL RETURN")
        report.append("="*80)
        
        top_10_return = self.compare_top_strategies(metric='total_return', top_n=10)
        report.append(top_10_return.to_string(index=False))
        
        report.append("\n" + "="*80)
        report.append("TOP 10 STRATEGIES BY LOWEST DRAWDOWN")
        report.append("="*80)
        
        top_10_dd = self.compare_top_strategies(metric='max_drawdown', top_n=10)
        report.append(top_10_dd.to_string(index=False))
        
        # Parameter sensitivity analysis
        report.append("\n" + "="*80)
        report.append("PARAMETER SENSITIVITY ANALYSIS")
        report.append("="*80)
        
        param_cols = ['lookback_period', 'top_n', 'rebalance_freq']
        for param in param_cols:
            if param in valid_results.columns:
                report.append(f"\n{param.upper().replace('_', ' ')}:")
                param_analysis = valid_results.groupby(param).agg({
                    'sharpe_ratio': ['mean', 'std', 'max'],
                    'total_return': ['mean', 'std', 'max']
                }).round(2)
                report.append(param_analysis.to_string())
        
        # Write report
        report_text = "\n".join(report)
        
        with open(output_path, 'w') as f:
            f.write(report_text)
        
        print(f"\n✓ Report saved to: {output_path}")
        
        return report_text
    
    def plot_parameter_sensitivity(self, metric='sharpe_ratio'):
        """
        Create visualization of how each parameter affects performance
        (Returns data for plotting - actual plotting to be done separately)
        
        Args:
            metric: Performance metric to analyze
            
        Returns:
            Dictionary with parameter sensitivity data
        """
        if 'error' in self.results.columns:
            valid_results = self.results[self.results['error'].isna()]
        else:
            valid_results = self.results.copy()
        
        sensitivity_data = {}
        
        param_cols = ['lookback_period', 'top_n', 'rebalance_freq']
        for param in param_cols:
            if param in valid_results.columns:
                param_stats = valid_results.groupby(param)[metric].agg(['mean', 'std', 'min', 'max'])
                sensitivity_data[param] = param_stats.to_dict()
        
        return sensitivity_data
    
    def export_results(self, output_path='optimization_results.csv'):
        """
        Export all results to CSV
        
        Args:
            output_path: Path to save CSV file
        """
        if len(self.results) == 0:
            raise ValueError("No results available. Run optimize_parameters() first.")
        
        self.results.to_csv(output_path, index=False)
        print(f"\n✓ Results exported to: {output_path}")
        
        return output_path


def run_momentum_optimization(strategy_class, backtester_class, data,
                              lookback_periods=[10, 15, 20, 30, 60, 90, 120],
                              portfolio_sizes=[5, 10, 15, 20],
                              rebalance_frequencies=[5, 7, 10, 15, 20, 30],
                              initial_capital=1000000,
                              transaction_cost=0.001):
    """
    Convenience function to run standard momentum strategy optimization
    
    Args:
        strategy_class: MomentumStrategy class
        backtester_class: Backtester class
        data: Stock data DataFrame
        lookback_periods: List of lookback periods to test
        portfolio_sizes: List of portfolio sizes to test
        rebalance_frequencies: List of rebalance frequencies to test
        initial_capital: Starting capital
        transaction_cost: Transaction cost as decimal
        
    Returns:
        StrategyOptimizer instance with results
    """
    
    # Create parameter grid
    param_grid = {
        'lookback_period': lookback_periods,
        'top_n': portfolio_sizes,
        'rebalance_freq': rebalance_frequencies
    }
    
    # Create optimizer
    optimizer = StrategyOptimizer(strategy_class, backtester_class, data)
    
    # Run optimization
    results = optimizer.optimize_parameters(
        param_grid=param_grid,
        initial_capital=initial_capital,
        transaction_cost=transaction_cost,
        verbose=True
    )
    
    # Generate report
    optimizer.generate_optimization_report('optimization_report.txt')
    
    # Export results
    optimizer.export_results('optimization_results.csv')
    
    # Display summary
    print("\n" + "="*80)
    print("QUICK SUMMARY - TOP 5 BY SHARPE RATIO")
    print("="*80)
    print(optimizer.compare_top_strategies(metric='sharpe_ratio', top_n=5).to_string(index=False))
    
    print("\n" + "="*80)
    print("QUICK SUMMARY - TOP 5 BY TOTAL RETURN")
    print("="*80)
    print(optimizer.compare_top_strategies(metric='total_return', top_n=5).to_string(index=False))
    
    return optimizer


if __name__ == "__main__":
    print("Strategy Optimization Framework loaded.")
    print("Use run_momentum_optimization() to run a full optimization.")