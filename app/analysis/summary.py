from __future__ import annotations

from app.models import LevelSet, SentimentSnapshot


def build_ai_summary(symbol: str, price: float, change_percent: float, levels: LevelSet, sentiment: SentimentSnapshot) -> str:
    direction = '偏多' if sentiment.bias == 'bullish' else '偏空' if sentiment.bias == 'bearish' else '震荡中性'
    market_move = '走强' if change_percent > 0 else '回落' if change_percent < 0 else '横盘'

    support_text = '暂无有效支撑位'
    if levels.nearest_support is not None:
        distance = ((price - levels.nearest_support.price) / max(price, 1e-6)) * 100
        support_text = f"最近支撑在 {levels.nearest_support.price:.2f}，距离现价约 {distance:.2f}%"

    resistance_text = '暂无有效压力位'
    if levels.nearest_resistance is not None:
        distance = ((levels.nearest_resistance.price - price) / max(price, 1e-6)) * 100
        resistance_text = f"最近压力在 {levels.nearest_resistance.price:.2f}，距离现价约 {distance:.2f}%"

    sentiment_text = (
        f"KOL 舆情当前 {direction}，多头得分 {sentiment.long_score:.1f}，空头得分 {sentiment.short_score:.1f}，"
        f"综合情绪分 {sentiment.composite_score:.1f}。"
    )
    risk = '若继续放量上冲需注意临近压力位兑现' if sentiment.bias == 'bullish' else '若跌破支撑则可能触发进一步回撤' if sentiment.bias == 'bearish' else '情绪未形成单边优势，适合等待突破确认'
    return f"{symbol} 当前价格 {price:.2f}，24h 表现 {market_move}（{change_percent:.2f}%）。{sentiment_text}{support_text}；{resistance_text}。AI 观点：短线结构与舆情共振 {direction}，{risk}。"
