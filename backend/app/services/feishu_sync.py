"""鲸鱼智投 v4.0 - 飞书多维表格（4表联动机构级工作台）& 飞书群全景决策卡片同步引擎

支持 4 张结构化数据表自动写入 + 飞书群全景富文本卡片：
1. 表 1「鲸鱼每日尾盘选股」(`FEISHU_PICKS_TABLE_ID`)：尾盘8条规则精选 + 复选拦截 + CYQ止盈止损 + 机构共振金标
2. 表 2「鲸鱼深度投研复盘」(`FEISHU_RESEARCH_TABLE_ID`)：30秒核心重点结论 + 「完整深度正文」机构全文存档
3. 表 3「龙虎榜席位穿透台账」(`FEISHU_LHB_TABLE_ID`)：买五/卖五核心席位 + 机构净买(万) + 知名游资/拉萨预警
4. 表 4「全球资产与行业资金流看板」(`FEISHU_MACRO_TABLE_ID`)：8大全球资产 + 7大A股核心指数 + 领涨/领跌行业Top10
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


def _serialize_article_full_body(art: Dict[str, Any]) -> str:
    """将金字塔投研文章的全部章节、正文段落与要点完整拼装为结构化长文本"""
    parts: List[str] = []
    concs = art.get("key_conclusions") or art.get("highlights") or []
    if concs:
        parts.append("【30秒核心重点结论】")
        for i, c in enumerate(concs, start=1):
            parts.append(f"{i}. {c}")

    for sec in art.get("sections") or []:
        heading = str(sec.get("heading") or sec.get("title") or "").strip()
        if heading:
            parts.append(f"\n■ {heading}")
        body = str(sec.get("content") or sec.get("body") or "").strip()
        if body:
            parts.append(body)
        for p in sec.get("paragraphs") or []:
            ps = str(p).strip()
            if ps:
                parts.append(ps)
        for b in sec.get("bullets") or []:
            bs = str(b).strip()
            if bs:
                parts.append(f"• {bs}")

    full_txt = "\n".join(parts).strip()
    if len(full_txt) > 12000:
        full_txt = full_txt[:11990] + "\n...(全文已截断)"
    return full_txt or str(art.get("summary") or art.get("title") or "")


def build_picks_bitable_records(trade_date: str, tail_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """表 1：鲸鱼每日尾盘选股"""
    records: List[Dict[str, Any]] = []
    regime = (tail_result or {}).get("market_regime") or {}
    regime_badge = regime.get("badge", "震荡分化")

    for s in ((tail_result or {}).get("stocks") or [])[:15]:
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

    for x in ((tail_result or {}).get("intercepted") or [])[:10]:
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
    """表 2：鲸鱼深度投研复盘（含完整深度正文）"""
    records: List[Dict[str, Any]] = []
    for item in articles or []:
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
                    "完整深度正文": _serialize_article_full_body(art),
                    "发布时间": str(art.get("published_at", "")),
                    "数据来源": str(art.get("source", "鲸鱼智投")),
                }
            }
        )
    return records


def build_lhb_bitable_records(trade_date: str, lhb_data: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """表 3：龙虎榜席位穿透台账"""
    if not lhb_data:
        return []
    records: List[Dict[str, Any]] = []
    for row in (lhb_data.get("top_funds") or [])[:12]:
        seats = row.get("seat_penetration") or {}
        buy_lines = [
            f"{b.get('dept', '')}({b.get('tag', '')} {b.get('net_wan', 0):+.0f}万)"
            for b in (seats.get("buy_top3") or [])
        ]
        sell_lines = [
            f"{s.get('dept', '')}({s.get('tag', '')} {s.get('net_wan', 0):+.0f}万)"
            for s in (seats.get("sell_top2") or [])
        ]
        tags = []
        if seats.get("inst_buy_count", 0) > 0:
            tags.append(f"机构×{seats['inst_buy_count']}")
        if seats.get("famous_youzi"):
            tags.append("游资:" + "/".join(seats["famous_youzi"][:3]))
        if seats.get("lasa_warning"):
            tags.append("⚠拉萨散户扎堆")
        tag_str = "｜".join(tags) if tags else str(seats.get("verdict") or "普通营业部博弈")
        records.append(
            {
                "fields": {
                    "交易日期": str(row.get("lhb_date") or lhb_data.get("trade_date") or trade_date),
                    "股票代码": str(row.get("code", "")),
                    "股票名称": str(row.get("name", "")),
                    "所属板块": str(row.get("sector", "")),
                    "涨跌幅%": float(row.get("pct", 0)),
                    "龙虎榜净买": str(row.get("net_buy", "")),
                    "机构净买(万)": float(seats.get("inst_net_wan", 0.0)),
                    "席位定性与游资标签": tag_str,
                    "买方核心席位": "；".join(buy_lines) or "—",
                    "卖方核心席位": "；".join(sell_lines) or "—",
                    "上榜原因": str(row.get("reason", "")),
                }
            }
        )
    return records


def build_macro_bitable_records(
    trade_date: str,
    global_board: Optional[Dict[str, Dict[str, Any]]] = None,
    sectors: Optional[Dict[str, Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """表 4：全球资产与行业资金流看板"""
    records: List[Dict[str, Any]] = []
    if global_board:
        a_keys = {"sh000001", "sz399001", "sz399006", "sh000688", "sh000300", "sh000852", "sz399303"}
        for k, v in global_board.items():
            cat = "A股核心指数" if k in a_keys else "全球跨市场资产"
            amt_txt = f"成交 {v.get('amt_yi')}亿" if v.get("amt_yi") else "外盘/大宗基准"
            records.append(
                {
                    "fields": {
                        "交易日期": trade_date,
                        "资产分类": cat,
                        "名称": str(v.get("name", k)),
                        "最新价/点位": float(v.get("close", 0)),
                        "涨跌幅%": float(v.get("pct", 0)),
                        "核心备注/领涨股": amt_txt,
                    }
                }
            )
    if sectors:
        sorted_secs = sorted(sectors.values(), key=lambda x: -float(x.get("pct", 0)))
        for s in sorted_secs[:6]:
            records.append(
                {
                    "fields": {
                        "交易日期": trade_date,
                        "资产分类": "强势领涨行业",
                        "名称": str(s.get("name", "")),
                        "最新价/点位": float(s.get("stock_count", 0)),
                        "涨跌幅%": float(s.get("pct", 0)),
                        "核心备注/领涨股": f"领涨股：{s.get('lead_stock', '—')}（第{s.get('rank', '-')}名）",
                    }
                }
            )
        for s in sorted_secs[-4:]:
            records.append(
                {
                    "fields": {
                        "交易日期": trade_date,
                        "资产分类": "弱势领跌行业",
                        "名称": str(s.get("name", "")),
                        "最新价/点位": float(s.get("stock_count", 0)),
                        "涨跌幅%": float(s.get("pct", 0)),
                        "核心备注/领涨股": f"板块代表：{s.get('lead_stock', '—')}（第{s.get('rank', '-')}名）",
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
    lhb_data: Optional[Dict[str, Any]] = None,
    global_board: Optional[Dict[str, Dict[str, Any]]] = None,
    sectors: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """构建飞书群机构级全景决策交互卡片"""
    regime = (tail_result or {}).get("market_regime") or {}
    stocks = (tail_result or {}).get("stocks") or []
    intercepted = (tail_result or {}).get("intercepted") or []
    is_cb = regime.get("level") == "circuit_breaker"

    elements: List[Dict[str, Any]] = []

    # 1. 市场全景温度 + 指数/全球资产速览
    overview_lines = [f"**📅 锚定交易日**：`{trade_date}`"]
    if regime:
        overview_lines.append(
            f"**🛡 第0条大盘择时**：**{regime.get('badge', '结构分化')}**（温度 `{regime.get('temperature', 58)}分`｜建议仓位：{regime.get('suggested_position', '轻仓精选')}）"
        )
    if global_board:
        a_parts = []
        g_parts = []
        for k in ["sh000001", "sz399006", "sh000300", "sh000852"]:
            v = global_board.get(k)
            if v:
                a_parts.append(f"{v['name']} `{v['pct']:+.2f}%`")
        for k in ["usIXIC", "usHXC", "hkHSTECH", "hf_GC"]:
            v = global_board.get(k)
            if v:
                g_parts.append(f"{v['name']} `{v['pct']:+.2f}%`")
        if a_parts:
            overview_lines.append("**📊 A股风向**：" + " ｜ ".join(a_parts))
        if g_parts:
            overview_lines.append("**🌍 全球映射**：" + " ｜ ".join(g_parts))
    if sectors:
        top3 = sorted(sectors.values(), key=lambda x: -float(x.get("pct", 0)))[:4]
        bot2 = sorted(sectors.values(), key=lambda x: float(x.get("pct", 0)))[:2]
        overview_lines.append(
            "**🔥 领涨行业**：" + "、".join([f"{s['name']}({s['pct']:+.2f}%/{s.get('lead_stock', '')})" for s in top3])
        )
        overview_lines.append(
            "**🧊 领跌行业**：" + "、".join([f"{s['name']}({s['pct']:+.2f}%)" for s in bot2])
        )
    elements.append({"tag": "markdown", "content": "\n".join(overview_lines)})

    # 2. 尾盘 8 条规则精选 + 拦截名单
    if include_picks:
        elements.append({"tag": "hr"})
        if is_cb:
            elements.append({"tag": "markdown", "content": "🛑 **已触发大盘冰点熔断**：强制空仓防守，严禁抄底！"})
        else:
            pick_lines = ["**🎯 尾盘 8 条核心规则精选（新浪+Tushare双源K线 + CYQ筹码 + 30日排雷）**"]
            for i, s in enumerate(stocks[:6], start=1):
                badge_str = f" `{' '.join(s.get('inst_badges') or [])}`" if s.get("inst_badges") else ""
                pick_lines.append(
                    f"{i}. **{s['name']} ({s['code']})** `{s['pct']:+.2f}%` ¥{s['price']}｜{s['sector']}{badge_str}\n"
                    f"   评分 `{s['score']}`｜CYQ止盈 **¥{s['chip_pressure']}**｜建议止损 **¥{s['stop_loss']}**｜盈亏比 `{s['risk_reward_ratio']}:1`"
                )
            if not stocks:
                pick_lines.append("当前盘面暂无完全满足全部 8 条硬规则与防坑体检的标的，宁缺毋滥。")
            elements.append({"tag": "markdown", "content": "\n".join(pick_lines)})

        if intercepted:
            inter_txt = "、".join([f"{x['name']}({(x.get('warnings') or ['风控'])[0]})" for x in intercepted[:5]])
            elements.append({"tag": "markdown", "content": f"🛡 **复选风控自动拦截（{len(intercepted)}只）**：{inter_txt}"})

    # 3. 龙虎榜席位穿透速览
    if lhb_data and (lhb_data.get("top_funds") or []):
        elements.append({"tag": "hr"})
        lhb_lines = [f"**🏛 龙虎榜机构/游资席位穿透（{lhb_data.get('trade_date', trade_date)} · 涨停 {lhb_data.get('limit_up_count', 0)} 家）**"]
        for row in (lhb_data.get("top_funds") or [])[:5]:
            seats = row.get("seat_penetration") or {}
            b1 = (seats.get("buy_top3") or [{}])[0]
            b1_txt = f"{b1.get('dept', '')}({b1.get('tag', '')})" if b1.get("dept") else "席位见台账"
            warn = " `⚠拉萨扎堆`" if seats.get("lasa_warning") else ""
            lhb_lines.append(
                f"• **{row['name']}({row['code']})** `{row['pct']:+.2f}%` 净买 `{row['net_buy']}`{warn}｜主买：{b1_txt}"
            )
        elements.append({"tag": "markdown", "content": "\n".join(lhb_lines)})

    # 4. 三大深度投研核心结论
    if articles:
        elements.append({"tag": "hr"})
        res_lines = ["**📚 深度投研核心结论（完整长文已自动存入飞书多维表格「鲸鱼深度投研复盘」）**"]
        for item in articles[:3]:
            col_t = item.get("column_title", "投研")
            art = item.get("article") or item
            concs = art.get("key_conclusions") or art.get("highlights") or []
            bullets = "\n".join([f"  ↳ {c}" for c in concs[:3]]) if concs else f"  ↳ {art.get('title', '')}"
            res_lines.append(f"• **【{col_t}】** {art.get('title', '')}\n{bullets}")
        elements.append({"tag": "markdown", "content": "\n".join(res_lines)})

    # 5. 当日最新 5 条实时财经重点快讯
    if live_news:
        elements.append({"tag": "hr"})
        news_lines = ["**📰 实时财经重点快讯（最新直连）**"]
        for n in live_news[:5]:
            tm = n.get("time", "")
            body = str(n.get("content") or n.get("title") or "").strip().replace("\n", " ")
            if len(body) > 95:
                body = body[:94] + "…"
            if body:
                news_lines.append(f"• `{tm}` {body}")
        if len(news_lines) > 1:
            elements.append({"tag": "markdown", "content": "\n".join(news_lines)})

    if broker_alerts:
        elements.append({"tag": "hr"})
        al_lines = ["**🚨 持仓止盈止损实时预警**"]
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
                    "content": "完整数据、深度长文、龙虎榜席位与行业看板已同步写入飞书多维表格 4 表台账。以上内容仅供量化研究复盘，不构成投资建议。",
                }
            ],
        }
    )

    header_title = card_title or f"🐳 鲸鱼智投机构级全景复盘与精选 ({trade_date})"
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


def _batch_write_bitable(
    client: httpx.Client,
    app_token: str,
    table_id: str,
    records: List[Dict[str, Any]],
    label: str,
    errors: List[str],
) -> int:
    if not table_id or not records:
        return 0
    r = client.post(
        f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create",
        json={"records": records},
    )
    r.raise_for_status()
    d = r.json()
    if d.get("code") == 0:
        return len(records)
    errors.append(f"Bitable {label} error: {d.get('msg')}")
    return 0


def sync_daily_to_feishu(
    tail_result: Dict[str, Any],
    articles: List[Dict[str, Any]],
    broker_alerts: Optional[List[Dict[str, Any]]] = None,
    trade_date: Optional[str] = None,
    card_title: Optional[str] = None,
    include_picks: bool = True,
    live_news: Optional[List[Dict[str, Any]]] = None,
    lhb_data: Optional[Dict[str, Any]] = None,
    global_board: Optional[Dict[str, Dict[str, Any]]] = None,
    sectors: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """执行飞书 v4.0 四表联动同步 + 飞书群全景交互卡片推送"""
    td = trade_date or latest_trading_day()
    picks_records = build_picks_bitable_records(td, tail_result) if include_picks else []
    research_records = build_research_bitable_records(td, articles) if articles else []
    lhb_records = build_lhb_bitable_records(td, lhb_data)
    macro_records = build_macro_bitable_records(td, global_board, sectors)
    card_payload = build_feishu_interactive_card(
        td,
        tail_result,
        articles,
        broker_alerts,
        card_title=card_title,
        include_picks=include_picks,
        live_news=live_news,
        lhb_data=lhb_data,
        global_board=global_board,
        sectors=sectors,
    )

    webhook_url = os.environ.get("WEBHOOK_FEISHU", "").strip()
    webhook_secret = os.environ.get("FEISHU_WEBHOOK_SECRET", "").strip()
    app_id = os.environ.get("FEISHU_APP_ID", "").strip()
    app_secret = os.environ.get("FEISHU_APP_SECRET", "").strip()
    bitable_token = os.environ.get("FEISHU_BITABLE_APP_TOKEN", "").strip()
    picks_table_id = os.environ.get("FEISHU_PICKS_TABLE_ID", "").strip()
    research_table_id = os.environ.get("FEISHU_RESEARCH_TABLE_ID", "").strip()
    lhb_table_id = os.environ.get("FEISHU_LHB_TABLE_ID", "").strip()
    macro_table_id = os.environ.get("FEISHU_MACRO_TABLE_ID", "").strip()

    result: Dict[str, Any] = {
        "ok": True,
        "trade_date": td,
        "webhook_sent": False,
        "bitable_picks_written": 0,
        "bitable_research_written": 0,
        "bitable_lhb_written": 0,
        "bitable_macro_written": 0,
        "dry_run": not (webhook_url or (app_id and app_secret and bitable_token)),
        "errors": [],
        "preview": {
            "picks_rows_count": len(picks_records),
            "research_rows_count": len(research_records),
            "lhb_rows_count": len(lhb_records),
            "macro_rows_count": len(macro_records),
            "card_title": card_payload["card"]["header"]["title"]["content"],
        },
    }

    if webhook_url:
        try:
            body = dict(card_payload)
            if webhook_secret:
                ts = str(int(time.time()))
                body["timestamp"] = ts
                body["sign"] = _feishu_webhook_sign(webhook_secret, ts)
            with httpx.Client(timeout=12.0) as client:
                r = client.post(webhook_url, json=body)
                r.raise_for_status()
                resp_json = r.json()
                if resp_json.get("code", 0) == 0:
                    result["webhook_sent"] = True
                else:
                    result["errors"].append(f"Feishu webhook error: {resp_json.get('msg')}")
        except Exception as e:
            result["errors"].append(f"Feishu webhook exception: {e}")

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
            with httpx.Client(timeout=15.0, headers=headers) as client:
                if is_wiki or not clean_tok.startswith("bas"):
                    rw = client.get(f"{FEISHU_API_BASE}/wiki/v2/spaces/get_node", params={"token": clean_tok})
                    if rw.status_code == 200 and rw.json().get("code") == 0:
                        node = (rw.json().get("data") or {}).get("node") or {}
                        if node.get("obj_type") == "bitable" and node.get("obj_token"):
                            clean_tok = str(node["obj_token"])

                result["bitable_picks_written"] = _batch_write_bitable(
                    client, clean_tok, picks_table_id, picks_records, "picks", result["errors"]
                )
                result["bitable_research_written"] = _batch_write_bitable(
                    client, clean_tok, research_table_id, research_records, "research", result["errors"]
                )
                result["bitable_lhb_written"] = _batch_write_bitable(
                    client, clean_tok, lhb_table_id, lhb_records, "lhb", result["errors"]
                )
                result["bitable_macro_written"] = _batch_write_bitable(
                    client, clean_tok, macro_table_id, macro_records, "macro", result["errors"]
                )
        except Exception as e:
            result["errors"].append(f"Feishu Bitable exception: {e}")

    status_txt = "dry_run" if result["dry_run"] else ("ok" if not result["errors"] else "partial")
    record_job_run(
        "feishu_sync",
        status_txt,
        "feishu_open_api",
        f"选股={result['bitable_picks_written']}, 投研={result['bitable_research_written']}, 龙虎榜={result['bitable_lhb_written']}, 宏观行业={result['bitable_macro_written']}, 卡片={result['webhook_sent']}",
    )
    return result
