"""
回测引擎与 HMM 模型训练模块
负责无监督市场状态分类、策略回测与绩效评估
"""

import numpy as np
import pandas as pd
from hmmlearn import hmm
from typing import Tuple, Dict, Any
import warnings
warnings.filterwarnings('ignore')


class HMMMarketClassifier:
    """基于 HMM 的市场状态分类器"""

    def __init__(self, n_states: int = 3, random_state: int = 42):
        """
        初始化 HMM 分类器

        Args:
            n_states: 隐藏状态数量，默认为 3（牛市、熊市、震荡市）
            random_state: 随机种子
        """
        self.n_states = n_states
        self.random_state = random_state
        self.model = None
        self.state_mapping = {}  # 状态到市场类型的映射

    def train(self, features: np.ndarray) -> None:
        """
        训练高斯 HMM 模型

        Args:
            features: 特征矩阵，形状为 (n_samples, n_features)
        """
        self.model = hmm.GaussianHMM(
            n_components=self.n_states,
            covariance_type="full",
            n_iter=1000,
            random_state=self.random_state
        )

        self.model.fit(features)

    def predict_states(self, features: np.ndarray) -> np.ndarray:
        """
        预测每个时间点的隐藏状态

        Args:
            features: 特征矩阵

        Returns:
            状态序列
        """
        if self.model is None:
            raise ValueError("模型尚未训练，请先调用 train() 方法")

        return self.model.predict(features)

    def get_state_probabilities(self, features: np.ndarray) -> np.ndarray:
        """
        获取每个状态的概率

        Args:
            features: 特征矩阵

        Returns:
            状态概率矩阵
        """
        if self.model is None:
            raise ValueError("模型尚未训练，请先调用 train() 方法")

        return self.model.predict_proba(features)

    def map_states_to_market(self, states: np.ndarray, prices: pd.Series) -> Dict[int, str]:
        """
        将 HMM 状态映射到市场类型（牛市、熊市、震荡市）

        基于每个状态下的平均收益率进行映射：
        - 高正收益 -> 牛市
        - 高负收益 -> 熊市
        - 接近零收益 -> 震荡市

        Args:
            states: 状态序列
            prices: 价格序列

        Returns:
            状态到市场类型的映射字典
        """
        returns = prices.pct_change().dropna()

        # 确保长度匹配
        min_len = min(len(states), len(returns))
        states = states[-min_len:]
        returns = returns[-min_len:]

        state_returns = {}
        for state in range(self.n_states):
            state_mask = states == state
            if state_mask.sum() > 0:
                state_returns[state] = returns[state_mask].mean()
            else:
                state_returns[state] = 0

        # 按平均收益率排序
        sorted_states = sorted(state_returns.items(), key=lambda x: x[1], reverse=True)

        # 映射到市场类型
        state_names = ['Bull', 'Bear', 'Range']
        if self.n_states == 4:
            state_names = ['Strong Bull', 'Weak Bull', 'Weak Bear', 'Strong Bear']

        mapping = {}
        for i, (state, _) in enumerate(sorted_states):
            mapping[state] = state_names[min(i, len(state_names) - 1)]

        self.state_mapping = mapping
        return mapping

    def get_market_states(self, states: np.ndarray) -> list:
        """
        将状态序列转换为市场状态名称

        Args:
            states: 状态序列

        Returns:
            市场状态名称列表
        """
        if not self.state_mapping:
            raise ValueError("状态映射尚未建立，请先调用 map_states_to_market() 方法")

        return [self.state_mapping.get(state, 'Unknown') for state in states]


