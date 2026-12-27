"""鲸鱼智投 - 外部实盘券商（QMT/miniQMT/PTrade 桥接）& 持仓 CSV 自动同步与止盈止损预警引擎

说明（A股合规架构）：
- 国内个人实盘券商不开放公网 HTTP 查持仓/下单 API；
- 本模块采用业内标准合规模式：
  1) `qmt_live` / `ptrade_bridge`：用户在本地电脑运行 `backend/scripts/qmt_bridge_client.py`，读取本地券商客户端真实持仓并加密推送到本网关；
  2) `broker_csv`：支持直接粘贴或上传同花顺 / 东方财富 / 华泰 / 通达信导出的持仓 CSV 文本一键解析同步；
  3) `paper_sim`：与内置模拟持仓统一合并展示，全部持仓自动绑定 CYQ 筹码压力止盈位与建议止损价并触发实时预警！
"""

import csv
import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.data.provider import get_live_spot_and_sectors, get_stock_by_code
from app.database import get_conn, list_paper_positions
from app.indicators.cyq_chips import compute_cyq_distribution


def init_broker_tables() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS broker_positions (
            user_id TEXT NOT NULL,
            account_source TEXT NOT NULL,
            account_label TEXT DEFAULT '',
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            shares INTEGER NOT NULL,
            available_shares INTEGER DEFAULT 0,
            cost_price REAL NOT NULL,
            stop_loss REAL NOT NULL,
            target_pressure REAL NOT NULL,
            synced_at TEXT NOT NULL,
            PRIMARY KEY (user_id, account_source, code)
        )
        """
    )
    conn.commit()
    conn.close()


def _estimate_risk_levels(code: str, cost_price: float) -> tuple:
    """为外部券商同步进来的持仓自动测算真实 CYQ 筹码压力位与建议止损价"""
    st = get_stock_by_code(code)
    cur_p = float(st["price"]) if st else cost_price
    if st and st.get("klines"):
        try:
            cyq = compute_cyq_distribution(st["klines"], latest_turnover_pct=float(st.get("turnover") or 6.0))
            pressure = round(max(float(cyq.get("upper_pressure") or cur_p * 1.09), cur_p * 1.05), 2)
            support = float(cyq.get("lower_support") or cur_p * 0.95)
            stop_loss = round(max(min(support, cost_price * 0.96), cost_price * 0.93), 2)
            return stop_loss, pressure
        except Exception:
            pass
    return round(cost_price * 0.95, 2), round(cost_price * 1.10, 2)


def _eval_position_alert(cur_price: float, stop_loss: float, target_pressure: float) -> Dict[str, str]:
    if cur_price <= stop_loss:
        return {"level": "stop_loss", "label": "🚨 触及止损线·建议果断止损", "color": "#DC2626"}
    if cur_price >= target_pressure:
        return {"level": "take_profit", "label": "🎯 到达CYQ压力区·建议分批止盈", "color": "#059669"}
    if cur_price <= stop_loss * 1.015:
        return {"level": "near_stop", "label": "⚠ 逼近止损位·密切盯盘", "color": "#D97706"}
    return {"level": "safe", "label": "📈 持仓安全运行中", "color": "#2563EB"}


def sync_external_positions(
    user_id: str,
    account_source: str,
    positions: List[Dict[str, Any]],
    account_label: str = "",
    replace_existing: bool = True,
) -> Dict[str, Any]:
    """将 QMT / PTrade / CSV 解析后的全量持仓同步写入 SQLite，自动补齐 CYQ 止盈止损线"""
    init_broker_tables()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_conn()
    cur = conn.cursor()

    if replace_existing:
        cur.execute(
            "DELETE FROM broker_positions WHERE user_id = ? AND account_source = ?",
            (user_id, account_source),
        )

    synced_count = 0
    for p in positions:
        raw_code = str(p.get("code") or "").strip().split(".")[0]
        if not raw_code or not raw_code.isdigit():
            continue
        code = raw_code.zfill(6)
        shares = int(float(p.get("shares") or 0))
        if shares <= 0:
            continue
        avail = int(float(p.get("available_shares", shares)))
        cost = round(float(p.get("cost_price") or p.get("entry_price") or 0), 3)
        if cost <= 0:
            continue
        name = str(p.get("name") or "").strip()
        if not name:
            st = get_stock_by_code(code)
            name = st["name"] if st else code

        est_stop, est_pressure = _estimate_risk_levels(code, cost)
        stop_loss = round(float(p.get("stop_loss") or est_stop), 2)
        pressure = round(float(p.get("target_pressure") or est_pressure), 2)

        cur.execute(
            """
            INSERT INTO broker_positions (
                user_id, account_source, account_label, code, name,
                shares, available_shares, cost_price, stop_loss, target_pressure, synced_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, account_source, code) DO UPDATE SET
                account_label = excluded.account_label,
                name = excluded.name,
                shares = excluded.shares,
                available_shares = excluded.available_shares,
                cost_price = excluded.cost_price,
                stop_loss = excluded.stop_loss,
                target_pressure = excluded.target_pressure,
                synced_at = excluded.synced_at
            """,
            (user_id, account_source, account_label, code, name, shares, avail, cost, stop_loss, pressure, now_str),
        )
        synced_count += 1

    conn.commit()
    conn.close()
    summary = get_enriched_positions_summary(user_id)
    return {
        "ok": True,
        "account_source": account_source,
        "synced_count": synced_count,
        "synced_at": now_str,
        "alerts_count": summary["summary"]["alerts_count"],
        "open_positions": summary["open_positions"],
    }


def parse_broker_csv(raw_text: str) -> List[Dict[str, Any]]:
    """兼容解析同花顺 / 东方财富 / 华泰 / 通达信导出的持仓 CSV 或制表符文本"""
    cleaned = raw_text.strip().lstrip("\ufeff")
    if not cleaned:
        return []

    delimiter = "\t" if "\t" in cleaned.splitlines()[0] else ","
    reader = csv.DictReader(io.StringIO(cleaned), delimiter=delimiter)
    if not reader.fieldnames:
        return []

    code_keys = ("证券代码", "股票代码", "代码", "code", "Code")
    name_keys = ("证券名称", "股票名称", "名称", "name", "Name")
    share_keys = ("股票余额", "持仓数量", "当前持仓", "证券数量", "数量", "shares", "volume")
    avail_keys = ("可用余额", "可用数量", "可卖数量", "available_shares")
    cost_keys = ("成本价", "参考成本价", "保本价", "买入均价", "cost_price", "entry_price")

    def _pick(row: Dict[str, Any], keys: tuple) -> str:
        for k in keys:
            if k in row and str(row[k]).strip():
                return str(row[k]).strip()
        for rk, rv in row.items():
            if rk and any(k in rk for k in keys) and str(rv).strip():
                return str(rv).strip()
        return ""

    parsed: List[Dict[str, Any]] = []
    for row in reader:
        code = _pick(row, code_keys)
        shares_s = _pick(row, share_keys).replace(",", "")
        cost_s = _pick(row, cost_keys).replace(",", "")
        if not code or not shares_s or not cost_s:
            continue
        try:
            shares = int(float(shares_s))
            cost = float(cost_s)
        except ValueError:
            continue
        avail_s = _pick(row, avail_keys).replace(",", "")
        avail = int(float(avail_s)) if avail_s else shares
        parsed.append(
            {
                "code": code,
                "name": _pick(row, name_keys),
                "shares": shares,
                "available_shares": avail,
                "cost_price": cost,
            }
        )
    return parsed


def get_enriched_positions_summary(user_id: str) -> Dict[str, Any]:
    """合并外部实盘券商同步持仓（QMT/CSV）与内置模拟持仓，输出统一实时盈亏与预警"""
    init_broker_tables()
    spot_map = {s["code"]: s for s in get_live_spot_and_sectors(force_refresh=False)["stocks"]}

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM broker_positions WHERE user_id = ? ORDER BY synced_at DESC", (user_id,))
    broker_rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    paper_rows = [r for r in list_paper_positions(user_id) if r["status"] == "open"]

    open_positions: List[Dict[str, Any]] = []
    total_cost = 0.0
    total_pnl = 0.0
    alerts_count = 0

    for r in broker_rows:
        live = spot_map.get(r["code"])
        cur_p = float(live["price"]) if live else float(r["cost_price"])
        pnl_pct = round((cur_p - r["cost_price"]) / max(r["cost_price"], 0.01) * 100, 2)
        pnl_amt = round((cur_p - r["cost_price"]) * r["shares"], 2)
        alert = _eval_position_alert(cur_p, r["stop_loss"], r["target_pressure"])
        if alert["level"] in ("stop_loss", "take_profit", "near_stop"):
            alerts_count += 1
        total_cost += r["cost_price"] * r["shares"]
        total_pnl += pnl_amt
        open_positions.append(
            {
                "account_source": r["account_source"],
                "account_label": r["account_label"] or ("实盘QMT" if r["account_source"] == "qmt_live" else "券商CSV导入"),
                "code": r["code"],
                "name": r["name"],
                "shares": r["shares"],
                "available_shares": r["available_shares"],
                "entry_price": r["cost_price"],
                "current_price": round(cur_p, 2),
                "stop_loss": r["stop_loss"],
                "target_pressure": r["target_pressure"],
                "pnl_pct": pnl_pct,
                "pnl_amount": pnl_amt,
                "alert": alert,
                "synced_at": r["synced_at"],
            }
        )

    for r in paper_rows:
        live = spot_map.get(r["code"])
        cur_p = float(live["price"]) if live else float(r["entry_price"])
        pnl_pct = round((cur_p - r["entry_price"]) / max(r["entry_price"], 0.01) * 100, 2)
        pnl_amt = round((cur_p - r["entry_price"]) * r["shares"], 2)
        alert = _eval_position_alert(cur_p, r["stop_loss"], r["target_pressure"])
        if alert["level"] in ("stop_loss", "take_profit", "near_stop"):
            alerts_count += 1
        total_cost += r["entry_price"] * r["shares"]
        total_pnl += pnl_amt
        open_positions.append(
            {
                "account_source": "paper_sim",
                "account_label": "内置模拟盘",
                "code": r["code"],
                "name": r["name"],
                "shares": r["shares"],
                "available_shares": r["shares"],
                "entry_price": r["entry_price"],
                "current_price": round(cur_p, 2),
                "stop_loss": r["stop_loss"],
                "target_pressure": r["target_pressure"],
                "pnl_pct": pnl_pct,
                "pnl_amount": pnl_amt,
                "alert": alert,
                "synced_at": r.get("opened_at", ""),
            }
        )

    return {
        "summary": {
            "total_positions": len(open_positions),
            "broker_synced_count": len(broker_rows),
            "paper_count": len(paper_rows),
            "alerts_count": alerts_count,
            "total_pnl_amount": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl / max(total_cost, 1.0) * 100, 2),
        },
        "open_positions": open_positions,
    }
