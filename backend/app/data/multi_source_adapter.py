"""鲸鱼智投 - 多源 A 股行情与基本面统一适配器（免费源自动故障切换 + 付费机构源标准接入位）

支持 5 路数据源（按可用性自动路由，绝不因单一接口限流宕机）：
1. builtin_free  : 内置免费实时源（东方财富 + 新浪 + 腾讯财经，默认 100% 零密钥可用）；
2. tushare_pro   : Tushare Pro 官方 HTTP 接口（免费注册拿 TUSHARE_TOKEN 即可调用 trade_cal / daily / daily_basic）；
3. akshare_free  : AkShare 开源免费 Python 量化库（若环境已 `pip install akshare` 自动启用）；
4. joinquant_sdk : 聚宽 JoinQuant 标准适配位（注：jqdatasdk 本地调用需官方账号 `JQ_USER`/`JQ_PASSWORD`，无白嫖云端接口）；
5. choice_em     : 东方财富 Choice 终端标准适配位（注：需官方付费终端 EmQuantAPI 授权）。
"""

import importlib.util
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx

from app.data import live_fetcher
from app.data.trading_calendar import latest_trading_day


def to_ts_code(code: str) -> str:
    c = str(code).zfill(6)
    if c.startswith(("6", "9")):
        return f"{c}.SH"
    if c.startswith(("8", "4", "92")):
        return f"{c}.BJ"
    return f"{c}.SZ"


class TushareProClient:
    """零 SDK 依赖的 Tushare Pro 官方 HTTP 客户端（直接调 api.tushare.pro）"""

    API_URL = "https://api.tushare.pro"

    def __init__(self, token: Optional[str] = None) -> None:
        self.token = (token if token is not None else os.environ.get("TUSHARE_TOKEN", "")).strip()

    @property
    def enabled(self) -> bool:
        return bool(self.token)

    def query(self, api_name: str, params: Dict[str, Any], fields: str = "") -> List[Dict[str, Any]]:
        if not self.enabled:
            return []
        payload = {
            "api_name": api_name,
            "token": self.token,
            "params": params,
            "fields": fields,
        }
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(self.API_URL, json=payload)
            resp.raise_for_status()
            body = resp.json()
            if body.get("code") != 0:
                raise RuntimeError(f"TusharePro [{api_name}] error: {body.get('msg')}")
            data = body.get("data") or {}
            cols = data.get("fields") or []
            rows = data.get("items") or []
            return [dict(zip(cols, row)) for row in rows]

    def fetch_daily_klines(self, code: str, limit: int = 65) -> List[Dict[str, Any]]:
        end_d = latest_trading_day().replace("-", "")
        start_d = (datetime.strptime(end_d, "%Y%m%d") - timedelta(days=limit * 2)).strftime("%Y%m%d")
        rows = self.query(
            "daily",
            {"ts_code": to_ts_code(code), "start_date": start_d, "end_date": end_d},
            fields="trade_date,open,high,low,close,vol,amount,pct_chg",
        )
        rows.reverse()  # Tushare 返回降序，翻转为升序
        out: List[Dict[str, Any]] = []
        for r in rows[-limit:]:
            td = str(r.get("trade_date", ""))
            iso = f"{td[:4]}-{td[4:6]}-{td[6:8]}" if len(td) == 8 else td
            out.append(
                {
                    "date": iso,
                    "open": round(float(r.get("open") or 0), 2),
                    "high": round(float(r.get("high") or 0), 2),
                    "low": round(float(r.get("low") or 0), 2),
                    "close": round(float(r.get("close") or 0), 2),
                    "volume": int(float(r.get("vol") or 0)),
                    "amount": round(float(r.get("amount") or 0) / 1e5, 2),  # 千元 -> 亿元
                    "pct": round(float(r.get("pct_chg") or 0), 2),
                }
            )
        return out

    def fetch_daily_basic(self, code: str) -> Dict[str, Any]:
        td = latest_trading_day().replace("-", "")
        rows = self.query(
            "daily_basic",
            {"ts_code": to_ts_code(code), "trade_date": td},
            fields="ts_code,trade_date,close,turnover_rate,volume_ratio,pe_ttm,pb,total_mv,circ_mv",
        )
        if not rows:
            return {}
        r = rows[0]
        return {
            "source": "tushare_pro",
            "code": str(code).zfill(6),
            "trade_date": latest_trading_day(),
            "close": round(float(r.get("close") or 0), 2),
            "turnover": round(float(r.get("turnover_rate") or 0), 2),
            "volume_ratio": round(float(r.get("volume_ratio") or 0), 2),
            "pe_ttm": round(float(r.get("pe_ttm") or 0), 2) if r.get("pe_ttm") else None,
            "pb": round(float(r.get("pb") or 0), 2) if r.get("pb") else None,
            "market_cap_yi": round(float(r.get("circ_mv") or 0) / 1e4, 2),
        }

    def fetch_trade_calendar(self, year: int = 2026) -> List[str]:
        rows = self.query(
            "trade_cal",
            {"exchange": "SSE", "start_date": f"{year}0101", "end_date": f"{year}1231", "is_open": "1"},
            fields="cal_date",
        )
        return [f"{r['cal_date'][:4]}-{r['cal_date'][4:6]}-{r['cal_date'][6:8]}" for r in rows if r.get("cal_date")]


