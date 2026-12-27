# 鲸鱼智投（微信小程序 + 实时 A 股量化选股与自动投研后端）

**鲸鱼智投** 是一套原生微信小程序 + FastAPI 实时量化后端全栈项目，完整复刻了 5 大主导航页与 7 个二级详情页，内置**尾盘 14:30 海选 4 条 + 复选 4 条**实时两阶段扫描引擎、免费公开 A 股行情/K线/分时/7×24 快讯/龙虎榜抓取器，以及**北京时间交易日全自动定时调度器**。

---

## 一、核心目录结构

```text
chaogu/
├── miniprogram/                 # 原生微信小程序（直接导入微信开发者工具）
│   ├── project.config.json
│   ├── app.json / app.js / app.wxss
│   ├── images/                  # 底部 5 Tab 高清 PNG 图标
│   ├── components/kline-chart/  # 原生 Canvas 2D K线 + 十全十美 / 趋势王叠加组件
│   ├── utils/                   # API 封装（优先真后端，未启动自动降级本地离线引擎）
│   └── pages/                   # 5 主页面 + 7 二级页面（含策略实验室与一键实时同步）
└── backend/                     # Python FastAPI 实时量化引擎后端
    ├── Dockerfile               # 一键容器化部署（支持自有服务器 / 微信云托管）
    ├── requirements.txt
    └── app/
        ├── main.py              # FastAPI 主入口（自动拉起 APScheduler 调度器）
        ├── scheduler.py         # 北京时间交易日自动定时调度（每3分钟快讯 + 08:00~17:30全链路）
        ├── config.py            # 尾盘 8 条核心规则默认参数
        ├── database.py          # SQLite（用户/解锁/自选/参数 + 每日选股快照/投研库/快讯缓存/调度日志）
        ├── data/
        │   ├── live_fetcher.py  # 免费公开 A 股全市场行情、前复权60日K线、1分钟分时、板块、7x24与龙虎榜抓取
        │   ├── provider.py      # 缓存与无感降级适配层
        │   └── seed_data.py     # 离线/休市兜底演示数据
        ├── indicators/          # 十全十美（红/紫/黄） & 趋势王（主升通道）指标计算
        ├── strategies/
        │   ├── tail_session.py  # 尾盘 8 条核心规则算法
        │   └── live_pipeline.py # 全市场两阶段高速扫描 + 15:15 盘后真实次日涨幅核算
        ├── services/
        │   └── content_generator.py # 财经早读 / 首席观点（可选接大模型润色） / 龙虎榜复盘自动生成
        └── routers/             # home / strategies / indicators / research / sync / user
```

---

## 二、全自动实时更新时间表（北京时间，周一至周五）

只要 [`backend/`](backend/app/main.py) 在电脑或云服务器上保持运行，调度器会自动执行以下任务并入库 SQLite：

| 时间（北京时间） | 自动执行任务 | 作用 |
| :--- | :--- | :--- |
| 每 3 分钟（08:00–22:59） | 刷新 4 频道实时快讯 | 实时拉取 `7×24 / 财经 / 公司 / 基金` 电报 |
| `08:00` | 生成「财经早读」 | 汇总最新隔夜与早间重磅快讯入库 |
| `09:25` | 锁定「早盘量化选股」 | 扫描全市场集合竞价并锁定当日成分股 |
| `14:30` | 扫描「尾盘量化选股」 | 跑全市场 5000+ 只 A 股两阶段 8 条规则 |
| `15:00` | 锁定「尾盘量化选股」 | 固定当日尾盘成分股，写入历史战绩库 |
| `15:15` | 核算昨日真实战绩 | 自动计算昨日入选股的**真实次日最高涨幅 / 最新涨跌比 / 最大涨跌幅** |
| `16:00` | 生成「首席观点」 | 基于当日真实成交额、涨跌家数与领涨板块生成研判（可配置 `LLM_API_KEY` 润色） |
| `17:30` | 生成「龙虎榜复盘」 | 抓取当日真实龙虎榜净买入前列与涨停连板天梯（二板/三板/四板+） |

> 也可以随时在小程序「个人中心 → 立即同步实时行情与快讯」或调用 `POST /api/sync/run?scope=all` 手动立即同步！

---

## 三、快速启动步骤

