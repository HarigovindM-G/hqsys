"""
Daily Trading Runner v2
With strategy configuration support
"""

import sys
sys.path.append('..')

import pandas as pd
import logging
from datetime import datetime
import os
import yaml

# Import all components
from data.data_fetcher import DataFetcher
from data.data_cleaner import DataCleaner
from strategies.momentum_strategy import MomentumStrategy
from strategies.mean_reversion_strategy import MeanReversionStrategy
from portfolio.portfolio_constructor import PortfolioConstructor
from risk.risk_manager import RiskManager
from execution.zerodha_broker import ZerodhaBroker
from execution.order_executor import OrderExecutor
from execution.zerodha_config import (
    ZERODHA_USER_ID,
    ZERODHA_PASSWORD,
    ZERODHA_TOTP_KEY,
    ZERODHA_API_KEY,
    ZERODHA_API_SECRET
)

# Configure logging
log_dir = "logs"
os.makedirs(log_dir, exist_ok=True)

log_file = os.path.join(log_dir, f"trading_{datetime.now().strftime('%Y%m%d')}.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DailyRunner:
    """
    Main trading system runner with config file support
    """
    
    def __init__(self, config_file="strategy_config.yaml", dry_run=True):
        """
        Initialize daily runner
        
        Args:
            config_file: Path to strategy configuration file
            dry_run: If True, simulate orders without placing them
        """
        self.dry_run = dry_run
        self.config_file = config_file
        
        # Load configuration
        self.config = self.load_config()
        
        # Extract settings
        self.portfolio_name = self.config['portfolio']['name']
        self.rebalance_frequency = self.config['portfolio']['rebalance_frequency']
        
        # State
        self.broker = None
        self.executor = None
        self.last_rebalance_date = None
        
        # Paths
        self.data_file = "../data/clean/nifty200_clean.parquet"
        self.state_file = "state/trading_state.json"
        
        logger.info("="*70)
        logger.info("DAILY RUNNER INITIALIZED (CONFIG-BASED)")
        logger.info("="*70)
        logger.info(f"Config file: {config_file}")
        logger.info(f"Portfolio: {self.portfolio_name}")
        logger.info(f"Mode: {'DRY RUN' if dry_run else 'LIVE TRADING'}")
        logger.info(f"Rebalance Frequency: Every {self.rebalance_frequency} days")
        logger.info("="*70)
    
    def load_config(self):
        """Load strategy configuration from YAML file"""
        if not os.path.exists(self.config_file):
            logger.error(f"Config file not found: {self.config_file}")
            raise FileNotFoundError(f"Config file not found: {self.config_file}")
        
        with open(self.config_file, 'r') as f:
            config = yaml.safe_load(f)
        
        logger.info(f"✓ Configuration loaded from {self.config_file}")
        return config
    
    def create_strategy(self, strategy_config):
        """
        Create strategy instance from config
        
        Args:
            strategy_config: Dictionary with strategy configuration
            
        Returns:
            Strategy instance
        """
        strategy_type = strategy_config['type']
        params = strategy_config['params']
        
        if strategy_type == 'momentum':
            return MomentumStrategy(
                lookback_period=params['lookback_period'],
                top_n=params['top_n']
            )
        elif strategy_type == 'mean_reversion':
            return MeanReversionStrategy(
                lookback_period=params['lookback_period'],
                top_n=params['top_n'],
                z_score_threshold=params['z_score_threshold']
            )
        # Add more strategy types here as you build them
        else:
            raise ValueError(f"Unknown strategy type: {strategy_type}")
    
    def connect_broker(self):
        """Connect to Zerodha"""
        logger.info("\n🔐 Connecting to Zerodha...")
        
        self.broker = ZerodhaBroker()
        result = self.broker.login(
            user_id=ZERODHA_USER_ID,
            password=ZERODHA_PASSWORD,
            totp_key=ZERODHA_TOTP_KEY,
            api_key=ZERODHA_API_KEY,
            api_secret=ZERODHA_API_SECRET
        )
        
        if not result['success']:
            logger.error(f"❌ Login failed: {result['message']}")
            return False
        
        logger.info(f"✅ Connected! User: {result['data']['user_name']}")
        
        # Create executor
        self.executor = OrderExecutor(self.broker, dry_run=self.dry_run)
        
        return True
    
    def get_account_status(self):
        """Get current account status"""
        logger.info("\n📊 Checking account status...")
        
        # Get margins
        margins_result = self.broker.get_margins()
        if margins_result['success']:
            equity = margins_result['data'].get('equity', {})
            available = equity.get('available', {}).get('live_balance', 0)
            used = equity.get('utilised', {}).get('debits', 0)
            
            logger.info(f"  Available: ₹{available:,.2f}")
            logger.info(f"  Used: ₹{used:,.2f}")
            
            total_capital = available + used
            return total_capital
        else:
            logger.error(f"  Failed to fetch margins: {margins_result['message']}")
            return 0
    
    def load_latest_data(self):
        """Load or update latest market data"""
        logger.info("\n📈 Loading market data...")
        
        # Use incremental updater
        import sys
        sys.path.insert(0, '../data')
        from incremental_updater import IncrementalDataUpdater
        
        updater = IncrementalDataUpdater(self.data_file)
        
        # Check and update if needed
        was_updated = updater.update()
        
        if was_updated:
            logger.info("  ✓ Data was updated")
        else:
            logger.info("  ✓ Data already up to date")
        
        # Load the data
        data = pd.read_parquet(self.data_file)
        
        logger.info(f"✅ Data loaded: {len(data)} rows, {data['Symbol'].nunique()} stocks")
        logger.info(f"  Date range: {data['date'].min()} to {data['date'].max()}")
        
        return data
    
    
    def should_rebalance(self):
        """Check if it's time to rebalance"""
        # Load last rebalance date from state file
        if os.path.exists(self.state_file):
            import json
            with open(self.state_file, 'r') as f:
                state = json.load(f)
                last_rebalance = state.get('last_rebalance_date')
                if last_rebalance:
                    self.last_rebalance_date = datetime.strptime(last_rebalance, '%Y-%m-%d')
        
        if self.last_rebalance_date is None:
            logger.info("\n⏰ First run - will rebalance")
            return True
        
        days_since = (datetime.now() - self.last_rebalance_date).days
        logger.info(f"\n⏰ Last rebalance: {self.last_rebalance_date.strftime('%Y-%m-%d')} ({days_since} days ago)")
        
        if days_since >= self.rebalance_frequency:
            logger.info(f"✅ Time to rebalance (threshold: {self.rebalance_frequency} days)")
            return True
        else:
            logger.info(f"⏳ No rebalance needed yet ({self.rebalance_frequency - days_since} days remaining)")
            return False
    
    def save_state(self):
        """Save trading state"""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        
        import json
        state = {
            'last_rebalance_date': datetime.now().strftime('%Y-%m-%d'),
            'last_run': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'portfolio_name': self.portfolio_name
        }
        
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    def run_strategies(self, data):
        """
        Run all enabled strategies from config
        
        Args:
            data: Historical price data
            
        Returns:
            Combined signals (if multiple strategies) or single strategy signals
        """
        logger.info("\n🎯 Running strategies...")
        
        # Get enabled strategies from config
        enabled_strategies = [
            s for s in self.config['strategies'] 
            if s.get('enabled', True)
        ]
        
        if len(enabled_strategies) == 0:
            logger.error("No enabled strategies in config!")
            return None
        
        logger.info(f"  Enabled strategies: {len(enabled_strategies)}")
        
        # If only one strategy, run it directly
        if len(enabled_strategies) == 1:
            strategy_config = enabled_strategies[0]
            logger.info(f"  Running single strategy: {strategy_config['name']}")
            
            strategy = self.create_strategy(strategy_config)
            today = datetime.now()
            signals = strategy.generate_signals(data, today)
            
            # Show top picks
            top_picks = signals[signals['signal'] > 0].sort_values('rank').head(10)
            logger.info(f"\n  Top picks from {strategy.name}:")
            for _, row in top_picks.iterrows():
                logger.info(f"    {row['rank']:.0f}. {row['Symbol']}")
            
            return signals
        
        # Multiple strategies - use portfolio constructor
        else:
            logger.info(f"  Running {len(enabled_strategies)} strategies:")
            
            # Create strategy instances with weights
            strategies_config = []
            for strat_config in enabled_strategies:
                logger.info(f"    - {strat_config['name']} "
                          f"(weight: {strat_config['weight']*100:.0f}%)")
                
                strategy = self.create_strategy(strat_config)
                strategies_config.append({
                    'strategy': strategy,
                    'weight': strat_config['weight']
                })
            
            # Create portfolio constructor
            portfolio = PortfolioConstructor(strategies_config)
            
            # Generate combined signals
            today = datetime.now()
            combined_signals = portfolio.generate_signals(data, today)
            
            # Show top picks
            top_picks = combined_signals[combined_signals['signal'] > 0].sort_values('signal', ascending=False).head(10)
            logger.info(f"\n  Top picks from combined portfolio:")
            for i, (_, row) in enumerate(top_picks.iterrows(), 1):
                logger.info(f"    {i}. {row['Symbol']} "
                          f"(allocation: {row['signal']*100:.1f}%)")
            
            return combined_signals
    
    def apply_risk_management(self, signals, total_capital, peak_capital):
        """Apply risk checks"""
        logger.info("\n🛡️  Applying risk management...")
        
        # Get risk config
        risk_config = self.config['risk']
        
        # Create risk manager
        risk_mgr = RiskManager(
            max_position_size=risk_config['max_position_size'],
            max_total_exposure=risk_config['max_total_exposure'],
            max_positions=risk_config['max_positions'],
            max_drawdown_threshold=risk_config['max_drawdown_threshold']
        )
        
        # Apply risk checks
        approved_signals, report = risk_mgr.check_signals(
            signals,
            total_capital,
            peak_capital
        )
        
        logger.info(f"  Checks passed: {report['passed']}/{report['total_checks']}")
        
        if len(report['warnings']) > 0:
            logger.info("  Warnings:")
            for warning in report['warnings']:
                logger.info(f"    ⚠️  {warning}")
        
        if len(report['violations']) > 0:
            logger.info("  Violations:")
            for violation in report['violations']:
                logger.info(f"    ❌ {violation}")
        
        logger.info(f"  Approved positions: {len(approved_signals[approved_signals['signal'] > 0])}")
        
        return approved_signals, report
    
    def execute_rebalance(self, target_positions, total_capital):
        """Execute portfolio rebalancing"""
        logger.info("\n💼 Executing rebalance...")
        
        # Get execution config
        exec_config = self.config['execution']
        
        results = self.executor.rebalance_portfolio(
            target_positions=target_positions,
            total_capital=total_capital,
            order_type=exec_config['order_type'],
            product=exec_config['product_type']
        )
        
        return results
    
    def run(self):
        """Main execution flow"""
        logger.info("\n" + "="*70)
        logger.info("DAILY TRADING RUN STARTED")
        logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Portfolio: {self.portfolio_name}")
        logger.info("="*70)
        
        try:
            # Step 1: Connect to broker
            if not self.connect_broker():
                logger.error("Failed to connect to broker. Aborting.")
                return
            
            # Step 2: Get account status
            total_capital = self.get_account_status()
            
            if total_capital < 1000:
                logger.warning("⚠️  Very low capital. Add funds before live trading.")
            
            # For tracking peak capital (for drawdown calculation)
            peak_capital = total_capital  # TODO: Load from state file
            
            # Step 3: Check if rebalance needed
            if not self.should_rebalance():
                logger.info("\n✅ No action needed today.")
                return
            
            # Step 4: Load latest data
            data = self.load_latest_data()
            
            # Step 5: Run strategies (single or multiple)
            signals = self.run_strategies(data)
            
            if signals is None or len(signals) == 0:
                logger.error("No signals generated. Aborting.")
                return
            
            # Step 6: Apply risk management
            approved_signals, risk_report = self.apply_risk_management(
                signals, total_capital, peak_capital
            )
            
            # Check if trading is halted
            if len(risk_report['violations']) > 0:
                logger.error("\n❌ Trading halted due to risk violations!")
                return
            
            # Step 7: Execute rebalance
            results = self.execute_rebalance(approved_signals, total_capital)
            
            # Step 8: Save state
            self.save_state()
            
            # Final summary
            logger.info("\n" + "="*70)
            logger.info("DAILY RUN COMPLETED")
            logger.info("="*70)
            logger.info(f"Orders placed: {results['total']}")
            logger.info(f"Successful: {len(results['successful'])}")
            logger.info(f"Failed: {len(results['failed'])}")
            
            if self.dry_run:
                logger.info("\n🧪 This was a DRY RUN - no real orders were placed")
            else:
                logger.info("\n✅ LIVE TRADING - Real orders placed!")
            
        except Exception as e:
            logger.error(f"\n❌ Error during execution: {str(e)}", exc_info=True)
            raise

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run daily trading system')
    parser.add_argument('--config', type=str, default='strategy_config.yaml',
                       help='Path to strategy config file')
    parser.add_argument('--live', action='store_true', 
                       help='Run in LIVE mode (default is dry run)')
    
    args = parser.parse_args()
    
    # Create runner
    runner = DailyRunner(
        config_file=args.config,
        dry_run=not args.live
    )
    
    # Run
    runner.run()

if __name__ == "__main__":
    main()