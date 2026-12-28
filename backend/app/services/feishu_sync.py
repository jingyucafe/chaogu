"""鲸鱼智投 - 飞书多维表格（Bitable）& 飞书群交互卡片全自动同步引擎

支持双通道（可单开或同时开启）：
1. 飞书群自定义机器人卡片（最简 1 分钟接入）：
   - 环境变量：`WEBHOOK_FEISHU`（可选安全签名：`FEISHU_WEBHOOK_SECRET`）
   - 发送带配色顶栏的飞书 Interactive 富文本卡片（每日精选 + CYQ止盈止损 + 首席/龙虎榜核心重点结论）。
2. 飞书多维表格（Bitable Open API 结构化自动入库）：
   - 环境变量：`FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_BITABLE_APP_TOKEN`
   - 可选表 ID：`FEISHU_PICKS_TABLE_ID`（每日选股台账表）、`FEISHU_RESEARCH_TABLE_ID`（每日深度复盘库）
   - 自动换取 `tenant_access_token`，将每日尾盘精选股、被拦截陷阱股以及早读/首席/龙虎榜核心结论批量写入多维表格。
"""

import base64
import hashlib
import hmac
import os
import time
from typing import Any, Dict, List, Optional

import httpx

from app.data.trading_calendar import latest_trading_day
from app.database import record_job_run

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"


def _feishu_webhook_sign(secret: str, timestamp: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}".encode("utf-8")
    hmac_code = hmac.new(string_to_sign, digestmod=hashlib.sha256).digest()
    return base64.b64encode(hmac_code).decode("utf-8")


def _get_tenant_access_token(app_id: str, app_secret: str) -> str:
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(
            f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal",
            json={"app_id": app_id, "app_secret": app_secret},
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"Feishu token error: {data.get('msg')}")
        return str(data["tenant_access_token"])


