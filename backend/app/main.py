"""鲸鱼智投 - FastAPI 量化后端主入口（含实时调度器与全量路由）"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_SLOGAN
from app.database import init_db
from app.routers import home, indicators, research, strategies, sync, user
from app.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title=f"{APP_NAME} 量化选股引擎 API",
    description=f"{APP_SLOGAN} — 微信小程序后端（实时全市场8条规则选股、7x24实时快讯、每日自动早读/龙虎榜/首席观点与交易日定时调度）",
    version="2.0.0",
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
app.include_router(sync.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": "2.0.0"}
