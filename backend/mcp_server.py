#!/usr/bin/env python3
"""鲸鱼智投（Jingyu Zhitou）标准 MCP Server（JSON-RPC 2.0 over stdio）

零额外第三方依赖，可直接接入 Antigravity / Cursor / Claude Desktop：
- 配置文件见仓库根目录 `.mcp.json` 与 `.agents/mcp_config.json`
- 提供 6 个核心量化与飞书运维 MCP 工具：
  1. jingyu_tail_screen       -> 运行尾盘 8 条核心规则 + 第0条熔断 + 龙虎榜机构金标选股
  2. jingyu_diagnose_stock    -> 诊断任意 A 股（CYQ筹码 + 30日公告排雷 + AI多空辩论）
  3. jingyu_daily_research    -> 读取或实时生成今日金字塔深度投研（财经早读 / 首席观点 / 龙虎榜席位穿透）
  4. jingyu_sync_feishu       -> 一键将今日选股与深度复盘同步至飞书多维表格（Bitable）及飞书群交互卡片
  5. jingyu_data_sources      -> 查看/调用多源免费行情适配器（内置免费源 / Tushare Pro / AkShare / Choice·聚宽接口位）
  6. jingyu_broker_positions  -> 查看实盘券商 QMT 桥接 / CSV 导入 / 模拟盘持仓及实时 CYQ 止盈止损预警
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

# 确保可直接从任意工作目录启动
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.env_loader import load_local_env

load_local_env()

from app.config import DEFAULT_TAIL_PARAMS
from app.database import init_db, list_db_research_articles, list_paper_positions
from app.data.provider import get_live_spot_and_sectors, get_stock_by_code
from app.data.seed_data import RESEARCH_COLUMNS
from app.data.trading_calendar import latest_trading_day
from app.services import content_generator
from app.services.feishu_sync import sync_daily_to_feishu
from app.strategies.tail_session import analyze_review_four_dimensions, run_tail_strategy

SERVER_INFO = {
    "name": "jingyu-zhitou-mcp",
    "version": "3.1.0",
}

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "jingyu_tail_screen",
        "description": "运行鲸鱼智投 14:30 尾盘 8 条核心规则（海选4条+复选5维体检+30日公告排雷+龙虎榜机构反哺），返回大盘第0条情绪温度、精选股池与风控拦截名单。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {
                    "type": "string",
                    "enum": ["bull", "balanced", "defense"],
                    "description": "可选参数档位：bull(牛市进攻) / balanced(震荡标准) / defense(弱市防守)",
                },
            },
        },
    },
    {
        "name": "jingyu_diagnose_stock",
        "description": "对单只 A 股执行完整体检：十全十美/趋势王指标、CYQ换手衰减筹码压力与止损价、30日公开公告排雷、龙虎榜机构金标及 AI 多空辩论终审。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "6位A股代码，如 000795、002439"},
            },
            "required": ["code"],
        },
    },
    {
        "name": "jingyu_daily_research",
        "description": "获取或实时生成金字塔结构深度投研文章（先30秒核心重点结论 → 再机构级深度全文）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "column": {
                    "type": "string",
                    "enum": ["morning", "chief", "lhb"],
                    "description": "栏目：morning(财经早读) / chief(首席观点) / lhb(龙虎榜席位穿透复盘)",
                },
                "regenerate": {
                    "type": "boolean",
                    "description": "是否强制重新实时抓取并生成今日最新一篇（默认 false 读取最新入库文章）",
                },
            },
            "required": ["column"],
        },
    },
    {
        "name": "jingyu_sync_feishu",
        "description": "把今日尾盘量化选股结果、三大深度投研重点结论及持仓止盈止损预警，自动同步至飞书多维表格（Bitable）与飞书群交互式富文本卡片。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_research": {
                    "type": "boolean",
                    "description": "是否同时同步三大投研复盘摘要（默认 true）",
                },
            },
        },
    },
    {
        "name": "jingyu_data_sources",
        "description": "查看多源行情适配器状态（内置东方财富/新浪/腾讯免费实时源、Tushare Pro 免费积分接口、AkShare 开源接口及 Choice/聚宽标准适配位），可选测试拉取单股日线或基本面。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "可选：6位A股代码，用于测试多源日线/每日基本面拉取"},
            },
        },
    },
    {
        "name": "jingyu_broker_positions",
        "description": "查看已同步的外部实盘券商（QMT/miniQMT桥接或CSV导入）与模拟账户持仓，输出实时浮盈浮亏与 CYQ 止盈/止损触发预警。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {"type": "string", "description": "用户ID，默认 whale_admin"},
            },
        },
    },
]


def _get_latest_articles() -> List[Dict[str, Any]]:
    col_titles = {"morning": "财经早读", "chief": "首席观点", "lhb": "龙虎榜复盘"}
    out: List[Dict[str, Any]] = []
    for k, title in col_titles.items():
        db_arts = list_db_research_articles(k, limit=1)
        art = db_arts[0] if db_arts else RESEARCH_COLUMNS[k]["articles"][0]
        out.append({"column_key": k, "column_title": title, "article": art})
    return out


def _call_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    init_db()
    if name == "jingyu_tail_screen":
        from app.config import DEFAULT_TAIL_PARAMS, STRATEGY_PRESETS, TailStrategyParams
        from app.strategies.live_pipeline import scan_tail_live
        preset = args.get("preset")
        params = TailStrategyParams(**STRATEGY_PRESETS[preset]["params"]) if preset in STRATEGY_PRESETS else DEFAULT_TAIL_PARAMS
        res = scan_tail_live(params=params, save_snapshot=False, lock_snapshot=False, force_refresh=False)
        return {
            "trade_date": latest_trading_day(),
            "preset": preset or "default",
            "market_regime": res.get("market_regime"),
            "selected_count": len(res.get("stocks", [])),
            "stocks": [
                {
                    "code": s["code"], "name": s["name"], "sector": s["sector"],
                    "price": s["price"], "pct": s["pct"], "score": s["score"],
                    "stop_loss": s["stop_loss"], "chip_pressure": s["chip_pressure"],
                    "inst_badges": s.get("inst_badges", []),
                }
                for s in res.get("stocks", [])[:12]
            ],
            "intercepted": [
                {"code": x["code"], "name": x["name"], "warnings": x.get("warnings", [])}
                for x in res.get("intercepted", [])[:8]
            ],
        }

    if name == "jingyu_diagnose_stock":
        code = str(args.get("code") or "000795").zfill(6)
        st = get_stock_by_code(code)
        if not st:
            return {"error": f"未找到股票代码 {code}"}
        rev = analyze_review_four_dimensions(st, DEFAULT_TAIL_PARAMS)
        return {
            "stock": {"code": st["code"], "name": st["name"], "price": st["price"], "pct": st["pct"], "sector": st["sector"]},
            "review": rev,
        }

    if name == "jingyu_daily_research":
        col = args.get("column", "chief")
        if args.get("regenerate"):
            if col == "morning":
                art = content_generator.generate_daily_morning_brief()
            elif col == "lhb":
                art = content_generator.generate_daily_lhb_review()
            else:
                art = content_generator.generate_daily_chief_insight()
            return {"column": col, "regenerated": True, "article": art}
        db_arts = list_db_research_articles(col, limit=1)
        art = db_arts[0] if db_arts else RESEARCH_COLUMNS.get(col, RESEARCH_COLUMNS["chief"])["articles"][0]
        return {"column": col, "regenerated": False, "article": art}

    if name == "jingyu_sync_feishu":
        from app.strategies.live_pipeline import scan_tail_live
        tail_res = scan_tail_live(save_snapshot=False, lock_snapshot=False, force_refresh=False)
        arts = _get_latest_articles() if args.get("include_research", True) else []
        from app.services.broker_sync import get_enriched_positions_summary
        port = get_enriched_positions_summary("whale_admin")
        alerts = [p for p in port["open_positions"] if p["alert"]["level"] in ("stop_loss", "take_profit", "near_stop")]
        return sync_daily_to_feishu(tail_res, arts, broker_alerts=alerts)

    if name == "jingyu_data_sources":
        from app.data.multi_source_adapter import get_multi_source_adapter
        adapter = get_multi_source_adapter()
        status = adapter.status()
        code = args.get("code")
        if code:
            status["sample_basic"] = adapter.fetch_daily_basic(str(code).zfill(6))
        return status

    if name == "jingyu_broker_positions":
        from app.services.broker_sync import get_enriched_positions_summary
        uid = str(args.get("user_id") or "whale_admin")
        return get_enriched_positions_summary(uid)

    return {"error": f"Unknown tool: {name}"}


def handle_rpc_message(msg: Dict[str, Any]) -> Any:
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tname = params.get("name", "")
        targs = params.get("arguments") or {}
        try:
            payload = _call_tool(tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Tool execution error: {e}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        resp = handle_rpc_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
