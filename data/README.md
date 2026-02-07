# Data Directory

Data pipelines for price (OHLCV) and fundamental (financial metrics) data.

## Structure

```
data/
├── Price Data (OHLCV)
│   ├── universal_data_fetcher.py       # Fetch price data from yfinance
│   ├── universal_data_cleaner.py       # Clean and add technical indicators
│   ├── universal_incremental_updater.py # Daily incremental updates
│   └── universal_pipeline.py           # Complete pipeline (fetch + clean)
│
├── Fundamental Data (Financial Metrics)
│   ├── financial_data_fetcher.py       # Fetch from screener.in
│   ├── financial_data_cleaner.py       # Clean and calculate TTM metrics
│   ├── financial_incremental_updater.py # Quarterly updates
│   └── quality_score_calculator.py     # Calculate quality scores (on-demand)
│
├── Configuration
│   ├── universe_config.py              # Universe configuration
│   └── universes/                      # Stock universe definitions
│       ├── nifty200/
│       └── nifty150midcap/
│
├── Storage
│   ├── data/                           # Price data storage
│   │   ├── raw/
│   │   └── clean/
│   └── financials/                     # Fundamental data storage
│       ├── raw/
│       └── clean/
│
└── Tests
    ├── test_universal_system.py        # Price pipeline tests
    ├── test_financial_cleaner.py       # Fundamental pipeline tests
    ├── test_quality_calculator.py      # Quality scoring tests
    └── test_latest_date.py             # Utility tests
```

## Quick Commands

### Price Data

```bash
# Fetch all price data (first time)
python universal_pipeline.py --universe nifty200

# Daily update
python universal_incremental_updater.py --universe nifty200

# Force refresh
python universal_pipeline.py --universe nifty200 --force
```

**Output**: `data/data/clean/nifty200_clean.csv`

### Fundamental Data

```bash
# Fetch all fundamental data (first time, ~15 min)
python financial_incremental_updater.py --universe nifty200 --force

# Quarterly update (auto-detects if needed)
python financial_incremental_updater.py --universe nifty200

# Calculate quality scores (on-demand)
python quality_score_calculator.py
```

**Output**: `data/financials/clean/nifty200_quality_metrics_current.csv`

## Data Files

### Price Data Output

**File**: `data/data/clean/{universe}_clean.csv`

Contains: date, Symbol, open, high, low, close, volume, returns, technical indicators (SMAs, momentum, volatility)

### Fundamental Data Output

**File**: `data/financials/clean/{universe}_quality_metrics_current.csv`

Contains ALL financial metrics:

- Revenue (TTM, growth rates)
- Profit (TTM, growth rates)
- Margins (operating, profit)
- Balance sheet (ROE, ROCE, debt-to-equity)
- Other metrics (interest coverage, etc.)

Quality scores are calculated on-demand using `quality_score_calculator.py`.

## Testing

```bash
# Test price pipeline
python test_universal_system.py

# Test fundamental pipeline
python test_financial_cleaner.py
python test_quality_calculator.py
```

## Documentation

See `/docs/DATA_PIPELINE.md` for complete documentation.

## Adding New Universes

1. Create directory: `universes/{name}/`
2. Add constituents file
3. Update `universe_config.py`

See existing universes for examples.
