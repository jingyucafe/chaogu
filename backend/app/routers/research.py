"""三大投研专栏接口：财经早读 / 首席观点 / 龙虎榜复盘"""

from fastapi import APIRouter, HTTPException

from app.data.provider import get_research_column

router = APIRouter(prefix="/api/research", tags=["research"])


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
                "reads": a["reads"],
            }
            for a in col["articles"]
        ],
    }


@router.get("/{column_key}/{article_id}")
def get_research_article(column_key: str, article_id: str):
    col = get_research_column(column_key)
    if not col:
        raise HTTPException(status_code=404, detail="未找到该投研栏目")
    for article in col["articles"]:
        if article["id"] == article_id:
            return {
                "column_key": col["key"],
                "column_title": col["title"],
                "article": article,
                "disclaimer": "免责声明：以上内容仅基于市场公开信息整理与量化分析教学参考，不构成任何具体投资建议或收益承诺。市场有风险，投资需谨慎。",
            }
    raise HTTPException(status_code=404, detail="未找到该文章")