### 1. 启动实时量化后端（只需 2 行命令）
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- 打开 `http://127.0.0.1:8000/docs` 可查看全部接口文档。
- **v3.0 生产上线环境变量**（直接部署微信云托管 / 云服务器时配置）：
  ```bash
  WX_APPID=你的微信小程序AppID            # 开启真实 wx.login -> openid 换取
  WX_SECRET=你的微信小程序AppSecret
  CHAOGU_JWT_SECRET=请改为32位随机密钥      # HS256 JWT 签发密钥
  ADMIN_USER_IDS=你的管理员openid          # 仅管理员可发观点、全市场同步、推送与改全局默认参数
  LLM_API_KEY=可选大模型密钥               # 支持 DeepSeek / 通义千问 / OpenAI 兼容接口
  WEBHOOK_WECOM=... / WEBHOOK_FEISHU=...  # 14:35 尾盘决策卡片多渠道自动推送
  ```
- **内置 VIP 体验兑换码**：普通会员登录后在「个人中心 → VIP 选股权限兑换」输入 `WHALE2026` 即可解锁完整每日选股池；管理员可通过 `POST /api/user/admin/codes` 生成新兑换码。

### 2. 打开微信小程序
1. 打开 **微信开发者工具** → 导入项目 → 选择 **`miniprogram`** 文件夹。
2. 点击右上角「详情 → 本地设置」勾选 **「不校验合法域名」**，小程序会自动连上本地 `http://127.0.0.1:8000` 实时后端，首页顶栏会亮起 **🟢 实盘实时** 与当前 **A 股交易日历状态**。
3. 正式面向其他用户上线时，将 `backend/` 部署到带 **HTTPS + 备案域名** 的云服务器或微信云托管，并把 `miniprogram/utils/config.js` 的 `API_BASE` 改成正式 HTTPS 域名即可。

---

## 四、v3.1 全栈生态能力清单（Skill + MCP + 飞书 + 多源行情 + 券商桥接）
1. **微信登录 + JWT + 三级权限（RBAC）+ VIP 兑换码**：普通会员可查看研报、使用模拟持仓与个人参数试算，无法越权修改全局参数、触发全市场同步或发布首席观点。
2. **A 股 2026–2027 法定节假日交易日历**：自动跳过元旦/春节/清明/五一/端午/中秋/国庆与周末，休市日快照自动锚定最近有效交易日。
3. **机构级深度投研引擎（金字塔结构：先重点结论 → 再深度全文）**：财经早读（全球8资产全景表 + 公告淘金/避雷雷达 + 新闻→板块高低位映射）、首席观点（7大宽基表 + 49行业强弱双边表 + 三类账户剧本）、龙虎榜复盘（情绪周期 + 游资作战图谱 + 买卖前五双边席位穿透 + 涨停封单成色表）。
4. **专属 Skill 与标准 MCP Server**：
   - Skill 路径：`.agents/skills/jingyu-quant-ops/SKILL.md`
   - MCP Server：`backend/mcp_server.py`（配置见 `.agents/mcp_config.json` 与 `.mcp.json`，暴露选股、诊股、复盘、飞书同步、多源查询、持仓预警 6 大工具）。
5. **飞书多维表格（Bitable）& 飞书群卡片自动同步**：
   - 配置 `WEBHOOK_FEISHU`（群机器人卡片，1 分钟可用）和/或 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_BITABLE_APP_TOKEN`、`FEISHU_PICKS_TABLE_ID`、`FEISHU_RESEARCH_TABLE_ID`（飞书多维表格自动写入），交易日 **14:36 / 17:36** 自动执行，或调用 `POST /api/sync/feishu`。
6. **多源免费行情适配器（`GET /api/sync/sources`）**：
   - 默认内置免费实时源（东财/新浪/腾讯）+ **Tushare Pro 官方免费积分档**（配置 `TUSHARE_TOKEN` 自动启用 `trade_cal / daily / daily_basic`）+ **AkShare 开源免费库**自动探测 + Choice / 聚宽标准付费接口位。
7. **外部实盘券商持仓桥接与 CSV 同步（`/api/broker/sync` & `/api/broker/sync/csv`）**：
   - 支持本地 Windows 迅投 **QMT / miniQMT** 运行 `backend/scripts/qmt_bridge_client.py` 定时只读上报真实持仓，或直接粘贴同花顺/东方财富/通达信导出的持仓 CSV 文本一键同步，自动绑定 CYQ 止盈线与建议止损价并推送飞书预警。
