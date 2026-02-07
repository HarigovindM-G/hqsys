# HQ Trading System

Systematic quantitative trading system for Indian markets (NSE) with multiple strategies, data pipelines, and risk management.

## 🎯 What This System Does

- **Data Pipeline**: Fetches price (OHLCV) and fundamental (financial metrics) data
- **Strategies**: Momentum, Mean Reversion, Quality Momentum
- **Risk Management**: Volatility targeting, position sizing
- **Portfolio Construction**: Multi-strategy portfolio management
- **Backtesting**: Complete backtesting framework
- **Live Trading**: Integration with Zerodha for live execution

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Fetch price data (OHLCV)
python data/universal_pipeline.py --universe nifty200

# Fetch fundamental data (optional, for quality strategies)
python data/financial_incremental_updater.py --universe nifty200 --force

# Run a backtest
python backtest/backtester.py
```

## 📁 Project Structure

```
hqsys/
├── data/                    # Data pipelines (price + fundamental)
│   ├── universal_*.py       # Price data pipeline (OHLCV)
│   ├── financial_*.py       # Fundamental data pipeline
│   ├── quality_score_calculator.py
│   ├── universe_config.py
│   ├── universes/           # Stock universe definitions
│   ├── tests/               # Data pipeline tests
│   └── README.md
│
├── strategies/              # Trading strategies
│   ├── momentum_strategy.py
│   ├── mean_reversion_strategy.py
│   ├── tests/               # Strategy tests
│   └── (quality momentum in development)
│
├── risk/                    # Risk management & position sizing
│   ├── risk_manager.py
│   ├── volatility_targeting.py
│   └── tests/               # Risk management tests
│
├── portfolio/               # Portfolio construction
│   ├── portfolio_constructor.py
│   ├── portfolio_config.yaml
│   ├── backtest_from_config.py
│   ├── configs/             # Portfolio configurations
│   └── tests/               # Portfolio tests
│
├── backtest/                # Backtesting engine
│   ├── backtester.py
│   ├── example_vol_targeting.py
│   └── tests/               # Backtest tests
│
├── execution/               # Order execution (Zerodha)
│   ├── order_executor.py
│   ├── zerodha_broker.py
│   ├── zerodha_config.py
│   └── tests/               # Execution tests
│
├── live_trading/            # Live trading runner
│   ├── daily_runner.py
│   ├── strategy_config.yaml
│   ├── logs/
│   └── state/
│
├── research/                # Strategy optimization & research
│   ├── strategy_optimizer.py
│   ├── walk_forward_test.py
│   ├── correlation_analyser.py
│   ├── visualise.py
│   └── tests/               # Research tool tests
│
├── docs/                    # Documentation
│   ├── QUICK_START.md
│   ├── DATA_PIPELINE.md
│   ├── ADDING_NEW_STRATEGIES.md
│   ├── MEAN_REVERSION_STRATEGY.md
│   ├── VOLATILITY_TARGETING_GUIDE.md
│   └── ARCHITECTURE.md
│
└── requirements.txt
```

**Note**: Tests are now organized in `{module}/tests/` subdirectories for better structure.

## 📊 Data Pipelines

### Price Data (OHLCV)

Fetches daily OHLCV data from yfinance for configured universes.

```python
from data.universal_data_fetcher import UniversalDataFetcher

fetcher = UniversalDataFetcher(universe='nifty200')
fetcher.download_all_stocks()
```

**Output**: `data/data/clean/{universe}_clean.csv`

### Fundamental Data (Financial Metrics)

Fetches quarterly financial data from screener.in.

```python
from data.financial_incremental_updater import FinancialIncrementalUpdater

updater = FinancialIncrementalUpdater(universe='nifty200')
updater.full_update()
```

**Output**: `data/financials/clean/{universe}_quality_metrics_current.csv`

## 🎲 Strategies

### 1. Momentum Strategy

Long stocks with high momentum (6-12 month returns).

```python
from strategies.momentum_strategy import MomentumStrategy

strategy = MomentumStrategy(
    lookback_period=126,  # 6 months
    holding_period=21,     # 1 month
    top_n=50
)
```

### 2. Mean Reversion Strategy

Long oversold stocks, short overbought stocks.

```python
from strategies.mean_reversion_strategy import MeanReversionStrategy

