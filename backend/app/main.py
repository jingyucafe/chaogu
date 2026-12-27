"""鲸鱼智投 - FastAPI 量化后端主入口（含实时调度器与全量路由）"""

from contextlib import asynccontextmanager

from app.env_loader import load_local_env

load_local_env()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_SLOGAN
from app.database import init_db
from app.routers import broker, home, indicators, portfolio, research, strategies, sync, user
from app.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=f"{APP_NAME} 3.1 生产级量化选股与 MCP/飞书/券商桥接 API",
    description=f"{APP_SLOGAN} — 微信JWT鉴权、A股日历、CYQ筹码、30日排雷、龙虎榜席位穿透、飞书多维表格同步、Tushare多源适配与QMT券商持仓桥接",
    version="3.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(home.router)
app.include_router(strategies.router)
app.include_router(indicators.router)
app.include_router(research.router)
app.include_router(user.router)
app.include_router(portfolio.router)
app.include_router(broker.router)
app.include_router(sync.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": "3.1.0"}
