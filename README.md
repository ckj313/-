# TrendPulse Crypto Sentiment Dashboard

[![Repo](https://img.shields.io/badge/GitHub-ckj313%2Ftrendpulse--crypto--dashboard-181717?logo=github)](https://github.com/ckj313/trendpulse-crypto-dashboard)
[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-7%20passed-0ECB81)](https://github.com/ckj313/trendpulse-crypto-dashboard)
[![Binance Data](https://img.shields.io/badge/data-Binance%20Public%20API-F3BA2F)](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints)

一个面向**币圈交易 / 研究 / 舆情监控**场景的全栈系统，核心目标是把：

- **外部 KOL 喊单**
- **Binance 行情**
- **支撑 / 压力位**
- **AI 风格中文摘要**
- **风险告警**

合并成一个可直接查看、可继续扩展、可接真实采集器的可运行仪表盘。

> 当前版本定位：**可公开展示的 MVP**。  
> 适合先做研究、策略观察、数据管线验证，不直接构成投资建议。

---

## 页面预览

![TrendPulse Dashboard Preview](docs/assets/dashboard-preview.svg)

---

## 核心能力

### 1. KOL 舆情层
- 支持 **手动录入**
- 支持 **本地 JSON 导入**
- 支持 **外部 JSON / RSS 接入**
- 可作为你自己的 **X / Telegram / Discord 监听器** 的下游系统

### 2. 行情与技术位
- 使用 **Binance Spot 公共 REST API**
- 拉取 24h 行情与 K 线
- 自动计算：
  - 支撑位
  - 压力位
  - EMA 快慢线
  - RSI
  - 趋势分数

### 3. AI 风格摘要
- 把趋势、KOL 情绪、关键位距离、风险因素聚合成中文摘要
- 输出风格包括：
  - `看多偏强`
  - `突破观察`
  - `中性偏多`
  - `观望`

### 4. 风险告警
- 接近关键压力位
- 接近关键支撑位
- 情绪过热 / 结构偏弱
- 支持测试告警与 webhook 扩展

### 5. 可视化看板
- 市场总览
- 热门币种雷达
- KOL 信号流
- AI 综合判断
- 支撑 / 压力结构图
- 告警日志

---

## 技术架构

```mermaid
flowchart LR
    A[KOL Sources\nManual / JSON / RSS / Webhook] --> B[Sentiment Aggregator]
    C[Binance Public API\nTicker + Klines] --> D[Technical Analysis]
    D --> E[Support / Resistance]
    D --> F[Trend Score]
    B --> G[AI-style Summary Engine]
    E --> G
    F --> G
    G --> H[FastAPI Service]
    H --> I[Dashboard UI]
    H --> J[Alert API]
    H --> K[Runtime Storage]
```

---

## 目录结构

```text
app/
  main.py                    # FastAPI 入口
  config.py                  # 配置项
  models.py                  # 数据模型
  storage.py                 # SQLite 与本地存储
  scheduler.py               # 刷新调度
  analysis/
    levels.py                # 支撑/压力位
    sentiment.py             # KOL 情绪打分
    summary.py               # AI 风格摘要
  services/
    binance_client.py        # Binance 公共行情
    kol_sources.py           # KOL 数据源接入
    dashboard_service.py     # 聚合服务
  static/
    index.html
    app.js
    styles.css

data/
  kol_signals.sample.json    # 样例 KOL 数据
  kol_sources.json           # 外部源配置

tests/
  test_api.py
  test_levels.py
  test_sentiment.py

docs/assets/
  dashboard-preview.svg      # README 预览图
```

---

## 快速开始

### 1. 创建环境

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 启动服务

```bash
uvicorn app.main:app --reload
```

### 3. 打开页面

```text
http://127.0.0.1:8000
```

---

## 主要接口

### 健康检查
```bash
GET /api/health
```

### 市场总览
```bash
GET /api/overview
```

### 单币详情
```bash
GET /api/dashboard/BTCUSDT
```

### 查询 KOL 信号
```bash
GET /api/kol/signals?symbol=BTCUSDT
```

### 写入 KOL 信号
```bash
POST /api/kol/signals
```

示例：

```bash
curl -X POST http://127.0.0.1:8000/api/kol/signals \
  -H 'Content-Type: application/json' \
  -d '{
    "source":"manual",
    "kol_name":"WhaleWatcher",
    "symbol":"BTCUSDT",
    "side":"long",
    "confidence":0.84,
    "influence":0.93,
    "text":"BTC 短线可能继续突破"
  }'
```

### 查询告警
```bash
GET /api/alerts?symbol=BTCUSDT
```

### 强制刷新
```bash
POST /api/refresh?symbol=BTCUSDT
```

---

## KOL 数据接入建议

当前版本没有直接内置真实 X / Telegram 官方采集器，原因是：

- 社媒平台通常涉及认证
- 接口限流 / 风控不稳定
- 生产环境合规要求更复杂

因此首版采用的是 **“采集器外置，分析内核内聚”** 的结构。

推荐接法：

1. 你自己的 X / Telegram 监听脚本先抓数据
2. 整理成统一 JSON 结构
3. 回灌到本系统：
   - 本地 JSON 文件
   - webhook
   - `/api/kol/signals`

标准结构示例：

```json
{
  "source": "x",
  "kol_name": "TraderA",
  "symbol": "BTCUSDT",
  "side": "long",
  "confidence": 0.82,
  "influence": 0.91,
  "text": "BTC 看突破",
  "created_at": "2026-04-20T12:00:00+00:00"
}
```

---

## 当前限制

- KOL 数据采集器未直连真实社媒平台
- AI 摘要是**规则驱动版**，不是 LLM 版
- 技术位算法当前是 **pivot + 聚类** 的 MVP 版本
- 尚未接入：
  - OI / Funding
  - 爆仓数据
  - 链上资金流
  - 多周期结构共振

---

## 下一步升级建议

如果你想把它做成更像专业终端的版本，建议优先继续做：

1. **真实 X / Telegram KOL 采集器**
2. **LLM 版 AI 摘要 / 日报**
3. **资金费率 / OI / 爆仓 / 多空比**
4. **多周期结构共振**
5. **策略回测与信号记录**

---

## 验证

本地测试命令：

```bash
pytest -q
```

当前验证结果：

- **7 passed**

---

## 免责声明

本项目仅用于研究、监控和策略开发参考，不构成投资建议。  
币圈市场波动剧烈，任何自动化分析系统都应结合人工判断、风险控制和仓位管理使用。