strategy = MeanReversionStrategy(
    lookback_period=20,
    entry_threshold=2.0,  # 2 std devs
    exit_threshold=0.5
)
```

### 3. Quality-Filtered Momentum Strategy

Applies momentum to high-quality stocks only. **Quality as a filter, not a score.**

**Strategy Logic**:

1. Calculate quality scores (ROE, Debt, Sales Growth, OPM)
2. Filter: Keep only quality_score > 50 (top 50%)
3. Apply 20-day momentum on quality stocks
4. Select top 5 by momentum
5. Rebalance every 20 days

```python
from strategies.quality_momentum_strategy import QualityMomentumStrategy

strategy = QualityMomentumStrategy(
    quality_threshold=50,    # Top 50% by quality
    momentum_lookback=20,    # 20-day momentum
    rebalance_period=20,     # Rebalance every 20 days
    top_n=5,                 # Hold 5 stocks
    universe='nifty150midcap'
)

# Generate signals
df_prices, df_financials = strategy.load_data()
signals = strategy.generate_signals(df_prices, df_financials)
```

**Quality Score Formula**:

```
quality_score = 0.30×ROE + 0.25×(1-Debt) + 0.25×Sales_Growth + 0.20×OPM
(All metrics converted to percentile ranks 0-100)
```

## ⚖️ Risk Management

### Volatility Targeting

Adjusts position sizes based on portfolio volatility.

```python
from risk.volatility_targeting import VolatilityTargeting

vol_target = VolatilityTargeting(
    target_vol=0.15,  # 15% annual volatility
    lookback=60
)

adjusted_weights = vol_target.adjust_weights(weights, returns)
```

### Position Sizing

```python
from risk.risk_manager import RiskManager

risk_mgr = RiskManager(
    max_position_size=0.10,  # 10% max per position
    max_sector_exposure=0.30  # 30% max per sector
)
```

## 📈 Backtesting

```python
from backtest.backtester import Backtester
from strategies.momentum_strategy import MomentumStrategy

strategy = MomentumStrategy()
backtester = Backtester(strategy, start_date='2020-01-01', end_date='2024-01-01')

results = backtester.run()
print(f"Total Return: {results['total_return']:.2%}")
print(f"Sharpe Ratio: {results['sharpe_ratio']:.2f}")
```

## 🔄 Live Trading

```bash
# Configure strategy in live_trading/strategy_config.yaml
# Then run:
python live_trading/daily_runner.py
```

## 📚 Documentation

Comprehensive documentation in `/docs`:

- **[Quick Start Guide](docs/QUICK_START.md)** - Get started in 5 minutes
- **[Data Pipeline Guide](docs/DATA_PIPELINE.md)** - Complete data pipeline documentation
- **[Adding New Strategies](docs/ADDING_NEW_STRATEGIES.md)** - Strategy development guide
- **[Mean Reversion Strategy](docs/MEAN_REVERSION_STRATEGY.md)** - Mean reversion details
- **[Volatility Targeting](docs/VOLATILITY_TARGETING_GUIDE.md)** - Vol targeting implementation
- **[Architecture Overview](docs/ARCHITECTURE.md)** - System architecture and design

Module-specific documentation:

- `data/README.md` - Data directory overview

## 🧪 Testing

All tests are organized in `{module}/tests/` subdirectories:

```bash
# Test data pipeline
python data/tests/test_universal_system.py
python data/tests/test_financial_cleaner.py
python data/tests/test_quality_calculator.py

# Test strategies
python strategies/tests/test_momentum.py
python strategies/tests/test_mean_reversion.py

# Test risk management
python risk/tests/test_risk_manager.py

# Test backtesting
python backtest/tests/test_backtest.py
python backtest/tests/test_vol_targeting.py

# Test portfolio
python portfolio/tests/test_portfolio_backtest.py

# Test execution
python execution/tests/test_order_executor.py
```

## 🛠️ Configuration

### Stock Universes

Configure in `data/universe_config.py`:

- NIFTY 200
- NIFTY Midcap 150
- Custom universes

### Strategy Parameters

Edit strategy config files in respective directories.

## 📊 Performance Monitoring

Check `research/` directory for:

- Strategy optimization results
- Walk-forward test results
- Performance analysis

## 🔐 Zerodha Integration

Configure credentials in `execution/zerodha_config.py` for live trading.

## 📝 License

Private use only.

## 🤝 Contributing

This is a private trading system. Contact owner for access.

---

**Last Updated**: February 2025

## Recent Changes

**Repository Reorganization (Feb 2025)**:

- ✅ Consolidated documentation from 12+ scattered files into `/docs` directory
- ✅ Organized all tests into `{module}/tests/` subdirectories
- ✅ Removed duplicate/redundant files (19 files cleaned)
- ✅ Simplified data pipeline to universal\_\* pattern
- ✅ Created comprehensive architecture documentation
- ✅ All tests verified working after reorganization
