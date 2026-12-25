"""鲸鱼智投 - FastAPI 量化后端主入口"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_SLOGAN
from app.database import init_db
from app.routers import home, indicators, research, strategies, user


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=f"{APP_NAME} 量化选股引擎 API",
    description=f"{APP_SLOGAN} — 微信小程序后端（含海选4条+复选4条尾盘选股引擎、十全十美/趋势王指标、投研专栏与多用户权限）",
    version="1.0.0",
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


@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME}
