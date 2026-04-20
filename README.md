# 币圈舆情 AI 系统

一个面向交易/研究场景的全栈币圈舆情系统，整合了：

- **外部 KOL 喊单数据**：支持手动录入、JSON 文件导入、外部 JSON feed 拉取
- **Binance 行情数据**：基于 Binance Spot 公共 REST 行情接口获取 K 线和 24h 数据
- **本地技术位判断**：通过 K 线 pivot + 聚类计算支撑位/压力位
- **AI 风格摘要**：结合 KOL 舆情、价格涨跌、支撑/压力位生成中文总结
- **告警接口**：对接近支撑/压力位、情绪过热等情况生成风险提示
- **前端仪表盘**：查看市场热度、币种详情、KOL 信号、技术位和 K 线图

## 系统结构

- `app/main.py`：FastAPI 应用入口与 API 路由
- `app/services/binance_client.py`：Binance 行情拉取与离线 fallback
- `app/services/kol_sources.py`：KOL 数据源接入
- `app/services/dashboard_service.py`：聚合市场、技术位、舆情和摘要
- `app/analysis/levels.py`：支撑/压力位识别
- `app/analysis/sentiment.py`：KOL 情绪聚合
- `app/analysis/summary.py`：AI 风格摘要生成
- `app/storage.py`：SQLite 存储
- `app/static/`：前端页面

## 快速开始

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

打开：`http://127.0.0.1:8000`

## API

- `GET /api/health`
- `GET /api/overview`
- `GET /api/dashboard/{symbol}`
- `GET /api/kol/signals?symbol=BTCUSDT`
- `POST /api/kol/signals`
- `GET /api/alerts?symbol=BTCUSDT`
- `POST /api/refresh?symbol=BTCUSDT`

### 录入 KOL 信号示例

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

## 外部 KOL 数据接入建议

首版默认不依赖付费平台 API。推荐三种接法：

1. **手动录入 / webhook**：适合你自己维护 X/TG 监听器后回灌本系统
2. **本地 JSON 文件**：把外部爬虫产出的信号落到 `data/kol_signals.json`
3. **外部 JSON Feed**：在配置中挂入你的中转接口 URL

JSON 结构示例：

```json
[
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
]
```

## 首版限制

- KOL 外部平台的真实采集器未内置，因为 X/Telegram/Discord 等通常需要额外认证或合规处理
- AI 摘要当前是规则驱动，不是直接接 LLM
- 技术位当前采用 pivot + 聚类法，适合作为首版基线，不等同于完整量化交易系统

## 适合下一步增强

- 接入真实 X/Telegram 采集器
- 引入 LLM 做多币种多因子总结
- 增加链上数据、爆仓数据、OI/Funding 数据
- 增加多周期共振分析与策略回测
