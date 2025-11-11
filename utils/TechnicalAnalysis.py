import logging
import pandas as pd
import numpy as np
import talib
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from mplfinance.original_flavor import candlestick_ohlc
from datetime import datetime, timedelta
import requests
import os
from PIL import Image
import io

class TechnicalAnalysis:
    def __init__(self):
        self.logger = logging.getLogger("technical-analysis")

    def fetch_historical_data(self, symbol, interval='4h', limit=100):
        """Fetch historical OHLCV data from Binance"""
        try:
            base_url = "https://api.binance.com/api/v3/klines"
            params = {
                'symbol': symbol.upper(),
                'interval': interval,
                'limit': limit
            }

            response = requests.get(base_url, params=params)
            response.raise_for_status()
            data = response.json()

            # Convert to DataFrame
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])

            # Convert types
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)

            df.set_index('timestamp', inplace=True)
            return df

        except Exception as e:
            self.logger.error(f"Error fetching data for {symbol}: {e}")
            return None

    def calculate_indicators(self, df):
        """Calculate technical indicators"""
        try:
            # Convert to numpy arrays for TA-Lib
            close = df['close'].values
            high = df['high'].values
            low = df['low'].values
            volume = df['volume'].values

            # MACD
            macd, macdsignal, macdhist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
            df['macd'] = macd
            df['macd_signal'] = macdsignal
            df['macd_hist'] = macdhist

            # RSI
            df['rsi'] = talib.RSI(close, timeperiod=14)

            # Bollinger Bands
            upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
            df['bb_upper'] = upper
            df['bb_middle'] = middle
            df['bb_lower'] = lower

            # Stochastic Oscillator
            slowk, slowd = talib.STOCH(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)
            df['stoch_k'] = slowk
            df['stoch_d'] = slowd

            # Moving Averages
            df['sma_20'] = talib.SMA(close, timeperiod=20)
            df['sma_50'] = talib.SMA(close, timeperiod=50)

            # Volume indicators
            df['volume_sma'] = talib.SMA(volume, timeperiod=20)

            return df

        except Exception as e:
            self.logger.error(f"Error calculating indicators: {e}")
            return df

    def detect_divergence(self, df):
        """Detect MACD and RSI divergence"""
        try:
            # MACD Divergence (simplified)
            price_trend = np.sign(df['close'].diff().rolling(5).sum())
            macd_trend = np.sign(df['macd'].diff().rolling(5).sum())

            df['macd_divergence'] = np.where(
                (price_trend > 0) & (macd_trend < 0), 'bullish_divergence',
                np.where((price_trend < 0) & (macd_trend > 0), 'bearish_divergence', 'none')
            )

            # RSI Divergence (simplified)
            rsi_trend = np.sign(df['rsi'].diff().rolling(5).sum())

            df['rsi_divergence'] = np.where(
                (price_trend > 0) & (rsi_trend < 0), 'bullish_divergence',
                np.where((price_trend < 0) & (rsi_trend > 0), 'bearish_divergence', 'none')
            )

            return df

        except Exception as e:
            self.logger.error(f"Error detecting divergence: {e}")
            return df

    def generate_signals(self, df):
        """Generate buy/sell signals"""
        try:
            signals = []

            # MACD crossover signals
            macd_cross_up = (df['macd'] > df['macd_signal']) & (df['macd'].shift(1) <= df['macd_signal'].shift(1))
            macd_cross_down = (df['macd'] < df['macd_signal']) & (df['macd'].shift(1) >= df['macd_signal'].shift(1))

            # RSI signals
            rsi_oversold = df['rsi'] < 30
            rsi_overbought = df['rsi'] > 70

            # Bollinger Band signals
            bb_lower_touch = df['low'] <= df['bb_lower']
            bb_upper_touch = df['high'] >= df['bb_upper']

            # Stochastic signals
            stoch_oversold = df['stoch_k'] < 20
            stoch_overbought = df['stoch_k'] > 80

            # Generate signal summary
            latest = df.iloc[-1]

            signal_summary = {
                'macd_signal': 'bullish' if macd_cross_up.iloc[-1] else 'bearish' if macd_cross_down.iloc[-1] else 'neutral',
                'rsi_level': 'oversold' if latest['rsi'] < 30 else 'overbought' if latest['rsi'] > 70 else 'neutral',
                'bb_position': 'lower_band' if bb_lower_touch.iloc[-1] else 'upper_band' if bb_upper_touch.iloc[-1] else 'middle',
                'stoch_level': 'oversold' if latest['stoch_k'] < 20 else 'overbought' if latest['stoch_k'] > 80 else 'neutral',
                'trend': 'bullish' if latest['close'] > latest['sma_20'] else 'bearish'
            }

            return signal_summary

        except Exception as e:
            self.logger.error(f"Error generating signals: {e}")
            return {}

    def create_chart(self, df, symbol):
        """Create candlestick chart with indicators"""
        try:
            # Create figure with subplots
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10),
                                                gridspec_kw={'height_ratios': [3, 1, 1]})

            # Convert data for candlestick
            df_plot = df.copy()
            df_plot['date'] = mdates.date2num(df_plot.index)

            # Candlestick chart
            candlestick_ohlc(ax1, df_plot[['date', 'open', 'high', 'low', 'close']].values,
                           width=0.6, colorup='green', colordown='red', alpha=0.8)

            # Add Bollinger Bands
            ax1.plot(df_plot['date'], df_plot['bb_upper'], 'b--', alpha=0.7, label='BB Upper')
            ax1.plot(df_plot['date'], df_plot['bb_middle'], 'b-', alpha=0.7, label='BB Middle')
            ax1.plot(df_plot['date'], df_plot['bb_lower'], 'b--', alpha=0.7, label='BB Lower')

            # Add Moving Averages
            ax1.plot(df_plot['date'], df_plot['sma_20'], 'orange', label='SMA 20')
            ax1.plot(df_plot['date'], df_plot['sma_50'], 'purple', label='SMA 50')

            ax1.set_title(f'{symbol} - 4H Technical Analysis')
            ax1.legend()
            ax1.grid(True, alpha=0.3)

            # MACD subplot
            ax2.plot(df_plot['date'], df_plot['macd'], 'blue', label='MACD')
            ax2.plot(df_plot['date'], df_plot['macd_signal'], 'red', label='Signal')
            ax2.bar(df_plot['date'], df_plot['macd_hist'], color='gray', alpha=0.5, label='Histogram')
            ax2.legend()
            ax2.grid(True, alpha=0.3)

            # RSI subplot
            ax3.plot(df_plot['date'], df_plot['rsi'], 'purple', label='RSI')
            ax3.axhline(y=70, color='red', linestyle='--', alpha=0.7)
            ax3.axhline(y=30, color='green', linestyle='--', alpha=0.7)
            ax3.fill_between(df_plot['date'], 30, 70, alpha=0.1, color='gray')
            ax3.legend()
            ax3.grid(True, alpha=0.3)

            # Format x-axis
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
            ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
            ax3.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))

            plt.tight_layout()

            # Save chart
            import tempfile
            import os
            temp_dir = tempfile.gettempdir()
            chart_path = os.path.join(temp_dir, f'{symbol}_ta_chart.png')
            plt.savefig(chart_path, dpi=100, bbox_inches='tight')
            plt.close()

            return chart_path

        except Exception as e:
            self.logger.error(f"Error creating chart: {e}")
            return None

    def analyze_asset(self, symbol):
        """Complete technical analysis for an asset"""
        try:
            # Fetch data
            df = self.fetch_historical_data(symbol, interval='4h', limit=100)
            if df is None or len(df) < 50:
                return None, "Insufficient data for analysis"

            # Calculate indicators
            df = self.calculate_indicators(df)

            # Detect divergence
            df = self.detect_divergence(df)

            # Generate signals
            signals = self.generate_signals(df)

            # Create chart
            chart_path = self.create_chart(df, symbol)

            # Generate analysis summary
            latest = df.iloc[-1]
            prev = df.iloc[-2]

            analysis = f"""
📊 *{symbol} Technical Analysis (4H)*

💰 *Price:* ${latest['close']:.4f}
📈 *Change:* {((latest['close'] - prev['close']) / prev['close'] * 100):.2f}%

🎯 *Signals:*
• MACD: {signals.get('macd_signal', 'neutral').title()}
• RSI: {signals.get('rsi_level', 'neutral').title()} ({latest['rsi']:.1f})
• BB: {signals.get('bb_position', 'middle').replace('_', ' ').title()}
• Stoch: {signals.get('stoch_level', 'neutral').title()} ({latest['stoch_k']:.1f})
• Trend: {signals.get('trend', 'neutral').title()}

📉 *Key Levels:*
• BB Upper: ${latest['bb_upper']:.4f}
• BB Lower: ${latest['bb_lower']:.4f}
• SMA 20: ${latest['sma_20']:.4f}
• SMA 50: ${latest['sma_50']:.4f}

⚡ *Volume:* {latest['volume']:.0f} ({'Above' if latest['volume'] > latest['volume_sma'] else 'Below'} avg)
"""

            return chart_path, analysis

        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            return None, f"Analysis failed: {str(e)}"
