"""鲸鱼智投 2.0 - 多通道「决策仪表盘」自动推送器（借鉴 daily_stock_analysis）

支持配置任意环境变量自动推送（14:30 尾盘选股 / 09:25 早盘选股 / 冰点熔断警告）：
- WECOM_WEBHOOK_URL    : 企业微信群机器人 Webhook
- FEISHU_WEBHOOK_URL   : 飞书群机器人 Webhook
- DINGTALK_WEBHOOK_URL : 钉钉群机器人 Webhook
- SERVERCHAN_SENDKEY   : Server酱（直接推送到个人微信！）
"""

import os
from typing import Any, Dict, List

import httpx

from app.database import record_job_run


def format_decision_markdown(strategy_result: Dict[str, Any]) -> str:
    """将选股结果 + 第0条大盘熔断 + CYQ筹码压力与止损格式化为清晰决策仪表盘 Markdown"""
    title = strategy_result.get("title", "尾盘量化选股")
    trade_date = strategy_result.get("trade_date", "")
    regime = strategy_result.get("market_regime") or {}
    stocks = strategy_result.get("stocks") or []
    intercepted = strategy_result.get("intercepted") or []

    lines: List[str] = [
        f"## 🐳 鲸鱼智投 · {title}（{trade_date}）",
        f"**大盘择时（第0条）**：{regime.get('badge', '🟢 正常')}（温度 {regime.get('temperature', 65)} 分｜建议仓位：{regime.get('suggested_position', '轻仓')}）",
    ]
    if regime.get("advice"):
        lines.append(f"> {regime['advice']}")

    if not stocks:
        lines.append("\n**今日精选（0 只）**：未发现同时通过海选4条 + 复选5维排雷的标的，建议空仓观望！")
    else:
        lines.append(f"\n### 🎯 今日精选标的（共 {len(stocks)} 只，已过 30 日公告排雷）")
        for idx, s in enumerate(stocks[:5], start=1):
            lines.append(
                f"{idx}. **{s['name']} ({s['code']})** `+{s['pct']}%`｜现价 ¥{s['price']}｜{s['sector']}\n"
                f"   - CYQ 压力位：`¥{s.get('chip_pressure')}`｜建议止损：`¥{s.get('stop_loss')}`｜盈亏比 `{s.get('risk_reward_ratio')}:1`\n"
                f"   - 指标信号：{s.get('shiquanshimei')} / {s.get('qushiwang')}｜综合评分 `{s.get('score')}分`"
            )

    if intercepted:
        warn_names = "、".join([f"{x['name']}({'/'.join(x.get('warnings', [])[:1])})" for x in intercepted[:3]])
        lines.append(f"\n🛡 **风控自动拦截（{len(intercepted)} 只）**：{warn_names}")

    lines.append("\n*风险提示：以上为量化规则与公开信息自动筛选结果，仅供参考学习，不构成投资建议。*")
    return "\n".join(lines)


def push_decision_dashboard(strategy_result: Dict[str, Any]) -> Dict[str, Any]:
    """向已配置的所有通知通道发送决策仪表盘卡片"""
    md = format_decision_markdown(strategy_result)
    title = f"🐳 鲸鱼智投 · {strategy_result.get('title', '量化选股')} ({strategy_result.get('trade_date', '')})"
    sent_channels: List[str] = []
    errors: Dict[str, str] = {}

    with httpx.Client(timeout=8.0) as client:
        # 1. 企业微信
        wecom = os.environ.get("WECOM_WEBHOOK_URL", "").strip()
        if wecom:
            try:
                r = client.post(wecom, json={"msgtype": "markdown", "markdown": {"content": md}})
                r.raise_for_status()
                sent_channels.append("wecom")
            except Exception as e:
                errors["wecom"] = str(e)

        # 2. 飞书
        feishu = os.environ.get("FEISHU_WEBHOOK_URL", "").strip()
        if feishu:
            try:
                r = client.post(feishu, json={"msg_type": "text", "content": {"text": md}})
                r.raise_for_status()
                sent_channels.append("feishu")
            except Exception as e:
                errors["feishu"] = str(e)

        # 3. 钉钉
        ding = os.environ.get("DINGTALK_WEBHOOK_URL", "").strip()
        if ding:
            try:
                r = client.post(ding, json={"msgtype": "markdown", "markdown": {"title": title, "text": md}})
                r.raise_for_status()
                sent_channels.append("dingtalk")
            except Exception as e:
                errors["dingtalk"] = str(e)

        # 4. Server酱（个人微信推送）
        sckey = os.environ.get("SERVERCHAN_SENDKEY", "").strip()
        if sckey:
            try:
                r = client.post(f"https://sctapi.ftqq.com/{sckey}.send", data={"title": title, "desp": md})
                r.raise_for_status()
                sent_channels.append("serverchan_wechat")
            except Exception as e:
                errors["serverchan_wechat"] = str(e)

    status = "ok" if not errors else "partial"
    record_job_run(
        "push_webhook",
        status,
        strategy_result.get("data_source", "auto"),
        f"推送通道：{sent_channels or ['未配置Webhook(仅生成预览)']}",
    )
    return {
        "sent_channels": sent_channels,
        "errors": errors,
        "preview_markdown": md,
    }