def build_picks_bitable_records(trade_date: str, tail_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """构造飞书多维表格「每日选股台账」标准行记录"""
    records: List[Dict[str, Any]] = []
    regime = tail_result.get("market_regime") or {}
    regime_badge = regime.get("badge", "震荡分化")

    for s in (tail_result.get("stocks") or [])[:15]:
        badges = " ".join(s.get("inst_badges") or []) or "常规共振"
        records.append(
            {
                "fields": {
                    "交易日期": trade_date,
                    "股票代码": str(s.get("code", "")),
                    "股票名称": str(s.get("name", "")),
                    "所属板块": str(s.get("sector", "")),
                    "入选状态": "✅ 精选入选",
                    "大盘择时": regime_badge,
                    "尾盘现价": float(s.get("price", 0)),
                    "当日涨幅%": float(s.get("pct", 0)),
                    "换手率%": float(s.get("turnover", 0)),
                    "综合评分": int(s.get("score", 0)),
                    "机构共振金标": badges,
                    "CYQ压力止盈位": float(s.get("chip_pressure", 0)),
                    "建议止损价": float(s.get("stop_loss", 0)),
                    "盈亏比": float(s.get("risk_reward_ratio", 0)),
                    "风控备注": "通过海选4条+复选5维体检与30日公告排雷",
                }
            }
        )

    for x in (tail_result.get("intercepted") or [])[:8]:
        warns = "；".join(x.get("warnings") or ["复选风控拦截"])
        records.append(
            {
                "fields": {
                    "交易日期": trade_date,
                    "股票代码": str(x.get("code", "")),
                    "股票名称": str(x.get("name", "")),
                    "所属板块": str(x.get("sector", "")),
                    "入选状态": "🛡 风控拦截",
                    "大盘择时": regime_badge,
                    "尾盘现价": float(x.get("price", 0)),
                    "当日涨幅%": float(x.get("pct", 0)),
                    "换手率%": float(x.get("turnover", 0)),
                    "综合评分": int(x.get("score", 0)),
                    "机构共振金标": "—",
                    "CYQ压力止盈位": float(x.get("chip_pressure", 0)),
                    "建议止损价": float(x.get("stop_loss", 0)),
                    "盈亏比": float(x.get("risk_reward_ratio", 0)),
                    "风控备注": warns,
                }
            }
        )
    return records


def build_research_bitable_records(trade_date: str, articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """构造飞书多维表格「每日深度复盘库」标准行记录"""
    records: List[Dict[str, Any]] = []
    for item in articles:
        col_name = item.get("column_title", "投研复盘")
        art = item.get("article") or item
        conclusions = art.get("key_conclusions") or art.get("highlights") or []
        records.append(
            {
                "fields": {
                    "日期": trade_date,
                    "所属栏目": col_name,
                    "文章标题": str(art.get("title", "")),
                    "30秒核心重点结论": "\n".join(conclusions),
                    "发布时间": str(art.get("published_at", "")),
                    "数据来源": str(art.get("source", "鲸鱼智投")),
                }
            }
        )
    return records


def build_feishu_interactive_card(
    trade_date: str,
    tail_result: Dict[str, Any],
    articles: List[Dict[str, Any]],
    broker_alerts: Optional[List[Dict[str, Any]]] = None,
    card_title: Optional[str] = None,
    include_picks: bool = True,
    live_news: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """构建飞书群高颜值 Interactive 富文本决策卡片"""
    regime = (tail_result or {}).get("market_regime") or {}
    stocks = (tail_result or {}).get("stocks") or []
    intercepted = (tail_result or {}).get("intercepted") or []
    is_cb = regime.get("level") == "circuit_breaker"

    elements: List[Dict[str, Any]] = []
    if include_picks:
        elements.append(
            {
                "tag": "markdown",
                "content": (
                    f"**📅 锚定交易日**：`{trade_date}`\n"
                    f"**🛡 第0条大盘择时**：**{regime.get('badge', '结构分化')}**（温度 {regime.get('temperature', 58)} 分｜建议仓位：{regime.get('suggested_position', '轻仓精选')}）\n"
                    f"{regime.get('advice', '')}"
                ),
            }
        )
        elements.append({"tag": "hr"})

        if is_cb:
            elements.append(
                {
                    "tag": "markdown",
                    "content": "🛑 **已触发大盘冰点熔断**：今日系统强制建议空仓管住手，严禁盲目抄底！",
                }
            )
        else:
            pick_lines = ["**🎯 今日尾盘 8 条规则精选（过 30 日公告排雷 + CYQ 筹码测算）**"]
            for i, s in enumerate(stocks[:6], start=1):
                badge_str = f" `{' '.join(s.get('inst_badges') or [])}`" if s.get("inst_badges") else ""
                pick_lines.append(
                    f"{i}. **{s['name']} ({s['code']})** `+{s['pct']}%` ¥{s['price']}｜{s['sector']}{badge_str}\n"
                    f"   评分 {s['score']}｜CYQ止盈 **¥{s['chip_pressure']}**｜建议止损 **¥{s['stop_loss']}**｜盈亏比 {s['risk_reward_ratio']}:1"
                )
            if not stocks:
                pick_lines.append("今日无完全满足全部 8 条硬规则与排雷条件的标的，建议空仓观望。")
            elements.append({"tag": "markdown", "content": "\n".join(pick_lines)})

        if intercepted:
            inter_txt = "、".join([f"{x['name']}({(x.get('warnings') or ['风控'])[0]})" for x in intercepted[:4]])
            elements.append({"tag": "markdown", "content": f"🛡 **复选风控拦截（{len(intercepted)}只）**：{inter_txt}"})

    if articles:
        if elements:
            elements.append({"tag": "hr"})
        res_lines = ["**📚 鲸鱼深度投研 · 30秒核心重点结论**"]
        for item in articles[:3]:
            col_t = item.get("column_title", "投研")
            art = item.get("article") or item
            concs = art.get("key_conclusions") or art.get("highlights") or []
            bullets = "\n".join([f"  ↳ {c}" for c in concs[:3]]) if concs else f"  ↳ {art.get('title', '')}"
            res_lines.append(f"• **【{col_t}】** {art.get('title', '')}\n{bullets}")
        elements.append({"tag": "markdown", "content": "\n".join(res_lines)})

    if live_news:
        if elements:
            elements.append({"tag": "hr"})
        news_lines = ["**📰 实时财经重点快讯（最新直连）**"]
        for n in live_news[:5]:
            tm = n.get("time", "")
            body = str(n.get("content") or n.get("title") or "").strip().replace("\n", " ")
            if len(body) > 90:
                body = body[:89] + "…"
            if body:
                news_lines.append(f"• `{tm}` {body}")
        if len(news_lines) > 1:
            elements.append({"tag": "markdown", "content": "\n".join(news_lines)})

    if broker_alerts:
        elements.append({"tag": "hr"})
        al_lines = ["**🚨 持仓止盈止损实时预警（含外部券商同步持仓）**"]
        for al in broker_alerts[:5]:
            al_lines.append(
                f"• **{al['name']}({al['code']})** 现价 ¥{al['current_price']}（浮盈 {al['pnl_pct']:+.2f}%）→ **{al['alert']['label']}**"
            )
        elements.append({"tag": "markdown", "content": "\n".join(al_lines)})

    elements.append(
        {
            "tag": "note",
            "elements": [
                {
                    "tag": "plain_text",
                    "content": "风险提示：以上为鲸鱼智投量化模型条件筛选与公开数据复盘结果，仅供研究参考，不构成任何投资建议。",
                }
            ],
        }
    )

    header_title = card_title or f"🐳 鲸鱼智投每日选股与深度复盘 ({trade_date})"
    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": header_title},
                "template": "red" if is_cb else "carmine",
            },
            "elements": elements,
        },
    }


