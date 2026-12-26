"""鲸鱼智投 2.0 - AI 多空辩论终审引擎（借鉴 TradingAgents-astock + daily_stock_analysis 决策仪表盘）

核心设计原则（省 99% 成本 + 杜绝光报喜不报忧）：
- 绝不用 AI 扫全市场 5000 只股！仅对 8 条规则 + 排雷器漏斗筛出的最后 3~5 只精选股触发终审；
- 强制双视角对抗：
  1. 多头研究员（Bull）：基于 CYQ 筹码锁仓、均线多头、板块共振与趋势王给出 3 条看多硬逻辑；
  2. 空头风控官（Bear）：专门挑刺！基于位置分位、上方套牢盘、换手率与公告提示给出 3 条致命风险；
  3. 投资经理（PM）决策仪表盘：给出最终评级（重点关注 / 轻仓试错 / 观望回避）、建议入场区间、CYQ 止盈目标、严格止损位。
- 默认内置零密钥量化推理引擎（秒出结果）；若配置了 LLM_API_KEY（DeepSeek/通义千问/OpenAI），自动升级为大模型深度辩论！
"""

import json
import os
from typing import Any, Dict, List

import httpx


def _deterministic_debate(stock: Dict[str, Any], review: Dict[str, Any]) -> Dict[str, Any]:
    """零密钥量化多空辩论推理（基于真实技术面、CYQ 筹码、板块共振、分时与公告排雷）"""
    name = stock["name"]
    code = stock["code"]
    price = stock["price"]
    pct = stock["pct"]
    sector = stock.get("sector", "主线板块")
    sector_pct = stock.get("sector_pct", 0.0)
    turnover = stock.get("turnover", 6.0)
    vol_ratio = stock.get("volume_ratio", 1.5)

    cyq = review.get("cyq") or {}
    profit_ratio = cyq.get("profit_ratio", 68.0)
    conc90 = cyq.get("concentration_90", 14.5)
    stop_loss = review.get("stop_loss", round(price * 0.95, 2))
    pressure = review.get("chip_pressure", round(price * 1.12, 2))
    rr = review.get("risk_reward_ratio", 2.0)
    pos60 = int(round(review.get("pos_60", 0.55) * 100))
    sqsm = review.get("shiquanshimei", "红色·关注")
    qsw = review.get("qushiwang", "多头蓄势")
    red_flag = review.get("red_flag") or {}

    bull_points: List[str] = [
        f"量价与均线共振：今日涨幅 {pct:+.2f}%、量比 {vol_ratio}、换手 {turnover}%，均线多头发散且「十全十美」处于{sqsm}、「趋势王」处于{qsw}。",
        f"CYQ 筹码结构健康：当前获利盘 {profit_ratio}%、90%筹码集中度 {conc90}%，距上方套牢筹码压力位 ¥{pressure} 仍有空间（盈亏比 {rr}:1）。",
        f"板块与排雷双重护航：所属「{sector}」板块涨幅 {sector_pct:+.2f}%，且{red_flag.get('summary', '近30日公告无重大立案/预亏雷')}。",
    ]

    bear_points: List[str] = []
    if pos60 >= 68:
        bear_points.append(f"位置偏高警惕获利回吐：当前处于近 60 日 {pos60}% 分位，若次日高开承接不足易出现兑现抛压。")
    else:
        bear_points.append(f"底部启动需防假突破：当前位于 60 日 {pos60}% 分位，若次日缩量跌破 MA5/¥{stop_loss} 说明主力试盘失败。")

    if turnover >= 8.5:
        bear_points.append(f"换手偏活跃（{turnover}%）：短线游资与浮筹比例升高，次日早盘若不能快速承接易出现剧烈震荡。")
    else:
        bear_points.append(f"上方 ¥{pressure} 附近存在前期筹码密集成交区，冲高接近压力位若量能萎缩需果断落袋。")

    if red_flag.get("warn_flags"):
        bear_points.append(f"公告中危提醒：{red_flag['warn_flags'][0]}，需留意事件落地前后资金兑现节奏。")
    elif review.get("warnings"):
        bear_points.append(f"量化风控预警：{'、'.join(review['warnings'])}，严禁无脑追高，务必执行止损纪律。")
    else:
        bear_points.append("A 股 T+1 隔夜外围与大盘情绪波动不可控，如次日早盘低开跌破止损线需机械止损。")

    score = review.get("score", 70)
    if not review.get("review_pass", True) or not red_flag.get("passed", True):
        verdict = "观望回避"
        verdict_color = "#DC2626"
        action_plan = f"风控未全部通过（得分{score}），建议仅放自选观察，不参与博弈。"
    elif score >= 82:
        verdict = "重点跟踪"
        verdict_color = "#059669"
        action_plan = f"尾盘回踩均价线附近轻仓试错（≤20%仓位），次日早盘冲高接近 ¥{pressure} 分批止盈，跌破 ¥{stop_loss} 严格止损。"
    else:
        verdict = "轻仓观察"
        verdict_color = "#D97706"
        action_plan = f"具备一定共振但非满分形态（{score}分），建议次日早盘确认承接后再择机跟踪，止损位锚定 ¥{stop_loss}。"

    return {
        "mode": "quant_rule_engine",
        "stock_label": f"{name} ({code})",
        "verdict": verdict,
        "verdict_color": verdict_color,
        "confidence": score,
        "bull_points": bull_points,
        "bear_points": bear_points,
        "dashboard": {
            "entry_zone": f"¥{round(price * 0.992, 2)} ~ ¥{price}",
            "target_pressure": f"¥{pressure}",
            "stop_loss": f"¥{stop_loss}",
            "risk_reward": f"{rr}:1",
            "action_plan": action_plan,
        },
    }


