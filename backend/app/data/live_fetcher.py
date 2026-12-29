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


def _parse_sina_jsonp_array(text: str) -> List[Dict[str, Any]]:
    start = text.find("[")
    end = text.rfind("]")
    if start < 0 or end <= start:
        return []
    try:
        data = json.loads(text[start : end + 1])
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _fetch_kline_sina(code: str, limit: int = 65) -> List[Dict[str, Any]]:
    sym = tx_symbol(code)
    url = "https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_k=/CN_MarketDataService.getKLineData"
    with _client(timeout=8.0, referer="https://finance.sina.com.cn/") as client:
        resp = client.get(url, params={"symbol": sym, "scale": 240, "ma": "no", "datalen": limit})
        resp.raise_for_status()
        rows = _parse_sina_jsonp_array(resp.text)

    klines: List[Dict[str, Any]] = []
    prev_close = 0.0
    for r in rows:
        open_p = round(_safe_float(r.get("open")), 2)
        close_p = round(_safe_float(r.get("close")), 2)
        high_p = round(_safe_float(r.get("high")), 2)
        low_p = round(_safe_float(r.get("low")), 2)
        vol_shares = _safe_float(r.get("volume"))
        vol_lots = int(vol_shares / 100.0) if vol_shares > 10000 else int(vol_shares)
        if close_p <= 0:
            continue
        pct = round((close_p - prev_close) / prev_close * 100, 2) if prev_close > 0 else 0.0
        amt_raw = _safe_float(r.get("amount"))
        amount = round(amt_raw / 1e8, 2) if amt_raw > 0 else round(vol_lots * close_p * 100 / 1e8, 2)
        klines.append(
            {
                "date": str(r.get("day", ""))[:10],
                "open": open_p,
                "close": close_p,
                "high": high_p,
                "low": low_p,
                "volume": max(vol_lots, 1),
                "amount": amount,
                "pct": pct,
            }
        )
        prev_close = close_p
    return klines


def _fetch_kline_tencent(code: str, limit: int = 65) -> List[Dict[str, Any]]:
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


def fetch_stock_kline(code: str, limit: int = 65) -> List[Dict[str, Any]]:
    """抓取单只股票真实日 K 线（三源容灾：新浪财经主源 -> Tushare Pro -> 腾讯财经）"""
    # 1. 新浪财经（全球云端直连稳定 HTTP 200）
    try:
        ks = _fetch_kline_sina(code, limit=limit)
        if len(ks) >= 15:
            return ks
    except Exception:
        pass

    # 2. Tushare Pro（如已配置 TUSHARE_TOKEN 自动兜底）
    try:
        from app.data.multi_source_adapter import get_multi_source_adapter
        ts_client = get_multi_source_adapter().tushare
        if ts_client.enabled:
            ks = ts_client.fetch_daily_kline(code, limit=limit)
            if len(ks) >= 15:
                return ks
    except Exception:
        pass

    # 3. 腾讯财经兜底
    return _fetch_kline_tencent(code, limit=limit)


def _fetch_qt_quote(code: str) -> Dict[str, Any]:
    sym = tx_symbol(code)
    try:
        with _client(timeout=6.0, referer="https://gu.qq.com/") as client:
            resp = client.get(f"https://qt.gtimg.cn/q={sym}")
            resp.raise_for_status()
            txt = resp.text
            if '="' not in txt:
                return {}
            parts = txt.split('="', 1)[1].split('"', 1)[0].split("~")
            if len(parts) < 50:
                return {}
            return {
                "name": parts[1],
                "price": round(_safe_float(parts[3]), 2),
                "pre_close": round(_safe_float(parts[4]), 2),
                "pct": round(_safe_float(parts[32]), 2),
                "turnover": round(_safe_float(parts[38]), 2),
                "market_cap": round(_safe_float(parts[44]), 2),
                "real_vol_ratio": round(_safe_float(parts[49]), 2),
            }
    except Exception:
        return {}


