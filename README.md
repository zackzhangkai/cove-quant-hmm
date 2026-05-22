# cove-quant-hmm

> 基于隐马尔可夫模型 (HMM) 的 AI 市场状态识别量化交易系统

## 项目简介

cove-quant-hmm 是一个利用隐马尔可夫模型进行无监督市场状态分类的量化交易系统。系统能够自动识别牛市、熊市和震荡市三种市场状态，并结合技术指标生成交易信号，包含完整的数据获取、模型训练、策略回测和可视化交互界面。

### 核心特性

- **无监督学习**: 使用 Gaussian HMM 自动识别市场状态，无需人工标注
- **多维度特征**: 综合对数收益率、ATR、高低价差、成交量变化、RSI 等指标
- **完整回测**: 内置回测引擎，支持 Alpha、最大回撤、夏普比率、胜率等多维度绩效评估
- **可视化交互**: Streamlit + Plotly 驱动的交互式 Web 界面，支持 K 线图、状态叠加、净值对比

## 目录结构

```
cove-quant-hmm/
├── data_loader.py      # 数据加载与特征工程模块
├── backtester.py       # HMM 模型训练与回测引擎
├── app.py              # Streamlit Web 交互入口
├── requirements.txt    # Python 依赖清单
├── README.md          # 项目说明文档
└── docs/
    ├── architecture.md  # 系统架构设计文档
    └── deployment.md    # 部署说明文档
```

## 技术栈

| 模块 | 技术选型 | 用途 |
|------|---------|------|
| **数据层** | yfinance | Yahoo Finance 市场数据获取 |
| **算法层** | hmmlearn, numpy, pandas | HMM 模型训练与状态识别 |
| **技术指标** | ta | 金融技术指标计算 |
| **可视化** | Streamlit, Plotly | Web 交互界面与图表渲染 |
| **回测** | 自研引擎 | 策略绩效评估与分析 |

## 快速开始

### 环境要求

- Python 3.10+
- pip 包管理器

### 安装与运行

#### 方式一：使用 venv 虚拟环境（推荐）

```bash
# 1. 克隆或下载项目
git clone https://github.com/zackzhangkai/cove-quant-hmm.git
cd cove-quant-hmm

# 2. 创建虚拟环境
python -m venv .venv

# 3. 激活虚拟环境 (Linux/macOS)
source .venv/bin/activate

# 3. 激活虚拟环境 (Windows PowerShell)
.venv\Scripts\Activate.ps1

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动 Web 应用
streamlit run app.py
```

#### 方式二：直接使用系统 Python

```bash
# 安装依赖
pip install -r requirements.txt

# 启动应用
streamlit run app.py
```

启动成功后，浏览器会自动打开 http://localhost:8501，即可使用交易系统。

### 使用说明

1. 在左侧侧边栏选择交易标的（SPY、QQQ、AAPL、MSFT 等）
2. 调整历史数据年限和训练集比例
3. 系统自动加载数据、训练 HMM 模型并执行回测
4. 查看绩效指标、K 线状态图、净值对比曲线
5. 获取当前市场状态预测和概率分布

## 核心功能模块

### 1. 数据加载与特征工程 (data_loader.py)

- 从 Yahoo Finance 获取 OHLCV 历史数据
- 构建多维特征矩阵：对数收益、ATR、高低价差、成交量变化、RSI
- 移动平均线偏离度计算

### 2. HMM 模型与回测引擎 (backtester.py)

- GaussianHMM 无监督状态分类
- 自动状态映射：牛市（高收益）、熊市（高亏损）、震荡市（低波动）
- 多维度绩效指标计算（年化收益、最大回撤、夏普比率、胜率、盈亏比）

### 3. Web 交互界面 (app.py)

- Plotly 交互式 K 线图
- 市场状态色带叠加
- 策略净值 vs 基准净值对比曲线
- 实时状态概率分布展示
- 绩效指标面板

## 交易信号规则

| 市场状态 | 交易信号 | 说明 |
|---------|---------|------|
| 牛市 (Bull) | +1 (做多) | 持有多头头寸 |
| 熊市 (Bear) | 0 (空仓) | 保守策略，规避下跌风险 |
| 震荡市 (Range) | 0 (空仓) | 等待明确趋势出现 |

## 文档

- [系统架构设计](docs/architecture.md) - 详细的模块划分与数据流说明
- [部署说明](docs/deployment.md) - 环境配置与 GitHub 自动化部署指南

## 开发计划

- [ ] 支持更多技术指标和特征组合
- [ ] 优化状态映射算法，支持动态状态数量
- [ ] 添加止损、止盈等风险管理功能
- [ ] 支持自定义策略配置和参数调优
- [ ] 实盘交易接口集成
- [ ] 多标的组合策略支持

## 许可证

MIT License

## 作者

cove - AI Market State Recognition System
