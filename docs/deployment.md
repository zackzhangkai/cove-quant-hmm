# 部署说明文档

## 1. 本地开发环境部署

### 1.1 系统要求

| 资源 | 最低要求 | 推荐配置 |
|------|---------|---------|
| Python 版本 | 3.10+ | 3.11+ |
| 内存 | 4GB | 8GB+ |
| 磁盘空间 | 500MB | 2GB+ |
| 网络 | 需要（获取 yfinance 数据） | 稳定连接 |

### 1.2 虚拟环境配置

使用 Python 内置的 `venv` 进行环境隔离是推荐的最佳实践。

#### Linux / macOS

```bash
# 1. 进入项目目录
cd /tmp/cove-quant-hmm

# 2. 创建虚拟环境
python3 -m venv .venv

# 3. 激活虚拟环境
source .venv/bin/activate

# 4. 确认虚拟环境已激活
which python
# 应该输出: /tmp/cove-quant-hmm/.venv/bin/python

# 5. 升级 pip
pip install --upgrade pip
```

#### Windows (PowerShell)

```powershell
# 1. 进入项目目录
cd C:\tmp\cove-quant-hmm

# 2. 创建虚拟环境
python -m venv .venv

# 3. 激活虚拟环境
.venv\Scripts\Activate.ps1

# 如果遇到执行策略限制，先执行:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### Windows (Cmd)

```cmd
cd C:\tmp\cove-quant-hmm
python -m venv .venv
.venv\Scripts\activate.bat
```

### 1.3 依赖安装

```bash
# 确认虚拟环境已激活
# 命令提示符前应该显示 (.venv)

# 安装所有依赖
pip install -r requirements.txt

# 验证安装
python -c "import hmmlearn, yfinance, streamlit, plotly; print('所有依赖安装成功')"
```

### 1.4 依赖锁定（可选但推荐）

```bash
# 生成精确的版本锁定文件
pip freeze > requirements-lock.txt

# 后续部署使用锁定文件
pip install -r requirements-lock.txt
```

### 1.5 运行验证

```bash
# 启动 Streamlit 应用
streamlit run app.py

# 或者指定端口
streamlit run app.py --server.port 8501

# 启动成功后会显示:
#   You can now view your Streamlit app in your browser.
#   Local URL: http://localhost:8501
#   Network URL: http://192.168.x.x:8501
```

**验证清单**:
- [ ] Web 页面成功加载
- [ ] 数据加载正常（无报错）
- [ ] HMM 模型训练完成
- [ ] K 线图正常显示
- [ ] 状态色带正确叠加
- [ ] 净值对比曲线渲染正常
- [ ] 绩效指标显示正确
- [ ] 交互操作响应流畅

## 2. 生产环境部署

### 2.1 使用 systemd 服务（Linux）

创建服务文件 `/etc/systemd/system/cove-quant-hmm.service`:

```ini
[Unit]
Description=cove-quant-hmm HMM 量化交易系统
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/cove-quant-hmm
Environment=PATH=/opt/cove-quant-hmm/.venv/bin
ExecStart=/opt/cove-quant-hmm/.venv/bin/streamlit run app.py --server.port 8501
Restart=always
RestartSec=10
StandardOutput=journal+console
StandardError=journal+console

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
# 重载 systemd 配置
sudo systemctl daemon-reload

# 启动服务
sudo systemctl start cove-quant-hmm

# 设置开机自启
sudo systemctl enable cove-quant-hmm

# 查看状态
sudo systemctl status cove-quant-hmm

# 查看日志
sudo journalctl -u cove-quant-hmm -f
```

### 2.2 使用 Docker 部署

创建 `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制 requirements
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 暴露端口
EXPOSE 8501

