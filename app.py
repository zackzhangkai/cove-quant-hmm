"""
Streamlit Web 交互入口
提供市场状态识别的可视化交互界面
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 设置页面配置
st.set_page_config(
    page_title="HMM 市场状态识别系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义 CSS
st.markdown("""
    <style>
    .main {
        background-color: #0e1117;
    }
    .stApp {
        background-color: #0e1117;
    }
    </style>
    """, unsafe_allow_html=True)


@st.cache_data(show_spinner="正在加载数据...")
def load_data(ticker: str, years: int):
    """加载数据并构建特征"""
    from data_loader import DataLoader
    loader = DataLoader(ticker)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365 * years)
    data = loader.fetch_data(
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d')
    )
    return loader.build_features(data), loader


@st.cache_data(show_spinner="正在训练模型...")
def run_backtest(_df, train_ratio: float):
    """运行回测（使用下划线前缀避免缓存哈希）"""
    from backtester import Backtester
    backtester = Backtester()
    return backtester.run_backtest(_df, train_ratio=train_ratio)


def get_state_color(state: str) -> str:
    """获取状态对应的颜色"""
    colors = {
        'Bull': '#00FF9D',    # 亮绿色 - 牛市
        'Bear': '#FF4B4B',    # 红色 - 熊市
        'Range': '#FFD93D'    # 黄色 - 震荡市
    }
    return colors.get(state, '#888888')


def get_state_chinese(state: str) -> str:
    """状态名称中文化"""
    names = {
        'Bull': '牛市',
        'Bear': '熊市',
        'Range': '震荡市'
    }
    return names.get(state, state)


def main():
    st.title("📊 HMM 隐马尔可夫模型 - AI 市场状态识别系统")
    st.markdown("---")

    # 侧边栏配置
    st.sidebar.header("⚙️ 参数配置")

    # 标的选择
    ticker_options = {
        'SPY': '标普500 ETF',
        'QQQ': '纳斯达克100 ETF',
        'AAPL': '苹果公司',
        'MSFT': '微软',
        'GOOGL': '谷歌',
        'TSLA': '特斯拉',
        'BTC-USD': '比特币'
    }
    ticker = st.sidebar.selectbox(
        "选择交易标的",
        options=list(ticker_options.keys()),
        format_func=lambda x: f"{x} - {ticker_options[x]}"
    )

    # 时间周期
    years = st.sidebar.slider("历史数据年限", min_value=1, max_value=10, value=5)

    # 训练集比例
    train_ratio = st.sidebar.slider(
        "训练集比例",
        min_value=0.5,
        max_value=0.9,
        value=0.7,
        help="剩余数据用于测试回测"
    )

    st.sidebar.markdown("---")
    st.sidebar.info("""
    **模型说明：**
    - 采用 Gaussian HMM 无监督学习
    - 自动识别 3 种市场状态：牛市、熊市、震荡市
    - 特征：对数收益、ATR、高低价差、成交量变化、RSI
    """)

    # 加载数据
    try:
        with st.spinner("正在获取市场数据..."):
            df, loader = load_data(ticker, years)

        # 训练模型并回测
        with st.spinner("正在训练 HMM 模型..."):
            results = run_backtest(df, train_ratio=train_ratio)

        # 绩效指标展示
        st.header("📈 策略绩效指标")

        col1, col2, col3, col4 = st.columns(4)
        metrics = results['metrics']

        with col1:
            st.metric(
                "年化收益率",
                f"{metrics['annual_return']:.2%}",
                delta=f"Alpha: {metrics['alpha']:.2%}"
            )

        with col2:
            st.metric(
                "最大回撤",
                f"{metrics['max_drawdown']:.2%}",
                delta="风险指标"
            )

        with col3:
            st.metric(
                "夏普比率",
                f"{metrics['sharpe_ratio']:.2f}",
                delta="风险调整后收益"
            )

        with col4:
            st.metric(
                "胜率",
                f"{metrics['win_rate']:.2%}",
                delta=f"盈亏比: {metrics['profit_factor']:.2f}"
            )

        st.markdown("---")

        # 创建图表
        st.header("📉 市场状态与策略表现")

        # 创建子图
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.08,
            subplot_titles=(
                f'{ticker} K线图与市场状态识别',
                '策略净值 vs 基准净值对比'
            ),
            row_heights=[0.6, 0.4]
        )

        # 1. K线图
        test_dates = results['dates']
        test_prices = results['prices']
        market_states = results['market_states']

        # 添加 K 线
        test_data = df.loc[test_dates]
        fig.add_trace(
            go.Candlestick(
                x=test_dates,
                open=test_data['Open'],
                high=test_data['High'],
                low=test_data['Low'],
                close=test_data['Close'],
                name='K线',
                increasing_line_color='#00FF9D',
                decreasing_line_color='#FF4B4B'
            ),
            row=1,
            col=1
        )

        # 添加状态色带（背景色）
        unique_states = list(set(market_states))
        for state in unique_states:
            state_indices = [i for i, s in enumerate(market_states) if s == state]
            if state_indices:
                for idx in state_indices:
                    date = test_dates[idx]
                    color = get_state_color(state)
                    fig.add_vrect(
                        x0=date - pd.Timedelta(hours=12),
                        x1=date + pd.Timedelta(hours=12),
                        fillcolor=color,
                        opacity=0.2,
                        layer="below",
                        line_width=0,
                        row=1,
                        col=1
                    )

        # 添加状态标记点
        state_colors = [get_state_color(s) for s in market_states]
        fig.add_trace(
            go.Scatter(
                x=test_dates,
                y=test_prices,
                mode='markers',
                marker=dict(size=6, color=state_colors, opacity=0.8),
                name='市场状态',
                hovertext=[get_state_chinese(s) for s in market_states]
            ),
            row=1,
            col=1
        )

        # 2. 净值曲线对比
        benchmark_curve = results['benchmark_curve']
        strategy_curve = results['strategy_curve']

        fig.add_trace(
            go.Scatter(
                x=test_dates,
                y=benchmark_curve,
                mode='lines',
                name='买入持有 (基准)',
                line=dict(color='#888888', width=2, dash='dash')
            ),
            row=2,
            col=1
        )

        fig.add_trace(
            go.Scatter(
                x=test_dates,
                y=strategy_curve,
                mode='lines',
                name='HMM 策略',
                line=dict(color='#00BFFF', width=3)
            ),
            row=2,
            col=1
        )

        # 更新布局
        fig.update_layout(
            height=800,
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#ffffff'),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )

        fig.update_xaxes(rangeslider_visible=False, row=1, col=1)
        fig.update_yaxes(title_text='价格 ($)', row=1, col=1)
        fig.update_yaxes(title_text='归一化净值', row=2, col=1)

        st.plotly_chart(fig, use_container_width=True)

        st.markdown("---")

        # 状态分布统计
        st.header("📊 市场状态分布统计")

        col1, col2 = st.columns([1, 1.5])

        with col1:
            state_counts = {}
            for state in ['Bull', 'Bear', 'Range']:
                state_counts[state] = market_states.count(state)

            # 状态分布图
            pie_fig = go.Figure(data=[go.Pie(
                labels=[get_state_chinese(s) for s in state_counts.keys()],
                values=list(state_counts.values()),
                hole=0.4,
                marker=dict(colors=[get_state_color(s) for s in state_counts.keys()])
            )])

            pie_fig.update_layout(
                title='各市场状态占比',
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#ffffff'),
                height=400
            )

            st.plotly_chart(pie_fig, use_container_width=True)

        with col2:
            st.subheader("状态详细统计")

            for state in ['Bull', 'Bear', 'Range']:
                count = state_counts[state]
                percentage = count / len(market_states) * 100
                color = get_state_color(state)

                st.markdown(f"""
                <div style="padding: 15px; border-radius: 10px; margin-bottom: 10px; background-color: {color}20;">
                    <h4 style="color: {color}; margin: 0;">{get_state_chinese(state)}</h4>
                    <p style="margin: 5px 0;">天数: <strong>{count}</strong> ({percentage:.1f}%)</p>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")

        # 当前状态预测
        st.header("🎯 当前市场状态预测")

        latest_state = market_states[-1]
        latest_date = test_dates[-1]
        latest_probs = results['state_probabilities'][-1]

        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"""
            <div style="text-align: center; padding: 30px; border-radius: 15px; background-color: {get_state_color(latest_state)}30; border: 2px solid {get_state_color(latest_state)};">
                <h2 style="color: {get_state_color(latest_state)}; margin: 0;">{get_state_chinese(latest_state)}</h2>
                <p style="margin: 10px 0; font-size: 18px;">最新市场状态</p>
                <p style="color: #888;">更新日期: {latest_date.strftime('%Y-%m-%d')}</p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.subheader("各状态概率分布")

            sorted_probs = sorted(
                enumerate(latest_probs),
                key=lambda x: x[1],
                reverse=True
            )

            for idx, prob in sorted_probs:
                state_name = list(set(market_states))[idx] if idx < len(set(market_states)) else f"状态{idx}"
                bar_color = get_state_color(state_name)

                st.markdown(f"""
                <div style="margin-bottom: 15px;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                        <span style="font-weight: bold; color: {bar_color};">{get_state_chinese(state_name) if state_name in ['Bull', 'Bear', 'Range'] else state_name}</span>
                        <span>{prob:.2%}</span>
                    </div>
                    <div style="background-color: #333; border-radius: 10px; height: 20px; overflow: hidden;">
                        <div style="width: {prob*100}%; height: 100%; background-color: {bar_color}; border-radius: 10px;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"发生错误: {str(e)}")
        st.exception(e)

    # 页脚
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 20px;">
        <p>🤖 cove-quant-hmm | HMM AI Market State Recognition System</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