def fetch_stock_intraday(code: str) -> Dict[str, Any]:
    """抓取个股当日真实分时曲线 + 实时精确量比（优先新浪5分钟分时 + 腾讯实时盘口）"""
    sym = tx_symbol(code)
    qt = _fetch_qt_quote(code)
    pre_close = qt.get("pre_close", 0.0)
    real_vol_ratio = qt.get("real_vol_ratio", 0.0)

    # 1. 新浪 5 分钟分时（全球稳定 HTTP 200）
    try:
        url = "https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_m=/CN_MarketDataService.getKLineData"
        with _client(timeout=8.0, referer="https://finance.sina.com.cn/") as client:
            resp = client.get(url, params={"symbol": sym, "scale": 5, "ma": "no", "datalen": 48})
            resp.raise_for_status()
            rows = _parse_sina_jsonp_array(resp.text)
        if rows:
            latest_day = str(rows[-1].get("day", ""))[:10]
            day_rows = [r for r in rows if str(r.get("day", ""))[:10] == latest_day]
            if pre_close <= 0 and day_rows:
                pre_close = _safe_float(day_rows[0].get("open"))
            parsed: List[Dict[str, Any]] = []
            cum_v = 0.0
            cum_a = 0.0
            above_cnt = 0
            for r in day_rows:
                hhmm = str(r.get("day", ""))[11:16]
                price = _safe_float(r.get("close"))
                v = _safe_float(r.get("volume"))
                a = _safe_float(r.get("amount")) or (price * v)
                cum_v += v
                cum_a += a
                avg_p = (cum_a / cum_v) if cum_v > 0 else price
                pct = round((price - pre_close) / pre_close * 100, 2) if pre_close > 0 else 0.0
                if price >= avg_p * 0.999:
                    above_cnt += 1
                parsed.append({"time": hhmm, "price": round(price, 2), "avg": round(avg_p, 2), "pct": pct})
            if parsed:
                p_1415 = next((p for p in parsed if p["time"] >= "14:15"), parsed[max(0, len(parsed) - 4)])
                p_1430 = next((p for p in reversed(parsed) if p["time"] <= "14:40"), parsed[-1])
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
                        "name": qt.get("name", ""),
                        "price": qt.get("price", parsed[-1]["price"]),
                        "pct": qt.get("pct", parsed[-1]["pct"]),
                        "turnover": qt.get("turnover", 0.0),
                        "market_cap": qt.get("market_cap", 0.0),
                    },
                }
    except Exception:
        pass

    return {
        "points": [],
        "tail_15m_jump": 0.0,
        "above_avg_ratio": 0.78,
        "is_tail_spike": False,
        "real_vol_ratio": round(real_vol_ratio, 2),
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


FAMOUS_SEAT_RULES: List[tuple] = [
    ("机构专用", "🏛 机构专用"),
    ("深股通专用", "🌏 深股通北向"),
    ("沪股通专用", "🌏 沪股通北向"),
    ("拉萨", "⚠️ 拉萨散户席位"),
    ("西安西大街", "🔥 西安西大街(一线游资)"),
    ("龙耀路", "🔥 上海龙耀路(游资)"),
    ("朝外大街", "🔥 呼家楼(顶级游资)"),
    ("呼家楼", "🔥 呼家楼(顶级游资)"),
    ("大连黄河路", "🔥 陈小群(顶级游资)"),
    ("宜昌珍珠路", "🔥 消闲派(一线游资)"),
    ("六一中路", "🔥 六一中路(顶级游资)"),
    ("西安朱雀大街", "🔥 方新侠(顶级游资)"),
    ("陕西分公司", "🔥 方新侠(顶级游资)"),
    ("上海江苏路", "🔥 章盟主(顶级游资)"),
    ("杭州延安路", "🔥 章盟主(顶级游资)"),
    ("南京太平南路", "🔥 作手新一(一线游资)"),
    ("上海宛平南路", "🔥 炒股养家(一线游资)"),
    ("宁波桑田路", "🔥 桑田路(一线游资)"),
    ("上海溧阳路", "🔥 溧阳路(一线游资)"),
    ("北京建国路", "🔥 北京建国路(游资)"),
    ("杭州五星路", "🔥 杭州五星路(游资)"),
    ("中国国际金融股份有限公司上海分公司", "🤖 中金量化席位"),
    ("华鑫证券有限责任公司上海分公司", "🤖 华鑫量化席位"),
    ("瑞银证券有限责任公司上海花园石桥路", "🤖 瑞银量化席位"),
]


def _classify_seat_name(dept: str) -> str:
    for kw, tag in FAMOUS_SEAT_RULES:
        if kw in dept:
            return tag
    return ""


def fetch_lhb_seat_penetration(code: str, iso_date: str) -> Dict[str, Any]:
    """穿透单只龙虎榜股票买卖前五营业部：精确统计机构净买额、知名游资标签与拉萨散户接盘预警"""
    c = str(code).zfill(6)
    buy_rows: List[Dict[str, Any]] = []
    sell_rows: List[Dict[str, Any]] = []

    with _client(timeout=8.0, referer="https://data.eastmoney.com/") as client:
        for report_name, sort_col, target in (
            ("RPT_BILLBOARD_DAILYDETAILSBUY", "BUY", buy_rows),
            ("RPT_BILLBOARD_DAILYDETAILSSELL", "SELL", sell_rows),
        ):
            try:
                resp = client.get(
                    "https://datacenter-web.eastmoney.com/api/data/v1/get",
                    params={
                        "reportName": report_name,
                        "columns": "SECURITY_CODE,TRADE_DATE,OPERATEDEPT_NAME,BUY,SELL,NET",
                        "filter": f'(SECURITY_CODE="{c}")(TRADE_DATE=\'{iso_date}\')',
                        "pageSize": 8,
                        "pageNumber": 1,
                        "sortColumns": sort_col,
                        "sortTypes": "-1",
                    },
                )
                rows = (resp.json().get("result") or {}).get("data") or []
                seen_key = set()
                for r in rows:
                    name = str(r.get("OPERATEDEPT_NAME") or "").strip()
                    buy_v = round(_safe_float(r.get("BUY")) / 1e4, 1)
                    sell_v = round(_safe_float(r.get("SELL")) / 1e4, 1)
                    net_v = round(_safe_float(r.get("NET")) / 1e4, 1)
                    dedup_k = (name, buy_v, sell_v)
                    if not name or dedup_k in seen_key:
                        continue
                    seen_key.add(dedup_k)
                    target.append(
                        {
                            "dept": name,
                            "tag": _classify_seat_name(name),
                            "buy_wan": buy_v,
                            "sell_wan": sell_v,
                            "net_wan": net_v,
                        }
                    )
                    if len(target) >= 5:
                        break
            except Exception:
                pass

    # 聚合机构专用、北向、拉萨散户与一线游资画像（注意同一席位避免买卖表重复累加）
    all_seats = list(buy_rows)
    buy_sigs = {(x["dept"], x["buy_wan"], x["sell_wan"]) for x in buy_rows}
    for s in sell_rows:
        if (s["dept"], s["buy_wan"], s["sell_wan"]) not in buy_sigs:
            all_seats.append(s)

    inst_buy_cnt = sum(1 for x in buy_rows if "机构专用" in x["dept"])
    inst_sell_cnt = sum(1 for x in sell_rows if "机构专用" in x["dept"])
    inst_net_wan = round(sum(x["net_wan"] for x in all_seats if "机构专用" in x["dept"]), 1)
    north_net_wan = round(sum(x["net_wan"] for x in all_seats if "股通专用" in x["dept"]), 1)
    lasa_buy_cnt = sum(1 for x in buy_rows if "拉萨" in x["dept"])
    quant_buy_cnt = sum(1 for x in buy_rows if "🤖" in x["tag"])
    famous_buy_tags = list(dict.fromkeys([x["tag"] for x in buy_rows if x["tag"] and "拉萨" not in x["tag"]]))

    # 生成明确实战定性标签（不和稀泥）
    if lasa_buy_cnt >= 2 and inst_net_wan <= 0:
        verdict, v_color = "⚠️ 拉萨散户接盘预警", "#DC2626"
    elif inst_net_wan >= 3000 and any("🔥" in t for t in famous_buy_tags):
        verdict, v_color = "🏛 机构+一线游资强合力", "#B91C1C"
    elif inst_net_wan >= 2000:
        verdict, v_color = "🏛 机构主导抢筹", "#DC2626"
    elif inst_net_wan <= -2000 and any("🔥" in t for t in famous_buy_tags):
        verdict, v_color = "⚡ 机构借机砸盘·游资接力", "#D97706"
    elif inst_net_wan <= -2000:
        verdict, v_color = "⚠️ 机构逢高派发", "#D97706"
    elif quant_buy_cnt >= 2:
        verdict, v_color = "🤖 量化席位主导·防次日砸盘", "#7C3AED"
    elif famous_buy_tags:
        verdict, v_color = "🔥 一线游资主导博弈", "#EA580C"
    else:
        verdict, v_color = "📊 活跃营业部博弈", "#475569"

    parts: List[str] = []
    if inst_buy_cnt or inst_sell_cnt:
        parts.append(f"机构席位({inst_buy_cnt}买{inst_sell_cnt}卖)合计净{'买' if inst_net_wan >= 0 else '卖'}{abs(inst_net_wan):.0f}万")
    if abs(north_net_wan) >= 500:
        parts.append(f"北向资金净{'买' if north_net_wan >= 0 else '卖'}{abs(north_net_wan):.0f}万")
    if lasa_buy_cnt >= 2:
        parts.append(f"买五惊现{lasa_buy_cnt}席东方财富拉萨散户大本营（谨防高位接盘！）")
    elif lasa_buy_cnt == 1:
        parts.append("买五含1席拉萨散户席位")
    top_youzi = [t for t in famous_buy_tags if "🔥" in t or "🤖" in t]
    if top_youzi:
        parts.append("买方知名席位：" + "、".join(top_youzi[:3]))
    if not parts and buy_rows:
        b1 = buy_rows[0]
        short_dept = b1["dept"].replace("股份有限公司", "").replace("有限责任公司", "").replace("证券营业部", "")
        parts.append(f"买一 {short_dept} 净买 {b1['net_wan']:.0f} 万")

    return {
        "seat_verdict": verdict,
        "seat_color": v_color,
        "inst_net_wan": inst_net_wan,
        "north_net_wan": north_net_wan,
        "lasa_buy_count": lasa_buy_cnt,
        "famous_tags": famous_buy_tags[:4],
        "seat_summary": "；".join(parts) if parts else "席位分布均衡，暂无单一主导席位",
        "buy_top3": [
            {
                "dept": x["dept"].replace("股份有限公司", "").replace("有限责任公司", "").replace("证券营业部", ""),
                "tag": x["tag"],
                "net_wan": x["net_wan"],
            }
            for x in buy_rows[:3]
        ],
        "sell_top2": [
            {
                "dept": x["dept"].replace("股份有限公司", "").replace("有限责任公司", "").replace("证券营业部", ""),
                "tag": x["tag"],
                "net_wan": x["net_wan"],
            }
            for x in sell_rows[:2]
        ],
    }


def fetch_market_emotion_metrics(trade_date_compact: Optional[str] = None) -> Dict[str, Any]:
    """抓取全市场硬核情绪与风格指标：真实封板率/炸板率 + 大小盘风格剪刀差（沪深300 vs 国证2000）"""
    from app.data.trading_calendar import latest_trading_day

    dt_str = trade_date_compact or latest_trading_day().replace("-", "")
    zt_count, zb_count = 0, 0
    indices: Dict[str, Dict[str, Any]] = {}

    with _client(timeout=8.0, referer="https://quote.eastmoney.com/") as client:
        try:
            r_zt = client.get(
                "https://push2ex.eastmoney.com/getTopicZTPool",
                params={"ut": "7eea3edcaed734bea9cbfc24409ed989", "dpt": "wz.ztzt", "Pageindex": 0, "pagesize": 150, "sort": "lbc:desc", "date": dt_str},
            )
            zt_count = len((r_zt.json().get("data") or {}).get("pool") or [])
        except Exception:
            pass
        try:
            r_zb = client.get(
                "https://push2ex.eastmoney.com/getTopicZBPool",
                params={"ut": "7eea3edcaed734bea9cbfc24409ed989", "dpt": "wz.ztzt", "Pageindex": 0, "pagesize": 150, "sort": "fbt:asc", "date": dt_str},
            )
            zb_count = len((r_zb.json().get("data") or {}).get("pool") or [])
        except Exception:
            pass

    try:
        with _client(timeout=6.0, referer="https://gu.qq.com/") as c2:
            r_idx = c2.get("https://qt.gtimg.cn/q=sh000001,sh000300,sz399006,sh000852,sz399303")
            for line in r_idx.text.strip().splitlines():
                m = re.search(r'="([^"]+)"', line)
                if not m:
                    continue
                parts = m.group(1).split("~")
                if len(parts) > 33:
                    indices[parts[1]] = {
                        "name": parts[1],
                        "close": round(_safe_float(parts[3]), 2),
                        "pct": round(_safe_float(parts[32]), 2),
                    }
    except Exception:
        pass

    total_touch = zt_count + zb_count
    seal_rate = round(zt_count / total_touch * 100, 1) if total_touch > 0 else 65.0
    broken_rate = round(100.0 - seal_rate, 1)

    hs300_pct = (indices.get("沪深300") or {}).get("pct", 0.0)
    gz2000_pct = (indices.get("国证2000") or {}).get("pct", 0.0)
    sh_close = (indices.get("上证指数") or {}).get("close", 0.0)
    sh_pct = (indices.get("上证指数") or {}).get("pct", 0.0)
    cyb_pct = (indices.get("创业板指") or {}).get("pct", 0.0)
    spread = round(hs300_pct - gz2000_pct, 2)

    if spread >= 1.0:
        style_label = f"大盘蓝筹明显占优（剪刀差 +{spread:.2f}%，小微盘承压）"
    elif spread <= -1.0:
        style_label = f"小微盘题材占优（剪刀差 {spread:.2f}%，弹性占优）"
    else:
        style_label = f"大小盘均衡轮动（剪刀差 {spread:+.2f}%）"

    return {
        "trade_date": f"{dt_str[:4]}-{dt_str[4:6]}-{dt_str[6:8]}",
        "zt_count": zt_count,
        "zb_count": zb_count,
        "seal_rate": seal_rate,
        "broken_rate": broken_rate,
        "sh_close": sh_close,
        "sh_pct": sh_pct,
        "hs300_pct": hs300_pct,
        "cyb_pct": cyb_pct,
        "gz2000_pct": gz2000_pct,
        "style_spread": spread,
        "style_label": style_label,
        "indices": indices,
    }


def fetch_lhb_and_ladder(trade_date_compact: Optional[str] = None, penetrate_seats: bool = True) -> Dict[str, Any]:
    """抓取当日真实龙虎榜净买入前列（Top 8 + 营业部席位穿透）+ 涨停连板天梯 + 行业涨停分布"""
    from concurrent.futures import ThreadPoolExecutor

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
            lhb_effective_date = iso_date
            if not rows:
                # 盘中或16:45前当日龙虎榜尚未公布，自动追溯最近一个已公布龙虎榜的交易日
                latest_resp = client.get(
                    "https://datacenter-web.eastmoney.com/api/data/v1/get",
                    params={
                        "sortColumns": "TRADE_DATE,BILLBOARD_NET_AMT",
                        "sortTypes": "-1,-1",
                        "pageSize": 25,
                        "pageNumber": 1,
                        "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW",
                        "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,TRADE_DATE,EXPLANATION,BILLBOARD_NET_AMT,CHANGE_RATE",
                    },
                )
                latest_rows = (latest_resp.json().get("result") or {}).get("data") or []
                if latest_rows and latest_rows[0].get("TRADE_DATE"):
                    lhb_effective_date = str(latest_rows[0]["TRADE_DATE"])[:10]
                    rows = [r for r in latest_rows if str(r.get("TRADE_DATE", ""))[:10] == lhb_effective_date]
            iso_date = lhb_effective_date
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
                        "lhb_date": lhb_effective_date,
                    }
                )
                if len(top_funds) >= 8:
                    break
        except Exception:
            pass

    # 并发穿透前 8 只上榜标的的真实买卖前五席位（机构/游资/拉萨预警）
    if penetrate_seats and top_funds:
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(fetch_lhb_seat_penetration, item["code"], iso_date) for item in top_funds]
            for item, fut in zip(top_funds, futs):
                try:
                    seat_info = fut.result(timeout=8.0)
                    item.update(seat_info)
                except Exception:
                    pass

    # 聚合一线游资/机构当日「多股作战图谱」
    youzi_agg: Dict[str, Dict[str, Any]] = {}
    for item in top_funds:
        for bs in item.get("buy_top3") or []:
            tag = bs.get("tag") or ""
            if not tag or "拉萨" in tag:
                continue
            node = youzi_agg.setdefault(tag, {"seat": tag, "stocks": [], "total_net_wan": 0.0})
            if item["name"] not in node["stocks"]:
                node["stocks"].append(item["name"])
            node["total_net_wan"] = round(node["total_net_wan"] + float(bs.get("net_wan") or 0), 1)
    youzi_map = sorted(youzi_agg.values(), key=lambda x: (-len(x["stocks"]), -x["total_net_wan"]))[:6]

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
        "youzi_map": youzi_map,
    }


