"""鲸鱼智投 - 多源容灾免费公开 A 股实时数据抓取器（东方财富 / 腾讯财经 / 新浪财经）

自动容灾策略（国内外网络均稳定直连）：
1. fetch_a_share_spot()         -> 优先新浪财经全市场涨幅排行（含流通市值/换手率/成交额），备选东方财富 push2
2. fetch_sector_rankings()      -> 优先新浪行业板块涨跌幅，备选东方财富板块榜
3. fetch_stock_kline(code)      -> 优先腾讯财经前复权日K线（近65日），备选东方财富 push2his
4. fetch_stock_intraday(code)   -> 优先腾讯财经当日1分钟分时曲线 + 实时量比，备选东方财富 trends2
5. fetch_live_news(channel)     -> 东方财富 7x24 / 财经 / 公司 / 基金 四频道实时快讯
6. fetch_lhb_and_ladder(date)   -> 东方财富真实涨停池（连板天梯）+ 龙虎榜净买入前列
"""

import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

import httpx

SH_TZ = ZoneInfo("Asia/Shanghai")

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer": "https://finance.sina.com.cn/",
}


def shanghai_now() -> datetime:
    return datetime.now(SH_TZ)


def tx_symbol(code: str) -> str:
    """将 6 位 A 股代码转换为腾讯/新浪前缀格式（sh600000 / sz000795）"""
    c = str(code).strip().zfill(6)
    prefix = "sh" if c.startswith(("5", "6", "9")) else "sz"
    return f"{prefix}{c}"


def secid_for_code(code: str) -> str:
    """东方财富 secid（沪市 1.xxxxxx / 深市 0.xxxxxx）"""
    c = str(code).strip().zfill(6)
    market = "1" if c.startswith(("5", "6", "9")) else "0"
    return f"{market}.{c}"


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        if val in (None, "-", ""):
            return default
        return float(val)
    except (TypeError, ValueError):
        return default


def _client(timeout: float = 8.0, referer: str = "https://finance.sina.com.cn/") -> httpx.Client:
    headers = dict(DEFAULT_HEADERS)
    headers["Referer"] = referer
    return httpx.Client(headers=headers, timeout=timeout, follow_redirects=True)


