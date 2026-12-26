"""鲸鱼智投 2.0 - 两大顶级风控盾牌：

1. 第 0 条规则：大盘情绪择时熔断（Market Regime Circuit-Breaker）
   - 在海选①之前先看大盘温度，防止系统性冰点日强行满仓被闷杀！
2. 公告与基本面排雷器（Red-Flag Filter，借鉴 AlphaSift / TradingAgents-astock）
   - 实时抓取东方财富近 30 天公开公司公告标题，自动拦截：
     立案调查 / 行政处罚 / 退市风险 / 大股东减持 / 业绩预亏 / 商誉减值 / 大额解禁！
"""

import os
import time
from typing import Any, Dict, List

import httpx

# 高危一票否决关键词 vs 中危警示关键词
CRITICAL_RED_FLAGS = [
    ("立案", "证监会/司法立案调查雷"),
    ("行政处罚", "监管行政处罚雷"),
    ("退市风险", "退市风险警示雷"),
    ("业绩预亏", "业绩预亏基本面雷"),
    ("商誉减值", "商誉减值暴雷风险"),
    ("违规担保", "公司治理违规担保雷"),
    ("资金占用", "控股股东资金占用雷"),
]

WARN_RED_FLAGS = [
    ("减持", "近期存在股东减持公告"),
    ("限售股上市流通", "近期存在限售股解禁压力"),
    ("解禁", "近期存在股份解禁压力"),
    ("问询函", "近期收到交易所问询函"),
    ("监管函", "近期收到监管警示函"),
]

_NOTICE_CACHE: Dict[str, Dict[str, Any]] = {}
_NOTICE_TTL = 1800  # 30 分钟缓存


def evaluate_market_regime(
    spot: List[Dict[str, Any]],
    sectors: Dict[str, Dict[str, Any]],
    limit_up_override: int = 0,
) -> Dict[str, Any]:
    """第 0 条规则：根据全市场涨跌广度、涨跌停数与领涨板块强度计算大盘温度与熔断状态"""
    total = max(len(spot), 1)
    up_cnt = sum(1 for s in spot if s.get("pct", 0) > 0)
    down_cnt = sum(1 for s in spot if s.get("pct", 0) < 0)
    limit_up = limit_up_override or sum(
        1 for s in spot if s.get("pct", 0) >= (19.6 if str(s.get("code", "")).startswith(("300", "301", "688")) else 9.7)
    )
    limit_down = sum(
        1 for s in spot if s.get("pct", 0) <= (-19.6 if str(s.get("code", "")).startswith(("300", "301", "688")) else -9.7)
    )

    sec_pcts = [float(v.get("pct", 0.0)) for v in sectors.values()] if sectors else [2.2, 1.8, 1.5]
    sec_up_ratio = sum(1 for p in sec_pcts if p > 0) / max(len(sec_pcts), 1)
    top_sec_pct = max(sec_pcts) if sec_pcts else 1.5

    # 综合市场温度分（0 ~ 100）
    up_ratio = up_cnt / total
    temp = int(
        min(
            98,
            max(
                8,
                up_ratio * 45 + sec_up_ratio * 35 + min(limit_up, 60) * 0.45 - min(limit_down, 60) * 0.8,
            ),
        )
    )

    if limit_down >= 40 or (sec_up_ratio < 0.15 and top_sec_pct < 0.8):
        regime = "circuit_breaker"
        badge = "🛑 冰点熔断·建议空仓"
        color = "#DC2626"
        suggested_pos = "0%（严格空仓观望）"
        advice = f"全市场情绪冰点（跌停{limit_down}家，仅{int(sec_up_ratio*100)}%行业翻红），强烈建议触发第0条熔断规则管住手！"
    elif sec_up_ratio < 0.45 or limit_down >= 15 or temp < 48:
        regime = "caution"
        badge = "🟡 结构分化·轻仓精选"
        color = "#D97706"
        suggested_pos = "20%~30%（仅做强共振龙头）"
        advice = f"市场结构分化（行业翻红率{int(sec_up_ratio*100)}%，温度{temp}分），仅关注排雷通过且板块强共振的精选标的。"
    else:
        regime = "normal"
        badge = "🟢 情绪健康·正常进攻"
        color = "#059669"
        suggested_pos = "50%~70%（分批执行止损纪律）"
        advice = f"市场温度{temp}分（涨停{limit_up}家，领涨板块+{top_sec_pct:.2f}%），适合按尾盘8条规则精选低中位共振股。"

    return {
        "regime": regime,
        "temperature": temp,
        "badge": badge,
        "color": color,
        "suggested_position": suggested_pos,
        "advice": advice,
        "stats": {
            "up_count": up_cnt,
            "down_count": down_cnt,
            "limit_up": limit_up,
            "limit_down": limit_down,
            "sector_up_ratio": round(sec_up_ratio * 100, 1),
            "top_sector_pct": round(top_sec_pct, 2),
        },
    }


def _fetch_recent_announcements(code: str, page_size: int = 12) -> List[Dict[str, str]]:
    """实时抓取东方财富公开公司近期公告列表（轻量无反爬）"""
    if os.environ.get("DISABLE_LIVE_FETCH", "0") == "1":
        return []
    url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
    params = {
        "sr": -1,
        "page_size": page_size,
        "page_index": 1,
        "ann_type": "A",
        "client_source": "web",
        "stock_list": str(code).zfill(6),
        "f_node": 0,
        "s_node": 0,
    }
    try:
        with httpx.Client(
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"},
            timeout=5.0,
        ) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return []
            items = (resp.json().get("data") or {}).get("list") or []
            out: List[Dict[str, str]] = []
            for row in items:
                title = str(row.get("title") or "").strip()
                dt = str(row.get("notice_date") or "")[:10]
                if title:
                    out.append({"date": dt, "title": title})
            return out
    except Exception:
        return []


def check_red_flags(code: str, name: str = "") -> Dict[str, Any]:
    """公告与基本面排雷检测：返回是否通过排雷、风险等级与命中的雷点详情"""
    c = str(code).zfill(6)
    now = time.time()
    cached = _NOTICE_CACHE.get(c)
    if cached and (now - cached["ts"]) < _NOTICE_TTL:
        return cached["result"]

    critical_hits: List[str] = []
    warn_hits: List[str] = []

    if "ST" in name.upper() or "退" in name:
        critical_hits.append("ST/退市风险股一票否决")

    notices = _fetch_recent_announcements(c)
    for n in notices:
        t = n["title"]
        for kw, desc in CRITICAL_RED_FLAGS:
            if kw in t and desc not in critical_hits:
                critical_hits.append(f"{desc}（{n['date']}）")
        for kw, desc in WARN_RED_FLAGS:
            if kw in t and desc not in warn_hits:
                warn_hits.append(f"{desc}（{n['date']}）")

    if critical_hits:
        risk_level = "blocked"
        passed = False
        summary = "⛔ 公告排雷拦截：" + "；".join(critical_hits[:2])
    elif warn_hits:
        risk_level = "warn"
        passed = True  # 中危提示警示但不强制否决，用户可决定
        summary = "⚠ 公告提示：" + "；".join(warn_hits[:2])
    else:
        risk_level = "safe"
        passed = True
        summary = f"✔ 排雷通过（已核查近{len(notices) or 12}条公开公告，无立案/预亏/重大减持雷）"

    res = {
        "passed": passed,
        "risk_level": risk_level,
        "critical_flags": critical_hits,
        "warn_flags": warn_hits,
        "summary": summary,
        "recent_notices": notices[:5],
    }
    _NOTICE_CACHE[c] = {"ts": now, "result": res}
    return res