class Backtester:
    """策略回测引擎"""

    def __init__(self, initial_capital: float = 100000.0):
        """
        初始化回测引擎

        Args:
            initial_capital: 初始资金
        """
        self.initial_capital = initial_capital
        self.classifier = HMMMarketClassifier(n_states=3)

    def generate_signals(self, market_states: list) -> np.ndarray:
        """
        根据市场状态生成交易信号

        信号规则:
        - Bull (牛市): 持有多头 (+1)
        - Bear (熊市): 持有空头 (-1) 或空仓 (0)
        - Range (震荡市): 空仓 (0) 或均值回归策略

        Args:
            market_states: 市场状态列表

        Returns:
            交易信号序列 (+1: 做多, 0: 空仓, -1: 做空)
        """
        signals = []
        for state in market_states:
            if state == 'Bull':
                signals.append(1)
            elif state == 'Bear':
                signals.append(0)  # 保守策略：熊市空仓
            else:  # Range
                signals.append(0)

        return np.array(signals)

    def run_backtest(self, df: pd.DataFrame, train_ratio: float = 0.7) -> Dict[str, Any]:
        """
        执行完整的回测流程

        Args:
            df: 包含特征和价格的 DataFrame
            train_ratio: 训练集比例

        Returns:
            包含回测结果的字典
        """
        # 准备数据
        from data_loader import DataLoader
        loader = DataLoader()
        features = loader.get_hmm_features(df)
        prices = df['Close']

        # 划分训练集和测试集
        split_idx = int(len(df) * train_ratio)
        train_features = features[:split_idx]
        test_features = features[split_idx:]
        train_prices = prices[:split_idx]
        test_prices = prices[split_idx:]
        test_dates = df.index[split_idx:]

        # 训练 HMM 模型
        self.classifier.train(train_features)

        # 预测状态
        train_states = self.classifier.predict_states(train_features)
        test_states = self.classifier.predict_states(test_features)

        # 映射状态到市场类型
        self.classifier.map_states_to_market(train_states, train_prices)
        market_states = self.classifier.get_market_states(test_states)

        # 生成交易信号
        signals = self.generate_signals(market_states)

        # 计算策略收益
        returns = test_prices.pct_change().fillna(0).values
        strategy_returns = signals[:-1] * returns[1:]  # 信号滞后一期

        # 计算净值曲线
        benchmark_curve = (1 + returns).cumprod()
        strategy_curve = np.zeros_like(returns)
        strategy_curve[0] = 1
        for i in range(1, len(strategy_curve)):
            strategy_curve[i] = strategy_curve[i-1] * (1 + strategy_returns[i-1])

        # 计算绩效指标
        metrics = self.calculate_metrics(strategy_returns, returns)

        return {
            'dates': test_dates,
            'prices': test_prices.values,
            'states': test_states,
            'market_states': market_states,
            'signals': signals,
            'benchmark_curve': benchmark_curve,
            'strategy_curve': strategy_curve,
            'metrics': metrics,
            'state_probabilities': self.classifier.get_state_probabilities(test_features)
        }

    def calculate_metrics(self, strategy_returns: np.ndarray, benchmark_returns: np.ndarray) -> Dict[str, float]:
        """
        计算策略绩效指标

        Args:
            strategy_returns: 策略收益率序列
            benchmark_returns: 基准收益率序列

        Returns:
            包含各种绩效指标的字典
        """
        # 年化收益率
        annual_return = (1 + strategy_returns).prod() ** (252 / len(strategy_returns)) - 1

        # 年化波动率
        annual_vol = strategy_returns.std() * np.sqrt(252)

        # 夏普比率 (假设无风险利率为 0)
        sharpe_ratio = annual_return / annual_vol if annual_vol > 0 else 0

        # 最大回撤
        cumulative = (1 + strategy_returns).cumprod()
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()

        # Alpha (相对于基准)
        benchmark_annual = (1 + benchmark_returns).prod() ** (252 / len(benchmark_returns)) - 1
        alpha = annual_return - benchmark_annual

        # 胜率
        win_rate = (strategy_returns > 0).sum() / len(strategy_returns)

        # 盈亏比
        wins = strategy_returns[strategy_returns > 0]
        losses = strategy_returns[strategy_returns < 0]
        profit_factor = wins.sum() / abs(losses.sum()) if len(losses) > 0 and losses.sum() != 0 else float('inf')

        return {
            'annual_return': annual_return,
            'annual_volatility': annual_vol,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'alpha': alpha,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_trades': len(strategy_returns),
            'winning_trades': (strategy_returns > 0).sum(),
            'losing_trades': (strategy_returns < 0).sum()
        }


if __name__ == "__main__":
    # 测试代码
    from data_loader import DataLoader

    print("正在加载数据...")
    loader = DataLoader("SPY")
    df = loader.get_sample_data(years=5)

    print(f"数据形状: {df.shape}")
    print(f"训练 HMM 模型并执行回测...")

    backtester = Backtester(initial_capital=100000)
    results = backtester.run_backtest(df, train_ratio=0.7)

    print("\n回测绩效指标:")
    for key, value in results['metrics'].items():
        if key in ['annual_return', 'annual_volatility', 'max_drawdown', 'alpha']:
            print(f"  {key}: {value:.2%}")
        elif key in ['sharpe_ratio', 'profit_factor']:
            print(f"  {key}: {value:.2f}")
        elif key == 'win_rate':
            print(f"  {key}: {value:.2%}")
        else:
            print(f"  {key}: {value}")

    print(f"\n状态分布:")
    for state in ['Bull', 'Bear', 'Range']:
        count = results['market_states'].count(state)
        print(f"  {state}: {count} 天 ({count/len(results['market_states']):.1%})")