def fetch_global_assets_board() -> Dict[str, Dict[str, Any]]:
    """抓取全球核心资产与A股7大宽基全景（美股三大指/中概金龙/恒指/恒生科技/黄金/原油/A股7指数）"""
    syms = "sh000001,sz399001,sz399006,sh000688,sh000300,sh000852,sz399303,usDJI,usINX,usIXIC,usHXC,hkHSI,hkHSTECH,hf_GC,hf_CL"
    board: Dict[str, Dict[str, Any]] = {}
    with _client(timeout=8.0, referer="https://gu.qq.com/") as client:
        resp = client.get(f"https://qt.gtimg.cn/q={syms}")
        resp.raise_for_status()
        for line in resp.text.strip().splitlines():
            m = re.search(r'v_([^=]+)="([^"]+)"', line)
            if not m:
                continue
            k, val = m.group(1), m.group(2)
            if k.startswith("hf_"):
                p = val.split(",")
                if len(p) >= 14:
                    board[k] = {"name": p[13], "close": round(_safe_float(p[0]), 2), "pct": round(_safe_float(p[1]), 2), "amt_yi": 0.0}
            else:
                p = val.split("~")
                if len(p) > 37:
                    amt = round(_safe_float(p[37]) / 1e4, 1) if k.startswith(("sh", "sz")) else 0.0
                    board[k] = {"name": p[1], "close": round(_safe_float(p[3]), 2), "pct": round(_safe_float(p[32]), 2), "amt_yi": amt}
    return board