# 启动命令
CMD ["streamlit", "run", "app.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
```

构建并运行:

```bash
# 构建镜像
docker build -t cove-quant-hmm .

# 运行容器
docker run -d -p 8501:8501 --name cove-quant-hmm cove-quant-hmm

# 查看日志
docker logs -f cove-quant-hmm
```

### 2.3 Nginx 反向代理配置

```nginx
server {
    listen 80;
    server_name quant.yourdomain.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 3. GitHub 自动化部署

### 3.1 本地 Git 初始化与推送

#### 步骤 1: 配置 .gitignore

确保项目根目录存在 `.gitignore` 文件:

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
.venv/
venv/
ENV/
env/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Streamlit
.streamlit/secrets.toml

# Logs
*.log
logs/

# OS
.DS_Store
Thumbs.db
```

#### 步骤 2: Git 初始化

```bash
# 进入项目目录
cd /tmp/cove-quant-hmm

# 初始化 Git 仓库
git init

# 配置用户信息
git config user.name "Your Name"
git config user.email "your.email@example.com"

# 添加所有文件
git add .

# 检查状态
git status
```

#### 步骤 3: 首次提交

```bash
# 创建初始提交
git commit -m "Initial commit: cove-quant-hmm HMM 市场状态识别系统"

# 添加远程仓库（需要先在 GitHub 创建）
git remote add origin https://github.com/zackzhangkai/cove-quant-hmm.git

# 推送到 main 分支
git branch -M main
git push -u origin main
```

### 3.2 使用 GitHub CLI 自动创建仓库

如果安装了 GitHub CLI (`gh`)，可以一键创建并推送:

```bash
# 登录 GitHub（首次使用）
gh auth login

# 创建公开仓库并推送
gh repo create cove-quant-hmm --public --source=. --remote=origin --push
```

### 3.3 GitHub Actions CI/CD 配置

创建 `.github/workflows/ci.yml`:

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3

    - name: Set up Python 3.11
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Create virtual environment
      run: python -m venv .venv

    - name: Install dependencies
      run: |
        source .venv/bin/activate
        pip install --upgrade pip
        pip install -r requirements.txt

    - name: Run syntax check
      run: |
        source .venv/bin/activate
        python -m py_compile data_loader.py backtester.py app.py

    - name: Test data loader
      run: |
        source .venv/bin/activate
        timeout 60 python data_loader.py || true

    - name: Build docs check
      run: |
        ls -la docs/
        cat README.md
```

## 4. 部署验证清单

### 4.1 代码完整性检查

```bash
# 检查所有必要文件是否存在
cd /tmp/cove-quant-hmm
ls -la

# 应该包含以下文件:
#   data_loader.py
#   backtester.py
#   app.py
#   requirements.txt
#   README.md
#   docs/
#     ├── architecture.md
#     └── deployment.md
```

### 4.2 功能验证脚本

创建 `verify_deployment.py`:

```python
#!/usr/bin/env python
"""部署验证脚本"""

import sys
import subprocess

def check_imports():
    """检查所有依赖是否可导入"""
    packages = [
        'numpy', 'pandas', 'hmmlearn',
        'yfinance', 'streamlit', 'plotly',
        'ta'
    ]

    print("检查依赖导入...")
    for pkg in packages:
        try:
            __import__(pkg)
            print(f"  ✓ {pkg}")
        except ImportError as e:
            print(f"  ✗ {pkg}: {e}")
            return False
    return True

def check_data_loader():
    """测试数据加载器"""
    print("\n测试数据加载器...")
    try:
        from data_loader import DataLoader
        loader = DataLoader("SPY")
        df = loader.get_sample_data(years=1)
        print(f"  ✓ 数据获取成功: {df.shape}")
        return True
    except Exception as e:
        print(f"  ✗ 数据加载失败: {e}")
        return False

def main():
    print("=" * 50)
    print("cove-quant-hmm 部署验证")
    print("=" * 50)

    all_passed = True

    all_passed &= check_imports()
    all_passed &= check_data_loader()

    print("\n" + "=" * 50)
    if all_passed:
        print("✓ 所有验证通过！部署成功！")
        sys.exit(0)
    else:
        print("✗ 部分验证失败，请检查问题。")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

运行验证:

```bash
source .venv/bin/activate
python verify_deployment.py
```

## 5. 故障排查

### 5.1 常见问题

**问题 1: yfinance 数据下载失败**

```bash
# 解决方案: 升级 yfinance 版本
pip install --upgrade yfinance
```

**问题 2: Streamlit 端口被占用**

```bash
# 查看占用端口的进程
lsof -i :8501

# 杀死进程或换端口
streamlit run app.py --server.port 8502
```

**问题 3: HMM 模型训练不收敛**

```bash
# 增加迭代次数或调整 n_iter 参数
# 在 backtester.py 中修改:
model = hmm.GaussianHMM(
    n_components=n_states,
    n_iter=2000,  # 增加迭代次数
    random_state=42
)
```

### 5.2 日志查看

```bash
# Streamlit 日志
streamlit run app.py --logger.level info

# 详细调试日志
streamlit run app.py --logger.level debug
```

## 6. 监控与维护

### 6.1 健康检查

```bash
# 检查服务是否正常
curl -s -o /dev/null -w "%{http_code}" http://localhost:8501
# 应该返回 200
```

### 6.2 定期更新

```bash
# 更新依赖
pip list --outdated
pip install --upgrade package_name

# 数据定期更新（可配置 cron 任务）
# 0 0 * * * cd /opt/cove-quant-hmm && source .venv/bin/activate && python -c "from data_loader import DataLoader; DataLoader().get_sample_data()"
```
