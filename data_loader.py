"""
数据加载与特征工程模块
负责从 Yahoo Finance 获取市场数据，并构建 HMM 模型所需的特征向量
"""

import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta


class DataLoader:
    """市场数据加载器"""

    def __init__(self, ticker: str = "SPY"):
        """
        初始化数据加载器

        Args:
            ticker: 标的代码，默认为 SPY（标普500 ETF）
        """
        self.ticker = ticker
        self.data = None

    def fetch_data(self, start_date: str = None, end_date: str = None, period: str = "5y") -> pd.DataFrame:
        """
        从 Yahoo Finance 获取历史行情数据

        Args:
            start_date: 开始日期，格式 'YYYY-MM-DD'
            end_date: 结束日期，格式 'YYYY-MM-DD'
            period: 时间周期，当 start_date 未指定时使用

        Returns:
            包含 OHLCV 数据的 DataFrame
        """
        if start_date:
            self.data = yf.download(self.ticker, start=start_date, end=end_date, progress=False)
        else:
            self.data = yf.download(self.ticker, period=period, progress=False)

        # 确保索引是 datetime 类型
        self.data.index = pd.to_datetime(self.data.index)
        return self.data

    def build_features(self, data: pd.DataFrame = None) -> pd.DataFrame:
        """
        构建 HMM 模型所需的特征

        特征包括：
        1. 对数收益率 (Log Returns)
        2. 真实波幅 (ATR - Average True Range)
        3. 高低价差 (High-Low Range)
        4. 成交量变化率 (Volume Change)
        5. 相对强弱指标 (RSI)

        Args:
            data: 输入数据，默认为 self.data

        Returns:
            包含特征的 DataFrame
        """
        if data is None:
            data = self.data.copy()

        df = data.copy()

        # 1. 对数收益率
        df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))

        # 2. 真实波幅 (ATR)
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift(1))
        low_close = np.abs(df['Low'] - df['Close'].shift(1))
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['atr'] = true_range.rolling(window=14).mean()

        # 3. 高低价差百分比
        df['high_low_range'] = (df['High'] - df['Low']) / df['Close']

        # 4. 成交量变化率
        df['volume_change'] = df['Volume'].pct_change()

        # 5. 相对强弱指标 (RSI)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        # 6. 移动平均线偏离度
        df['sma_20'] = df['Close'].rolling(window=20).mean()
        df['sma_50'] = df['Close'].rolling(window=50).mean()
        df['price_to_sma20'] = (df['Close'] - df['sma_20']) / df['sma_20']
        df['sma20_to_sma50'] = (df['sma_20'] - df['sma_50']) / df['sma_50']

        # 移除包含 NaN 的行
        df = df.dropna()

        return df

    def get_hmm_features(self, df: pd.DataFrame) -> np.ndarray:
        """
        提取用于 HMM 训练的特征矩阵

        Args:
            df: 包含特征的 DataFrame

        Returns:
            HMM 特征矩阵
        """
        features = [
            'log_return',
            'high_low_range',
            'atr',
            'volume_change',
            'rsi'
        ]

        return df[features].values

    def get_sample_data(self, years: int = 5) -> pd.DataFrame:
        """
        获取最近 N 年的示例数据

        Args:
            years: 年数

        Returns:
            包含特征的 DataFrame
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365 * years)

        data = self.fetch_data(
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d')
        )

        return self.build_features(data)


if __name__ == "__main__":
    # 测试代码
    loader = DataLoader("SPY")
    df = loader.get_sample_data(years=3)
    print(f"数据形状: {df.shape}")
    print(f"日期范围: {df.index[0]} 至 {df.index[-1]}")
    print("\n特征列:")
    print(df.columns.tolist())
    print("\n前5行数据:")
    print(df.head())