def fetch_market_announcements_radar() -> Dict[str, List[Dict[str, str]]]:
    """抓取最新100条A股公告并自动拆分为「✅ 公告淘金（增持/回购/中标/预增）」与「⛔ 公告避雷（立案/冻结/ST/减持）」"""
    good_kw = ("中标", "签订", "回购", "增持", "业绩预增", "扭亏", "订单", "投产", "分红")
    bad_kw = ("立案", "风险警示", "冻结", "查封", "预亏", "减持", "诉讼", "仲裁", "违约", "退市", "处罚", "下修")
    ann_good: List[Dict[str, str]] = []
    ann_bad: List[Dict[str, str]] = []
    seen = set()
    try:
        with _client(timeout=8.0, referer="https://data.eastmoney.com/") as client:
            r = client.get(
                "https://np-anotice-stock.eastmoney.com/api/security/ann",
                params={"sr": -1, "page_size": 100, "page_index": 1, "ann_type": "A", "client_source": "web", "f_node": 0, "s_node": 0},
            )
            for a in (r.json().get("data") or {}).get("list") or []:
                title = str(a.get("title") or "").strip()
                codes = a.get("codes") or [{}]
                sname = str(codes[0].get("short_name") or "")
                scode = str(codes[0].get("stock_code") or "")
                if not title or title[:25] in seen:
                    continue
                seen.add(title[:25])
                if any(k in title for k in bad_kw) and len(ann_bad) < 5:
                    ann_bad.append({"code": scode, "name": sname, "title": title})
                elif any(k in title for k in good_kw) and len(ann_good) < 5:
                    ann_good.append({"code": scode, "name": sname, "title": title})
    except Exception:
        pass
    return {"good": ann_good, "bad": ann_bad}


def fetch_global_markets() -> List[Dict[str, Any]]:
    """抓取隔夜美股三大指数、中概金龙与港股恒生/恒科真实收盘点位与涨跌幅（腾讯财经）"""
    url = "https://qt.gtimg.cn/q=usDJI,usINX,usIXIC,usHXC,hkHSI,hkHSTECH"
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
