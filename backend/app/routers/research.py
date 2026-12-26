"""三大投研专栏接口：财经早读 / 首席观点 / 龙虎榜复盘（支持自动生成文章读取 + 管理员发布观点）"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth import require_admin
from app.data.live_fetcher import shanghai_now
from app.data.provider import get_research_article_by_id, get_research_column
from app.database import save_research_article

router = APIRouter(prefix="/api/research", tags=["research"])


class PublishArticleRequest(BaseModel):
    column_key: str = "chief"  # morning / chief / lhb
    title: str
    market_judgment: str
    conclusion: str
    highlights: List[str] = []


@router.get("/{column_key}")
def list_research_articles(column_key: str):
    col = get_research_column(column_key)
    if not col:
        raise HTTPException(status_code=404, detail="未找到该投研栏目")
    return {
        "key": col["key"],
        "title": col["title"],
        "followers": col["followers"],
        "intro": col["intro"],
        "badge_color": col["badge_color"],
        "articles": [
            {
                "id": a["id"],
                "title": a["title"],
                "published_at": a["published_at"],
                "reads": a.get("reads", 100),
                "data_source": a.get("data_source", "archive"),
            }
            for a in col["articles"]
        ],
    }


@router.get("/{column_key}/{article_id}")
def get_research_article(column_key: str, article_id: str):
    col = get_research_column(column_key)
    if not col:
        raise HTTPException(status_code=404, detail="未找到该投研栏目")
    article = get_research_article_by_id(column_key, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="未找到该文章")
    return {
        "column_key": col["key"],
        "column_title": col["title"],
        "article": article,
        "disclaimer": "免责声明：以上内容仅基于市场公开信息整理与量化分析教学参考，不构成任何具体投资建议或收益承诺。市场有风险，投资需谨慎。",
    }


@router.post("/publish")
def publish_research_article(req: PublishArticleRequest, _admin=Depends(require_admin)):
    """管理员发布自定义首席观点/财经早读，立即同步给所有小程序用户"""
    if req.column_key not in ("morning", "chief", "lhb"):
        raise HTTPException(status_code=400, detail="不支持的栏目类型")
    now = shanghai_now()
    article_id = f"custom-{req.column_key}-{now.strftime('%Y%m%d%H%M%S')}"
    published_at = now.strftime("%m-%d %H:%M")
    payload = {
        "id": article_id,
        "title": req.title,
        "published_at": published_at,
        "reads": 1,
        "highlights": req.highlights,
        "sections": [
            {"tag": "市场判断", "items": [req.market_judgment]},
            {"tag": "投研结论", "items": [req.conclusion]},
        ],
        "source": "鲸鱼智投管理员原创",
    }
    save_research_article(
        article_id=article_id,
        column_key=req.column_key,
        trade_date=now.strftime("%Y-%m-%d"),
        title=req.title,
        published_at=published_at,
        payload=payload,
        data_source="admin_published",
        reads=1,
    )
    return {"ok": True, "article_id": article_id, "article": payload}