def sync_daily_to_feishu(
    tail_result: Dict[str, Any],
    articles: List[Dict[str, Any]],
    broker_alerts: Optional[List[Dict[str, Any]]] = None,
    trade_date: Optional[str] = None,
    card_title: Optional[str] = None,
    include_picks: bool = True,
    live_news: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """执行飞书全链路同步（多维表格 Bitable 批量写入 + 飞书群交互卡片推送）"""
    td = trade_date or latest_trading_day()
    picks_records = build_picks_bitable_records(td, tail_result) if include_picks else []
    research_records = build_research_bitable_records(td, articles) if articles else []
    card_payload = build_feishu_interactive_card(
        td,
        tail_result,
        articles,
        broker_alerts,
        card_title=card_title,
        include_picks=include_picks,
        live_news=live_news,
    )

    webhook_url = os.environ.get("WEBHOOK_FEISHU", "").strip()
    webhook_secret = os.environ.get("FEISHU_WEBHOOK_SECRET", "").strip()
    app_id = os.environ.get("FEISHU_APP_ID", "").strip()
    app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
    bitable_token = os.environ.get("FEISHU_BITABLE_APP_TOKEN", "").strip()
    picks_table_id = os.environ.get("FEISHU_PICKS_TABLE_ID", "").strip()
    research_table_id = os.environ.get("FEISHU_RESEARCH_TABLE_ID", "").strip()

    result: Dict[str, Any] = {
        "ok": True,
        "trade_date": td,
        "webhook_sent": False,
        "bitable_picks_written": 0,
        "bitable_research_written": 0,
        "dry_run": not (webhook_url or (app_id and app_secret and bitable_token)),
        "errors": [],
        "preview": {
            "picks_rows_count": len(picks_records),
            "research_rows_count": len(research_records),
            "sample_pick_row": picks_records[0]["fields"] if picks_records else None,
            "card_title": card_payload["card"]["header"]["title"]["content"],
        },
    }

    # 1. 发送飞书群交互卡片
    if webhook_url:
        try:
            body = dict(card_payload)
            if webhook_secret:
                ts = str(int(time.time()))
                body["timestamp"] = ts
                body["sign"] = _feishu_webhook_sign(webhook_secret, ts)
            with httpx.Client(timeout=10.0) as client:
                r = client.post(webhook_url, json=body)
                r.raise_for_status()
                resp_json = r.json()
                if resp_json.get("code", 0) == 0:
                    result["webhook_sent"] = True
                else:
                    result["errors"].append(f"Feishu webhook error: {resp_json.get('msg')}")
        except Exception as e:
            result["errors"].append(f"Feishu webhook exception: {e}")

    # 2. 写入飞书多维表格（Bitable Open API，支持直接粘贴整条 /base/ 或 /wiki/ 网址）
    if app_id and app_secret and bitable_token:
        try:
            token = _get_tenant_access_token(app_id, app_secret)
            headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            clean_tok = bitable_token.strip()
            is_wiki = "/wiki/" in clean_tok
            for marker in ("/base/", "/wiki/"):
                if marker in clean_tok:
                    clean_tok = clean_tok.split(marker, 1)[1]
                    break
            clean_tok = clean_tok.split("?", 1)[0].split("#", 1)[0].strip("/")
            with httpx.Client(timeout=12.0, headers=headers) as client:
                if is_wiki or not clean_tok.startswith("bas"):
                    rw = client.get(f"{FEISHU_API_BASE}/wiki/v2/spaces/get_node", params={"token": clean_tok})
                    if rw.status_code == 200 and rw.json().get("code") == 0:
                        node = (rw.json().get("data") or {}).get("node") or {}
                        if node.get("obj_type") == "bitable" and node.get("obj_token"):
                            clean_tok = str(node["obj_token"])
                if picks_table_id and picks_records:
                    r1 = client.post(
                        f"{FEISHU_API_BASE}/bitable/v1/apps/{clean_tok}/tables/{picks_table_id}/records/batch_create",
                        json={"records": picks_records},
                    )
                    r1.raise_for_status()
                    d1 = r1.json()
                    if d1.get("code") == 0:
                        result["bitable_picks_written"] = len(picks_records)
                    else:
                        result["errors"].append(f"Bitable picks error: {d1.get('msg')}")
                if research_table_id and research_records:
                    r2 = client.post(
                        f"{FEISHU_API_BASE}/bitable/v1/apps/{clean_tok}/tables/{research_table_id}/records/batch_create",
                        json={"records": research_records},
                    )
                    r2.raise_for_status()
                    d2 = r2.json()
                    if d2.get("code") == 0:
                        result["bitable_research_written"] = len(research_records)
                    else:
                        result["errors"].append(f"Bitable research error: {d2.get('msg')}")
        except Exception as e:
            result["errors"].append(f"Feishu Bitable exception: {e}")

    status_txt = "dry_run" if result["dry_run"] else ("ok" if not result["errors"] else "partial")
    record_job_run(
        "feishu_sync",
        status_txt,
        "feishu_open_api",
        f"选股行={len(picks_records)}, 复盘行={len(research_records)}, 卡片={result['webhook_sent']}, Bitable写入={result['bitable_picks_written']}+{result['bitable_research_written']}",
    )
    return result
