# 原生微信小程序动效移植规范（8 大库 → WXML / WXSS / JS / Canvas）

原生微信小程序运行在双线程（逻辑层 JS + 渲染层 WebView / Skyline）环境，无法直接运行 React DOM、Radix UI 或 SVG `feDisplacementMap` 滤镜。本指南提供 8 大动效库在微信小程序中的 **高性能、零体积膨胀 1:1 移植方案**。

---

## 一、8 大库 → 小程序原生等价实现映射

| 原生 Web 库 | 小程序移植方案 | 推荐文件路径 | 性能与兼容要点 |
| :--- | :--- | :--- | :--- |
| **1. Liquid Glass React** | `backdrop-filter: blur() saturate()` + 多层内折射高光描边 (`inset box-shadow`) + 顶部镜面渐变高光层 + 弹性按压 | `app.wxss` (`.liquid-glass`, `.liquid-pill`) | 微信 iOS/Android 现代基础库均支持 `backdrop-filter`；低版本自动回退至高透白底 + 柔和外阴影，保证文字清晰 |
| **2. Motion** | 滑动指示胶囊（基于索引计算 `translateX` + 弹簧贝塞尔）+ `grid-template-rows: 0fr→1fr` 平滑折叠 + `.spring-press` 按压反馈 | `app.wxss` + 页面局部指示滑块 | 全程走 CSS `transform` 合成层，避免频繁 `setData` 造成双线程通信瓶颈 |
| **3. NumberFlow** | 自定义组件 `<number-flow>`：解析符号/整数/小数点/后缀，每位数字渲染 `0-9` 纵向滚筒轨道，通过 `translateY(-digit * 10%)` + `ease-out-expo` 驱动逐位滚动 | `components/number-flow/` | 支持 `tabular-nums` 等宽锁定、`trend` 方向感知、错峰 `stagger` 与任意精度小数；零定时器、纯 GPU 滚动 |
| **4. dnd kit** | 自定义组件 `<sortable-list>` 或页面触摸排序控制器：长按拖拽手柄触发 `wx.vibrateShort({ type: 'light' })`，计算 `deltaY` 与 `targetIndex`，相邻项用 `translate3d(0, offset, 0)` 实时平滑让位，松手弹簧落位 | `pages/profile/` 或 `components/sortable-list/` | 仅在手柄区域绑定 `catch:touchmove`（阻止页面滚动），避免影响正常列表上下滑动 |
| **5. Animate UI** | 自定义组件 `<animate-button>`（`idle` / `loading` / `success` 三态居中过渡 + 弹簧按压 + 触觉反馈）+ `<animate-switch>`（阻尼拉伸回弹拨片开关） | `components/animate-button/`, `components/animate-switch/` | 三态图标使用绝对定位叠层 + `scale/opacity` 交叉过渡，外框宽度与中心坐标零偏移 |
| **6. React Bits** | Hero 低速呼吸极光底图（`.hero-ambient` 双柔光球 14s 极慢漂移）+ 标题/字符错峰浮现（`.split-char` / `.stagger-in`） | `app.wxss` | 使用伪元素或独立 `pointer-events: none` 背景层，低透明度（0.35~0.55）确保绝对不抢正文对比度 |
| **7. Magic UI** | 主卡片流光扫边（`.magic-shine` 4.8s 柔光斜掠）+ 一键复制/状态微交互按钮 + 平滑过渡进度条（`.magic-progress-fill`） | `app.wxss` + `<animate-button>` | 流光层使用 `translateX` 替代 `background-position`，完全不触发重绘 |
| **8. Bézier Easing** | 直接移植 `gre/bezier-easing` 代数求解器为 CommonJS 工具模块，附带预设曲谱与 `animateValue()` 帧驱动器（适配 Canvas 2D K 线过渡、图表数字与自定义手势） | `utils/bezier-easing.js` | 体积 < 3KB，无任何外部依赖，与 CSS `cubic-bezier` 曲线数学完全一致 |

---

## 二、小程序双线程防卡顿红线

1. **禁止在 `touchmove` 中高频全量 `setData`**：拖拽排序仅更新受影响的 `draggingIndex` / `dragY` / `targetIndex` 三个轻量标量字段（或用 WXS 处理高频跟手位移）。
2. **优先 CSS Transition / Keyframes 替代 JS `setInterval`**：像 `<number-flow>` 滚轮只需在数值变化时 `setData` 一次目标数字数组，60fps 滚轮动画完全交给渲染层合成器完成。
3. **善用触觉反馈放大微交互质感**：开关切换、预设切换、长按拖起、复制/加入账本成功时配合 `wx.vibrateShort({ type: 'light' })`，体感质感直接翻倍。
