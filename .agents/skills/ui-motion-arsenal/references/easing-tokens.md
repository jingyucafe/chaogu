# 缓动曲谱与节奏调优字典（Easing Tokens & Choreography）

本参考表基于 **Bézier Easing (`gre/bezier-easing`)**、**Motion** 与 **Animate UI** 的工程实践整理，所有 `cubic-bezier` 参数均可在 CSS/WXSS 与 JS `BezierEasing(x1, y1, x2, y2)` 中直接复用。

---

## 一、核心贝塞尔缓动曲线字典

| Token 名称 | `cubic-bezier` 控制点 | 曲线性格 | 推荐时长 | 适用场景 |
| :--- | :--- | :--- | :--- | :--- |
| `ease-out-expo` | `(0.16, 1, 0.3, 1)` | 极速起步 + 丝绒刹停 | `360~520ms` | 卡片入场、数字滚停、抽屉/弹窗弹出、页面首屏亮相 |
| `ease-out-quart` | `(0.25, 1, 0.5, 1)` | 稳健干脆减速 | `220~340ms` | 列表相邻项让位（dnd-kit）、手风琴展开、筛选结果刷新 |
| `ease-layout` | `(0.22, 1, 0.36, 1)` | 顺滑重心转移 | `260~360ms` | Tab 指示条滑行（Motion `layoutId`）、分段控件滑块 |
| `ease-spring-soft` | `(0.34, 1.24, 0.64, 1)` | 轻微过冲（~3% 弹性） | `300~420ms` | 卡片选中高亮、Badge 弹现、开关拨片回弹 |
| `ease-spring-bouncy` | `(0.34, 1.56, 0.64, 1)` | 明快回弹（~9% 弹性） | `320~450ms` | 收藏星标点击、复制成功打勾图标、解锁/完成态徽章 |
| `ease-press` | `(0.2, 0, 0, 1)` | 瞬时跟手按压 | `110~150ms` | 按钮/卡片 `:active` 缩放（`scale(0.97)`） |
| `ease-exit` | `(0.4, 0, 1, 1)` | 利落退场 | `150~220ms` | 遮罩关闭、旧内容淡出、Tooltip 消失 |
| `ease-ambient` | `(0.45, 0.05, 0.55, 0.95)` | 正弦呼吸感 | `6s~18s` | React Bits 低速动态底图、柔光呼吸、Magic UI 微光扫过 |

---

## 二、Motion 弹簧参数与 CSS 贝塞尔对照表

当从 React Motion 移植到纯 CSS / 微信小程序 WXSS 时，按以下映射保持一致的物理手感：

| Motion 弹簧配置 | 物理表现 | CSS / WXSS 最佳近似 |
| :--- | :--- | :--- |
| `{ visualDuration: 0.25, bounce: 0.05 }` | 干脆零抖动（切换 Tab / 折叠面板） | `280ms cubic-bezier(0.22, 1, 0.36, 1)` |
| `{ visualDuration: 0.35, bounce: 0.18 }` | 灵动轻回弹（弹窗 / 拨片开关） | `360ms cubic-bezier(0.34, 1.24, 0.64, 1)` |
| `{ visualDuration: 0.40, bounce: 0.32 }` | 弹性反馈（点赞 / 收藏 / 成功对勾） | `420ms cubic-bezier(0.34, 1.56, 0.64, 1)` |
| `{ stiffness: 380, damping: 32, mass: 1 }` | 列表排序让位（dnd kit） | `240ms cubic-bezier(0.25, 1, 0.5, 1)` |
| NumberFlow 默认 900ms 阻尼滚轮 | 逐位数字丝滑刹停 | `680ms cubic-bezier(0.16, 1, 0.3, 1)` |

---

## 三、页面入场编排阶梯（Stagger Choreography）

避免全页元素同时僵硬闪现，也避免过长延迟让人焦躁（总入场完成时间控制在 `≤ 650ms`）：

1. **T = 0ms**：Hero 氛围光晕（低速呼吸开始）+ 主标题逐字/微距浮现（`380ms ease-out-expo`）
2. **T = 60ms**：顶部搜索框 / 快捷入口卡片（错峰 `45ms`）
3. **T = 140ms**：主 Bento 数据区 + NumberFlow 数字滚轮启动（`680ms ease-out-expo`）
4. **T = 220ms**：次级特色横幅 / 列表首屏前 4 项（错峰 `50ms`，超过第 5 项不再叠加延迟，保持即刻可读）

---

## 四、性能与体验自检清单

- [ ] 所有位移与缩放使用 `transform: translate3d(...) scale(...)`，开启 GPU 合成层。
- [ ] 所有滚动数字加上 `font-variant-numeric: tabular-nums;`，百分号/单位零左右抖动。
- [ ] 状态按钮（idle → loading → success）高度与最小宽度锁定，图标居中切换不跳动。
- [ ] 连续快速点击（如狂点日期切换或 Tab 切换）能立即打断并重定位，不积压队列。
- [ ] 单视口内最多 1~2 处持续循环动效（如低速底图 + 主卡片微光），其余均为交互驱动型动效。