class MultiSourceDataAdapter:
    """统一多源数据路由器（自动按优先级降级与补全）"""

    def __init__(self) -> None:
        self.tushare = TushareProClient()
        self.has_akshare = importlib.util.find_spec("akshare") is not None
        self.has_jq = bool(os.environ.get("JQ_USER") and os.environ.get("JQ_PASSWORD")) and (
            importlib.util.find_spec("jqdatasdk") is not None
        )
        self.has_choice = bool(os.environ.get("CHOICE_USER") and os.environ.get("CHOICE_PASSWORD"))

    def status(self) -> Dict[str, Any]:
        return {
            "active_primary": "tushare_pro+builtin_free" if self.tushare.enabled else "builtin_free",
            "sources": [
                {
                    "id": "builtin_free",
                    "name": "内置免费实时引擎（东财/新浪/腾讯）",
                    "tier": "完全免费 · 零密钥",
                    "enabled": True,
                    "capabilities": ["全市场实时行情", "前复权60日K线", "1分钟分时", "龙虎榜买卖前五席位穿透", "炸板池", "30日公告排雷", "全球资产"],
                },
                {
                    "id": "tushare_pro",
                    "name": "Tushare Pro 官方接口",
                    "tier": "免费注册积分档（配 TUSHARE_TOKEN 开启）",
                    "enabled": self.tushare.enabled,
                    "env_required": ["TUSHARE_TOKEN"],
                    "capabilities": ["官方交易日历 trade_cal", "复权日线 daily", "每日估值指标 daily_basic(PE/PB/换手/市值)"],
                },
                {
                    "id": "akshare_free",
                    "name": "AkShare 开源量化库",
                    "tier": "开源免费（pip install akshare 自动开启）",
                    "enabled": self.has_akshare,
                    "capabilities": ["补充历史财务/基金持仓/概念板块行情"],
                },
                {
                    "id": "joinquant_sdk",
                    "name": "聚宽 JoinQuant (jqdatasdk)",
                    "tier": "商业付费账号位（无免费云端API）",
                    "enabled": self.has_jq,
                    "env_required": ["JQ_USER", "JQ_PASSWORD"],
                    "capabilities": ["机构级因子/分钟线（需官方付费账号）"],
                },
                {
                    "id": "choice_em",
                    "name": "东方财富 Choice (EmQuantAPI)",
                    "tier": "付费金融终端适配位（无免费API）",
                    "enabled": self.has_choice,
                    "env_required": ["CHOICE_USER", "CHOICE_PASSWORD"],
                    "capabilities": ["机构研报/盈利预测/宏观数据库（需Choice终端授权）"],
                },
            ],
        }

    def fetch_klines(self, code: str, limit: int = 65) -> List[Dict[str, Any]]:
        """优先腾讯前复权实时K线，若失败自动切换 Tushare Pro -> AkShare"""
        try:
            ks = live_fetcher.fetch_stock_kline(code, limit=limit)
            if len(ks) >= 15:
                return ks
        except Exception:
            pass
        if self.tushare.enabled:
            try:
                ks = self.tushare.fetch_daily_klines(code, limit=limit)
                if len(ks) >= 15:
                    return ks
            except Exception:
                pass
        if self.has_akshare:
            try:
                import akshare as ak
                df = ak.stock_zh_a_hist(symbol=str(code).zfill(6), period="daily", adjust="qfq")
                if df is not None and len(df) > 0:
                    tail_df = df.tail(limit)
                    return [
                        {
                            "date": str(r["日期"]),
                            "open": round(float(r["开盘"]), 2),
                            "close": round(float(r["收盘"]), 2),
                            "high": round(float(r["最高"]), 2),
                            "low": round(float(r["最低"]), 2),
                            "volume": int(float(r["成交量"])),
                            "amount": round(float(r["成交额"]) / 1e8, 2),
                            "pct": round(float(r["涨跌幅"]), 2),
                        }
                        for _, r in tail_df.iterrows()
                    ]
            except Exception:
                pass
        return []

    def fetch_daily_basic(self, code: str) -> Dict[str, Any]:
        """拉取每日基础指标（Tushare Pro 优先，否则回落至腾讯/内置实时源）"""
        if self.tushare.enabled:
            try:
                res = self.tushare.fetch_daily_basic(code)
                if res:
                    return res
            except Exception:
                pass
        try:
            intra = live_fetcher.fetch_stock_intraday(code)
            q = intra.get("real_quote") or {}
            if q.get("price"):
                return {
                    "source": "builtin_free_tencent",
                    "code": str(code).zfill(6),
                    "trade_date": latest_trading_day(),
                    "close": q["price"],
                    "turnover": q.get("turnover", 0.0),
                    "volume_ratio": intra.get("real_vol_ratio", 0.0),
                    "pe_ttm": None,
                    "pb": None,
                    "market_cap_yi": q.get("market_cap", 0.0),
                }
        except Exception:
            pass
        return {"source": "fallback", "code": str(code).zfill(6), "trade_date": latest_trading_day()}


def get_multi_source_adapter() -> MultiSourceDataAdapter:
    return MultiSourceDataAdapter()