def run_ai_bull_bear_debate(stock: Dict[str, Any], review: Dict[str, Any]) -> Dict[str, Any]:
    """执行多空辩论终审（若配置了 LLM_API_KEY 则升级大模型深度辩论，否则秒级返回量化辩论结果）"""
    base = _deterministic_debate(stock, review)
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        return base

    base_url = os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "deepseek-chat")
    prompt = (
        f"请对A股标的 {stock['name']}({stock['code']}) 做【多头 vs 空头】严格辩论终审，返回纯 JSON：\n"
        f"数据：现价{stock['price']}，涨幅{stock['pct']}%，换手{stock['turnover']}%，量比{stock['volume_ratio']}，"
        f"市值{stock['market_cap']}亿，板块{stock.get('sector')}({stock.get('sector_pct')}%)，"
        f"CYQ获利盘{review.get('cyq',{}).get('profit_ratio')}%，筹码压力¥{review.get('chip_pressure')}，"
        f"建议止损¥{review.get('stop_loss')}，排雷：{review.get('red_flag',{}).get('summary')}。\n"
        f'JSON格式：{{"verdict":"重点跟踪|轻仓观察|观望回避","bull_points":["...","...","..."],"bear_points":["...","...","..."],"action_plan":"..."}}'
    )
    try:
        with httpx.Client(timeout=18.0) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "你是严谨的A股量化风控投研委员会，必须同时指出机会与致命风险，只输出合法JSON。"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 550,
                },
            )
            resp.raise_for_status()
            txt = resp.json()["choices"][0]["message"]["content"].strip()
            if txt.startswith("```"):
                txt = txt.strip("`").replace("json\n", "", 1).strip()
            parsed = json.loads(txt)
            base["mode"] = f"llm:{model}"
            base["verdict"] = parsed.get("verdict") or base["verdict"]
            if isinstance(parsed.get("bull_points"), list) and parsed["bull_points"]:
                base["bull_points"] = parsed["bull_points"][:3]
            if isinstance(parsed.get("bear_points"), list) and parsed["bear_points"]:
                base["bear_points"] = parsed["bear_points"][:3]
            if parsed.get("action_plan"):
                base["dashboard"]["action_plan"] = parsed["action_plan"]
    except Exception:
        pass
    return base