def _fetch_spot_sina(max_pages: int = 8, page_size: int = 100) -> List[Dict[str, Any]]:
    """新浪财经沪深A股实时涨幅排行（按涨幅降序抓取前 800 只最活跃上涨标的，完整覆盖 3%~5% 尾盘区间与强势股）"""
    url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
    rows: List[Dict[str, Any]] = []

    with _client(timeout=10.0, referer="https://finance.sina.com.cn/") as client:
        for page in range(1, max_pages + 1):
            resp = client.get(
                url,
                params={
                    "page": page,
                    "num": page_size,
                    "sort": "changepercent",
                    "asc": 0,
                    "node": "hs_a",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, list) or not data:
                break

            for row in data:
                code = str(row.get("code") or "").zfill(6)
                name = str(row.get("name") or "")
                price = _safe_float(row.get("trade"))
                if price <= 0 or "ST" in name.upper() or "退" in name or code.startswith(("4", "8", "9")):
                    continue

                pct = _safe_float(row.get("changepercent"))
                prev_close = _safe_float(row.get("settlement"), price)
                open_p = _safe_float(row.get("open"), price)
                high_p = _safe_float(row.get("high"), price)
                low_p = _safe_float(row.get("low"), price)
                early_gap = round((open_p - prev_close) / max(prev_close, 0.01) * 100, 2)
                turnover = _safe_float(row.get("turnoverratio"))
                market_cap = round(_safe_float(row.get("nmc")) / 10000.0, 2)  # 万元 -> 亿元
                amount = round(_safe_float(row.get("amount")) / 1e8, 2)  # 元 -> 亿元

                # 初筛阶段基于换手率给出保守量比预估，第二阶段拉腾讯实时分时会替换为精确量比
                est_vol_ratio = round(max(1.0, turnover / 4.0), 2) if turnover >= 4.0 else 0.9

                rows.append(
                    {
                        "code": code,
                        "name": name,
                        "pinyin": "",
                        "sector": "A股热点",
                        "price": round(price, 2),
                        "open": round(open_p, 2),
                        "high": round(high_p, 2),
                        "low": round(low_p, 2),
                        "prev_close": round(prev_close, 2),
                        "pct": round(pct, 2),
                        "early_gap": early_gap,
                        "early_vol_ratio": est_vol_ratio,
                        "volume_ratio": est_vol_ratio,
                        "turnover": round(turnover, 2),
                        "market_cap": market_cap,
                        "amount": amount,
                        "next_day_high": 0.0,
                    }
                )

            if len(data) < page_size:
                break
            # 一旦整页最低涨幅已经跌破 0.5%，说明已完整覆盖全部上涨与 3%~5% 候选池
            if rows and rows[-1]["pct"] < 0.5 and page >= 4:
                break

    return rows


def _fetch_spot_eastmoney(max_pages: int = 6, page_size: int = 800) -> List[Dict[str, Any]]:
    """东方财富沪深A股实时行情（国内服务器直连极速备选）"""
    url = "https://push2.eastmoney.com/api/qt/clist/get"
    all_rows: List[Dict[str, Any]] = []

    with _client(timeout=6.0, referer="https://quote.eastmoney.com/") as client:
        for page in range(1, max_pages + 1):
            resp = client.get(
                url,
                params={
                    "pn": page,
                    "pz": page_size,
                    "po": 1,
                    "np": 1,
                    "fltt": 2,
                    "invt": 2,
                    "fid": "f3",
                    "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23",
                    "fields": "f2,f3,f5,f6,f8,f10,f12,f14,f15,f16,f17,f18,f21,f100",
                },
            )
            resp.raise_for_status()
            data = resp.json().get("data") or {}
            diff = data.get("diff") or []
            if not diff:
                break

            for row in diff:
                code = str(row.get("f12", "")).zfill(6)
                name = str(row.get("f14", ""))
                price = _safe_float(row.get("f2"))
                if price <= 0 or "ST" in name.upper() or "退" in name:
                    continue
                pct = _safe_float(row.get("f3"))
                open_p = _safe_float(row.get("f17"), price)
                prev_close = _safe_float(row.get("f18"), price)
                vol_ratio = _safe_float(row.get("f10"), 1.0)
                all_rows.append(
                    {
                        "code": code,
                        "name": name,
                        "pinyin": "",
                        "sector": str(row.get("f100") or "综合行业"),
                        "price": round(price, 2),
                        "open": round(open_p, 2),
                        "high": round(_safe_float(row.get("f15"), price), 2),
                        "low": round(_safe_float(row.get("f16"), price), 2),
                        "prev_close": round(prev_close, 2),
                        "pct": round(pct, 2),
                        "early_gap": round((open_p - prev_close) / max(prev_close, 0.01) * 100, 2),
                        "early_vol_ratio": round(vol_ratio, 2),
                        "volume_ratio": round(vol_ratio, 2),
                        "turnover": round(_safe_float(row.get("f8")), 2),
                        "market_cap": round(_safe_float(row.get("f21")) / 1e8, 2),
                        "amount": round(_safe_float(row.get("f6")) / 1e8, 2),
                        "next_day_high": 0.0,
                    }
                )
            if len(diff) < page_size:
                break
    return all_rows


def fetch_a_share_spot(max_pages: int = 8, page_size: int = 100) -> List[Dict[str, Any]]:
    """抓取真实 A 股全市场活跃行情（自动在东财 / 新浪之间容灾切换）"""
    try:
        rows = _fetch_spot_eastmoney(max_pages=4, page_size=800)
        if len(rows) >= 100:
            return rows
    except Exception:
        pass
    return _fetch_spot_sina(max_pages=max_pages, page_size=page_size)


def fetch_sector_rankings() -> Dict[str, Dict[str, Any]]:
    """抓取行业板块实时涨跌幅（新浪财经 + 东方财富容灾）"""
    # 1. 尝试东方财富板块榜
    try:
        with _client(timeout=5.0, referer="https://quote.eastmoney.com/") as client:
            resp = client.get(
                "https://push2.eastmoney.com/api/qt/clist/get",
                params={
                    "pn": 1, "pz": 150, "po": 1, "np": 1, "fltt": 2, "invt": 2,
                    "fid": "f3", "fs": "m:90+t:2+f:!50", "fields": "f3,f12,f14,f104,f105",
                },
            )
            resp.raise_for_status()
            diff = (resp.json().get("data") or {}).get("diff") or []
            if diff:
                out: Dict[str, Dict[str, Any]] = {}
                for rank, row in enumerate(diff, start=1):
                    name = str(row.get("f14") or "").strip()
                    if name:
                        out[name] = {
                            "name": name,
                            "pct": round(_safe_float(row.get("f3")), 2),
                            "up_count": int(_safe_float(row.get("f104"))),
                            "down_count": int(_safe_float(row.get("f105"))),
                            "rank": rank,
                        }
                return out
    except Exception:
        pass

    # 2. 容灾切换新浪行业板块榜
    with _client(timeout=8.0, referer="https://finance.sina.com.cn/") as client:
        resp = client.get("https://vip.stock.finance.sina.com.cn/q/view/newSinaHy.php")
        resp.raise_for_status()
        text = resp.text
    m = re.search(r"=\s*(\{.*\})", text, re.S)
    if not m:
        return {}
    raw = json.loads(m.group(1))
    parsed_list = []
    for val in raw.values():
        parts = str(val).split(",")
        if len(parts) >= 6:
            parsed_list.append(
                {
                    "name": parts[1],
                    "pct": round(_safe_float(parts[5]), 2),
                    "stock_count": int(_safe_float(parts[2])),
                    "lead_stock": parts[12] if len(parts) > 12 else "",
                }
            )
    parsed_list.sort(key=lambda x: -x["pct"])
    return {
        item["name"]: {**item, "rank": idx}
        for idx, item in enumerate(parsed_list, start=1)
    }


def fetch_stock_kline(code: str, limit: int = 65) -> List[Dict[str, Any]]:
    """抓取单只股票真实前复权日 K 线（优先腾讯财经，全球直连极速稳定）"""
    sym = tx_symbol(code)
    url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
    with _client(timeout=8.0, referer="https://gu.qq.com/") as client:
        resp = client.get(url, params={"param": f"{sym},day,,,{limit},qfq"})
        resp.raise_for_status()
        node = (resp.json().get("data") or {}).get(sym) or {}
        raw_days = node.get("qfqday") or node.get("day") or []

    klines: List[Dict[str, Any]] = []
    prev_close = 0.0
    for row in raw_days:
        if len(row) < 6:
            continue
        open_p = round(_safe_float(row[1]), 2)
        close_p = round(_safe_float(row[2]), 2)
        high_p = round(_safe_float(row[3]), 2)
        low_p = round(_safe_float(row[4]), 2)
        vol = int(_safe_float(row[5]))
        pct = round((close_p - prev_close) / prev_close * 100, 2) if prev_close > 0 else 0.0
        amount = round(vol * close_p * 100 / 1e8, 2)
        klines.append(
            {
                "date": str(row[0]),
                "open": open_p,
                "close": close_p,
                "high": high_p,
                "low": low_p,
                "volume": vol,
                "amount": amount,
                "pct": pct,
            }
        )
        prev_close = close_p
    return klines


def fetch_stock_intraday(code: str) -> Dict[str, Any]:
    """抓取个股当日真实 1 分钟分时曲线 + 实时精确量比（腾讯财经）"""
    sym = tx_symbol(code)
    url = "https://web.ifzq.gtimg.cn/appstock/app/minute/query"
    with _client(timeout=8.0, referer="https://gu.qq.com/") as client:
        resp = client.get(url, params={"code": sym})
        resp.raise_for_status()
        node = (resp.json().get("data") or {}).get(sym) or {}

    qt_arr = (node.get("qt") or {}).get(sym) or []
    pre_close = _safe_float(qt_arr[4]) if len(qt_arr) > 4 else 0.0
    real_vol_ratio = _safe_float(qt_arr[49], 0.0) if len(qt_arr) > 49 else 0.0
    real_name = str(qt_arr[1]) if len(qt_arr) > 1 else ""
    real_price = _safe_float(qt_arr[3]) if len(qt_arr) > 3 else 0.0
    real_pct = _safe_float(qt_arr[32]) if len(qt_arr) > 32 else 0.0
    real_turnover = _safe_float(qt_arr[38]) if len(qt_arr) > 38 else 0.0
    real_mkt_cap = _safe_float(qt_arr[44]) if len(qt_arr) > 44 else 0.0

    raw_mins = (node.get("data") or {}).get("data") or []
    if not raw_mins or pre_close <= 0:
        return {
            "points": [],
            "tail_15m_jump": 0.0,
            "above_avg_ratio": 0.78,
            "is_tail_spike": False,
            "real_vol_ratio": real_vol_ratio,
        }

    parsed: List[Dict[str, Any]] = []
    above_cnt = 0
    for line in raw_mins:
        parts = str(line).split()
        if len(parts) < 4:
            continue
        hhmm = f"{parts[0][:2]}:{parts[0][2:4]}"
        price = _safe_float(parts[1])
        cum_vol = _safe_float(parts[2])
        cum_amt = _safe_float(parts[3])
        avg_p = (cum_amt / (cum_vol * 100.0)) if cum_vol > 0 else price
        pct = round((price - pre_close) / pre_close * 100, 2)
        if price >= avg_p * 0.999:
            above_cnt += 1
        parsed.append({"time": hhmm, "price": round(price, 2), "avg": round(avg_p, 2), "pct": pct})

    if not parsed:
        return {
            "points": [],
            "tail_15m_jump": 0.0,
            "above_avg_ratio": 0.78,
            "is_tail_spike": False,
            "real_vol_ratio": real_vol_ratio,
        }

    p_1415 = next((p for p in parsed if p["time"] >= "14:15"), parsed[max(0, len(parsed) - 16)])
    p_1430 = next((p for p in reversed(parsed) if p["time"] <= "14:35"), parsed[-1])
    tail_15m_jump = round(p_1430["pct"] - p_1415["pct"], 2)
    above_avg_ratio = round(above_cnt / max(len(parsed), 1), 2)

    step = max(1, len(parsed) // 12)
    sampled = parsed[::step]
    if sampled[-1] != parsed[-1]:
        sampled.append(parsed[-1])

    return {
        "points": sampled,
        "tail_15m_jump": tail_15m_jump,
        "above_avg_ratio": above_avg_ratio,
        "is_tail_spike": tail_15m_jump >= 2.2 and above_avg_ratio < 0.65,
        "real_vol_ratio": round(real_vol_ratio, 2),
        "real_quote": {
            "name": real_name,
            "price": round(real_price, 2),
            "pct": round(real_pct, 2),
            "turnover": round(real_turnover, 2),
            "market_cap": round(real_mkt_cap, 2),
        },
    }


def fetch_live_news(channel: str = "7x24", page_size: int = 30) -> List[Dict[str, Any]]:
    """抓取真实实时财经快讯（东方财富 7x24 / 财经 / 公司 / 基金 四频道）"""
    col_map = {"7x24": "102", "财经": "103", "公司": "104", "基金": "105"}
    col = col_map.get(channel, "102")
    url = "https://np-weblist.eastmoney.com/comm/web/getFastNewsList"
    params = {
        "client": "web",
        "biz": "web_724",
        "fastColumn": col,
        "sortEnd": "",
        "pageSize": page_size,
        "req_trace": str(int(shanghai_now().timestamp() * 1000)),
    }

    with _client(timeout=8.0, referer="https://kuaixun.eastmoney.com/") as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        fast_list = (resp.json().get("data") or {}).get("fastNewsList") or []

    now = shanghai_now()
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    date_label = f"今天，{now.month}月{now.day}日，{weekdays[now.weekday()]}"

    items: List[Dict[str, Any]] = []
    for idx, row in enumerate(fast_list):
        title = str(row.get("title") or "").strip()
        summary = str(row.get("summary") or title).strip()
        show_time = str(row.get("showTime") or "")
        hhmm = show_time[11:16] if len(show_time) >= 16 else now.strftime("%H:%M")
        code_id = str(row.get("code") or f"{channel}-{idx}")
        important = str(row.get("titleColor") or "") in ("3", "red") or ("证监会" in summary or "央行" in summary or "国务院" in summary)

        if channel == "7x24":
            items.append(
                {
                    "id": code_id,
                    "time": hhmm,
                    "date_label": date_label,
                    "content": summary or title,
                    "important": important,
                }
            )
        else:
            items.append(
                {
                    "id": code_id,
                    "title": title or summary[:46],
                    "summary": summary[:120] if summary and summary != title else "",
                    "source": "东方财富快讯",
                    "time": show_time[5:16] if len(show_time) >= 16 else hhmm,
                }
            )
    return items


def fetch_lhb_and_ladder(trade_date_compact: Optional[str] = None) -> Dict[str, Any]:
    """抓取当日真实龙虎榜净买入前列（Top 8）+ 涨停连板天梯 + 行业涨停分布"""
    dt_str = trade_date_compact or shanghai_now().strftime("%Y%m%d")
    iso_date = f"{dt_str[:4]}-{dt_str[4:6]}-{dt_str[6:8]}"

    top_funds: List[Dict[str, Any]] = []
    ladder_map: Dict[int, List[Dict[str, str]]] = {}
    sector_zt_counts: Dict[str, int] = {}
    zt_sector_by_code: Dict[str, str] = {}
    limit_up_count = 0

    with _client(timeout=10.0, referer="https://quote.eastmoney.com/") as client:
        try:
            zt_resp = client.get(
                "https://push2ex.eastmoney.com/getTopicZTPool",
                params={
                    "ut": "7eea3edcaed734bea9cbfc24409ed989",
                    "dpt": "wz.ztzt",
                    "Pageindex": 0,
                    "pagesize": 150,
                    "sort": "lbc:desc",
                    "date": dt_str,
                },
            )
            zt_data = (zt_resp.json().get("data") or {}).get("pool") or []
            limit_up_count = len(zt_data)
            for row in zt_data:
                lbc = int(_safe_float(row.get("lbc"), 1))
                code = str(row.get("c") or "").zfill(6)
                name = str(row.get("n") or "").strip()
                hy = str(row.get("hybk") or "").strip()
                if hy:
                    sector_zt_counts[hy] = sector_zt_counts.get(hy, 0) + 1
                    if code:
                        zt_sector_by_code[code] = hy
                if lbc >= 2 and name:
                    ladder_map.setdefault(lbc, []).append({"code": code, "name": name, "sector": hy})
        except Exception:
            pass

        try:
            lhb_resp = client.get(
                "https://datacenter-web.eastmoney.com/api/data/v1/get",
                params={
                    "sortColumns": "BILLBOARD_NET_AMT",
                    "sortTypes": "-1",
                    "pageSize": 20,
                    "pageNumber": 1,
                    "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW",
                    "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,EXPLANATION,BILLBOARD_NET_AMT,CHANGE_RATE",
                    "filter": f"(TRADE_DATE='{iso_date}')",
                },
            )
            rows = (lhb_resp.json().get("result") or {}).get("data") or []
            seen = set()
            for row in rows:
                code = str(row.get("SECURITY_CODE") or "").zfill(6)
                if not code or code in seen:
                    continue
                seen.add(code)
                net_amt = round(_safe_float(row.get("BILLBOARD_NET_AMT")) / 1e8, 2)
                chg = round(_safe_float(row.get("CHANGE_RATE")), 2)
                sec = zt_sector_by_code.get(code) or "龙虎榜焦点"
                top_funds.append(
                    {
                        "code": code,
                        "name": str(row.get("SECURITY_NAME_ABBR") or code),
                        "sector": sec,
                        "pct": chg,
                        "net_buy": f"{net_amt:.2f}亿元",
                        "reason": str(row.get("EXPLANATION") or "日涨幅偏离值达标上榜"),
                    }
                )
                if len(top_funds) >= 8:
                    break
        except Exception:
            pass

    label_names = {2: "二板", 3: "三板", 4: "四板", 5: "五板", 6: "六板", 7: "七板"}
    ladder: List[Dict[str, Any]] = []
    for board in sorted(ladder_map.keys(), reverse=True):
        lbl = label_names.get(board, f"{board}板")
        ladder.append(
            {
                "level": lbl,
                "boards": board,
                "stocks": [x["name"] for x in ladder_map[board][:10]],
                "items": ladder_map[board][:10],
            }
        )

    sector_ranks = [
        {"sector": k, "count": v}
        for k, v in sorted(sector_zt_counts.items(), key=lambda kv: -kv[1])[:6]
    ]

    return {
        "trade_date": iso_date,
        "limit_up_count": limit_up_count,
        "top_funds": top_funds,
        "ladder": ladder,
        "sector_ranks": sector_ranks,
    }


def fetch_global_markets() -> List[Dict[str, Any]]:
    """抓取隔夜美股三大指数与港股恒生指数真实收盘点位与涨跌幅（腾讯财经）"""
    url = "https://qt.gtimg.cn/q=usDJI,usINX,usIXIC,hkHSI"
    with _client(timeout=8.0, referer="https://gu.qq.com/") as client:
        resp = client.get(url)
        resp.raise_for_status()
        text = resp.text

    items: List[Dict[str, Any]] = []
    for line in text.strip().splitlines():
        m = re.search(r'="([^"]+)"', line)
        if not m:
            continue
        parts = m.group(1).split("~")
        if len(parts) < 34:
            continue
        name = parts[1]
        close_p = _safe_float(parts[3])
        chg = _safe_float(parts[31])
        pct = _safe_float(parts[32])
        if close_p > 0:
            items.append(
                {
                    "name": name,
                    "close": round(close_p, 2),
                    "change": round(chg, 2),
                    "pct": round(pct, 2),
                }
            )
    return items


def fetch_ipo_and_cbond_calendar(trade_date: Optional[str] = None) -> Dict[str, Any]:
    """抓取真实当日新股申购、新可转债申购、当日上市新股及近期预告（东方财富数据中心）"""
    today = trade_date or shanghai_now().strftime("%Y-%m-%d")
    new_stocks: List[str] = []
    listing_stocks: List[str] = []
    upcoming_stocks: List[str] = []
    new_bonds: List[str] = []
    listing_bonds: List[str] = []
    upcoming_bonds: List[str] = []

    with _client(timeout=8.0, referer="https://data.eastmoney.com/") as client:
        # 1. 新股申购与上市
        try:
            r = client.get(
                "https://datacenter-web.eastmoney.com/api/data/v1/get",
                params={
                    "sortColumns": "APPLY_DATE,SECURITY_CODE",
                    "sortTypes": "-1,-1",
                    "pageSize": 15,
                    "pageNumber": 1,
                    "reportName": "RPTA_APP_IPOAPPLY",
                    "columns": "SECURITY_CODE,SECURITY_NAME,APPLY_DATE,LISTING_DATE,ISSUE_PRICE",
                },
            )
            for row in (r.json().get("result") or {}).get("data") or []:
                name = str(row.get("SECURITY_NAME") or "").strip()
                code = str(row.get("SECURITY_CODE") or "").strip()
                apply_d = str(row.get("APPLY_DATE") or "")[:10]
                list_d = str(row.get("LISTING_DATE") or "")[:10]
                label = f"{name}({code})" if code else name
                if apply_d == today:
                    new_stocks.append(label)
                elif apply_d > today and len(upcoming_stocks) < 3:
                    upcoming_stocks.append(f"{name}({apply_d[5:]})")
                if list_d == today:
                    listing_stocks.append(label)
        except Exception:
            pass

        # 2. 可转债申购与上市
        try:
            r = client.get(
                "https://datacenter-web.eastmoney.com/api/data/v1/get",
                params={
                    "sortColumns": "PUBLIC_START_DATE",
                    "sortTypes": "-1",
                    "pageSize": 15,
                    "pageNumber": 1,
                    "reportName": "RPT_BOND_CB_LIST",
                    "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,PUBLIC_START_DATE,LISTING_DATE",
                },
            )
            for row in (r.json().get("result") or {}).get("data") or []:
                name = str(row.get("SECURITY_NAME_ABBR") or "").strip()
                apply_d = str(row.get("PUBLIC_START_DATE") or "")[:10]
                list_d = str(row.get("LISTING_DATE") or "")[:10]
                if apply_d == today:
                    new_bonds.append(name)
                elif apply_d > today and len(upcoming_bonds) < 3:
                    upcoming_bonds.append(f"{name}({apply_d[5:]})")
                if list_d == today:
                    listing_bonds.append(name)
        except Exception:
            pass

    return {
        "new_stocks": "、".join(new_stocks) if new_stocks else ("无" + (f"（近期预告：{'、'.join(upcoming_stocks)}）" if upcoming_stocks else "")),
        "new_bonds": "、".join(new_bonds) if new_bonds else ("无" + (f"（近期预告：{'、'.join(upcoming_bonds)}）" if upcoming_bonds else "")),
        "listing_stocks": "、".join(listing_stocks) if listing_stocks else "无",
        "listing_bonds": "、".join(listing_bonds) if listing_bonds else "无",
    }
