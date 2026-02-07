"""
Mean Reversion Strategy - Short-term Oversold Bounce
Buy stocks that dropped sharply in recent days and hold for quick bounce
Based on hypothesis: Sharp drops tend to reverse within 3-7 days
"""

import pandas as pd
import numpy as np

class MeanReversionStrategy:
    def __init__(self, 
                 lookback_period=5,      # Days to measure drop (2-5 recommended)
                 top_n=10,               # Number of most oversold stocks to buy
                 min_drop_pct=0.05,      # Minimum % drop to qualify (e.g., 0.05 = 5%)
                 regime_filter=False,    # Enable market regime filter
                 regime_lookback=50,     # Days to measure market trend (SMA)
                 regime_type='sma'):     # 'sma' = price above/below moving average, 'momentum' = trend strength
        """
        Initialize short-term mean reversion strategy with regime filter
        
        Hypothesis: Stocks that fall sharply over 2-5 days tend to bounce back
        within the next 3-7 days, especially in mid-caps.
        
        Regime Filter: Only trade when market is in BULLISH regime.
        Mean reversion works best when overall market is trending up but individual
        stocks have short-term pullbacks. In bear markets, "oversold" stocks keep falling.
        
        Args:
            lookback_period: Days to measure price drop (2-5 recommended for short-term)
            top_n: Number of most oversold stocks to buy
            min_drop_pct: Minimum drop % to qualify as oversold (e.g., 0.05 = 5%)
            regime_filter: Enable/disable regime filter (False by default - filter didn't help)
            regime_lookback: Days for market trend calculation (e.g., 50-day SMA)
            regime_type: 'sma' = bullish when price > SMA, 'momentum' = bullish when trending up
        """
        self.lookback_period = lookback_period
        self.top_n = top_n
        self.min_drop_pct = min_drop_pct
        self.regime_filter = regime_filter
        self.regime_lookback = regime_lookback
        self.regime_type = regime_type
        
        regime_suffix = f"_Regime{regime_type.upper()}{regime_lookback}" if regime_filter else ""
        self.name = f"MeanReversion_{lookback_period}d_Drop{int(min_drop_pct*100)}pct_Top{top_n}{regime_suffix}"
        
    def _check_regime(self, data, date):
        """
        Check if market regime is BULLISH (favorable for mean reversion)
        
        CORRECT Regime Logic:
        - Calculate equal-weighted market index (average of all stocks)
        - Compare current market price vs moving average
        - BULLISH regime = market above its MA → trade mean reversion
        - BEARISH regime = market below its MA → sit in CASH (don't trade)
        
        Why this matters:
        - Mean reversion works in bull markets: oversold stocks bounce back
        - Mean reversion FAILS in bear markets: "oversold" stocks keep falling
        - This is about MARKET DIRECTION, not individual stock volatility
        
        Args:
            data: DataFrame with stock data
            date: Current date
            
        Returns:
            tuple: (is_bullish, market_position, reason)
        """
        if not self.regime_filter:
            return True, None, "Regime filter disabled"
        
        # Get data up to this date
        data_until_date = data[data['date'] <= date].copy()
        
        # Calculate equal-weighted market index (average close of all stocks each day)
        market_index = data_until_date.groupby('date')['close'].mean().reset_index()
        market_index.columns = ['date', 'market_close']
        market_index = market_index.sort_values('date')
        
        # Need enough data for moving average
        if len(market_index) < self.regime_lookback + 1:
            return False, None, "Insufficient data for regime calculation"
        
        # Get recent market data
        recent_market = market_index.tail(self.regime_lookback + 1).copy()
        
        # Current market price
        current_price = recent_market.iloc[-1]['market_close']
        
        if self.regime_type == 'sma':
            # Simple Moving Average approach
            # Bullish = current price ABOVE the moving average
            sma = recent_market['market_close'].iloc[:-1].mean()  # Exclude current day for SMA
            is_bullish = current_price > sma
            position_pct = ((current_price / sma) - 1) * 100
            reason = f"Market {'ABOVE' if is_bullish else 'BELOW'} {self.regime_lookback}D SMA ({position_pct:+.1f}%)"
            
        elif self.regime_type == 'momentum':
            # Momentum/Trend approach
            # Bullish = market trending up over lookback period
            price_start = recent_market.iloc[0]['market_close']
            price_end = recent_market.iloc[-1]['market_close']
            trend_pct = ((price_end / price_start) - 1) * 100
            is_bullish = trend_pct > 0  # Positive momentum = bullish
            reason = f"Market trend {trend_pct:+.1f}% over {self.regime_lookback}D ({'UP' if is_bullish else 'DOWN'})"
            position_pct = trend_pct
            
        else:
            # Default to always bullish if unknown type
            return True, 0, f"Unknown regime type: {self.regime_type}"
        
        return is_bullish, position_pct, reason
    
    def generate_signals(self, data, date):
        """
        Generate signals for a specific date with MARKET REGIME filter
        
        Strategy Logic:
        1. Check MARKET regime (bullish vs bearish) - if bearish, return CASH
        2. Calculate % price change over lookback_period for each stock
        3. Identify stocks that dropped >= min_drop_pct
        4. Rank by magnitude of drop (bigger drop = higher rank)
        5. Buy top N most oversold stocks with equal weight
        
        KEY INSIGHT: This is a MARKET filter, not a stock filter.
        We check if the OVERALL MARKET is bullish. If bearish, we don't trade AT ALL.
        
        Args:
            data: DataFrame with cleaned stock data
            date: Date to generate signals for
            
        Returns:
            DataFrame with Symbol, signal (0-1), drop_pct, and rank
        """
        # Check MARKET regime first - this determines if we trade at all
        is_bullish, market_position, regime_reason = self._check_regime(data, date)
        
        if not is_bullish:
            # BEARISH MARKET - sit in cash, don't trade any stocks
            # Return empty signals = 100% cash position
            return pd.DataFrame(columns=['Symbol', 'signal', 'drop_pct', 'rank'])
        
        # BULLISH MARKET - proceed with normal mean reversion trading
        # Get data up to and including this date
        data_until_date = data[data['date'] <= date].copy()
        
        # Calculate drops for each stock
        signals_list = []
        
        for symbol in data_until_date['Symbol'].unique():
            stock_data = data_until_date[data_until_date['Symbol'] == symbol].copy()
            
            # Need enough data for lookback
            if len(stock_data) < self.lookback_period + 1:
                continue
            
            # Get recent prices
            recent = stock_data.tail(self.lookback_period + 1)
            
            if len(recent) < self.lookback_period + 1:
                continue
            
            # Calculate price change over lookback period
            # price_N_days_ago -> price_today
            price_start = recent.iloc[0]['close']  # N days ago
            price_end = recent.iloc[-1]['close']   # Today
            
            # Skip if invalid prices
            if price_start <= 0 or price_end <= 0 or np.isnan(price_start) or np.isnan(price_end):
                continue
            
            # Calculate % drop (negative = price went down)
            pct_change = (price_end - price_start) / price_start
            
            # We want stocks that DROPPED (negative pct_change)
            # Only consider stocks that dropped more than min_drop_pct
            if pct_change < -self.min_drop_pct:
                signals_list.append({
                    'Symbol': symbol,
                    'drop_pct': pct_change * 100,  # Convert to percentage
                    'price_start': price_start,
                    'price_end': price_end
                })
        
        # Return empty if no oversold stocks
        if len(signals_list) == 0:
            return pd.DataFrame(columns=['Symbol', 'signal', 'drop_pct', 'rank'])
        
        # Convert to dataframe
        signals_df = pd.DataFrame(signals_list)
        
        # Rank by drop magnitude (most negative = biggest drop = rank 1)
        # Lower (more negative) drop_pct gets lower rank number
        signals_df['rank'] = signals_df['drop_pct'].rank(ascending=True, method='first')
        
        # Select top N most oversold stocks
        signals_df['signal'] = (signals_df['rank'] <= self.top_n).astype(int)
        
        # Equal weight for selected stocks
        signals_df['signal'] = signals_df['signal'] * (1.0 / self.top_n)
        
        # Prepare output
        output = signals_df[['Symbol', 'signal', 'drop_pct', 'rank']].copy()
        
        return output
    
    def backtest(self, data, start_date=None, end_date=None):
        """
        Run strategy over historical data
        
        Args:
            data: DataFrame with cleaned stock data
            start_date: Start date for backtest
            end_date: End date for backtest
            
        Returns:
            DataFrame with signals for each date
        """
        # Get all trading dates
        all_dates = sorted(data['date'].unique())
        
        # Filter dates if specified
        if start_date:
            all_dates = [d for d in all_dates if d >= pd.to_datetime(start_date)]
        if end_date:
            all_dates = [d for d in all_dates if d <= pd.to_datetime(end_date)]
        
        # Skip initial dates without enough data
        min_required_days = self.lookback_period + 50
        all_dates = all_dates[min_required_days:]
        
        print(f"\n{'='*60}")
        print(f"Backtesting {self.name}")
        print(f"Date range: {all_dates[0]} to {all_dates[-1]}")
        print(f"Total days: {len(all_dates)}")
        print(f"{'='*60}\n")
        
        # Generate signals for each date
        all_signals = []
        
        for i, date in enumerate(all_dates):
            if i % 50 == 0:
                print(f"Processing {i}/{len(all_dates)} days... ({date})")
            
            signals = self.generate_signals(data, date)
            signals['date'] = date
            all_signals.append(signals)
        
        # Combine all signals
        result = pd.concat(all_signals, ignore_index=True)
        
        print(f"\n✓ Backtest complete!")
        print(f"  Total signal rows: {len(result)}")
        print(f"  Dates processed: {len(all_dates)}")
        
        return result
    
    def get_summary(self, signals):
        """
        Get summary statistics of generated signals
        
        Args:
            signals: DataFrame from backtest()
            
        Returns:
            Dictionary with summary stats
        """
        total_signals = signals[signals['signal'] > 0]
        
        summary = {
            'strategy_name': self.name,
            'total_days': signals['date'].nunique(),
            'total_stock_picks': len(total_signals),
            'unique_stocks_picked': total_signals['Symbol'].nunique(),
            'avg_picks_per_day': len(total_signals) / signals['date'].nunique() if signals['date'].nunique() > 0 else 0,
            'top_5_most_picked': total_signals['Symbol'].value_counts().head(5).to_dict(),
            'avg_drop_pct': total_signals['drop_pct'].mean() if len(total_signals) > 0 else 0,
            'median_drop_pct': total_signals['drop_pct'].median() if len(total_signals) > 0 else 0,
            'max_drop_pct': total_signals['drop_pct'].min() if len(total_signals) > 0 else 0  # Most negative = biggest drop
        }
        
        return summary