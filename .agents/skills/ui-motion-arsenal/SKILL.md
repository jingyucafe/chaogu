---
name: ui-motion-arsenal
description: 八大开源 UI 动效库（Liquid Glass React、Motion、NumberFlow、dnd kit、Animate UI、React Bits、Magic UI、Bézier Easing）核心用法、交互特性、缓动曲线节奏调优与跨平台（React/Web 与原生微信小程序）落地指南。当需要设计/实现页面动效、数字滚动、液态玻璃、弹簧布局、拖拽排序、按钮/开关微交互、标题入场与低速氛围背景、或精调贝塞尔缓动曲线时激活此 Skill。
---

# 八大开源 UI 动效库实战资产手册（UI Motion Arsenal）

> 沉淀自 8 个主流开源动效库的一手架构与工程实践，同时提供 **Web / React 标准用法** 与 **原生微信小程序 1:1 移植策略**。
> 进阶缓动曲线字典见 [`references/easing-tokens.md`](./references/easing-tokens.md)，微信小程序移植规范见 [`references/miniprogram-bridge.md`](./references/miniprogram-bridge.md)。

---

## 一、快速选型决策矩阵（先定交互角色，再选库）

| 需求场景 | 首选库 | 核心机制 | 推荐节奏 / 曲线 | 避坑红线 |
| :--- | :--- | :--- | :--- | :--- |
| 苹果液态玻璃卡片 / 悬浮胶囊 / 折射按钮 | **Liquid Glass React** | SVG `feDisplacementMap` 边缘折射 + 色散 + `backdrop-filter` | 弹性形变 `elasticity: 0.15~0.35` | Safari/Firefox 不支持 SVG 滤镜折射，必须保留磨砂 + 高光描边降级 |
| 面板展开/折叠、Tab 滑块、容器尺寸变化、相邻元素让位 | **Motion** | FLIP 布局动画 (`layout` / `layoutId`) + 混合 WAAPI/JS 弹簧引擎 | `spring(visualDuration: 0.35, bounce: 0.15)` 或 `cubic-bezier(0.22, 1, 0.36, 1)` | 禁止直接过渡 `width/height/top/left` 导致重排；优先 `transform` / `grid-template-rows` |
| 价格、涨跌幅、胜率、进度环、统计数值变化 | **NumberFlow** | 逐位垂直滚轮 + `Intl.NumberFormat` + `tabular-nums` 对齐 | 滚动 `700~900ms` 阻尼缓出，透明度 `350~450ms ease-out` | 必须使用等宽数字 (`font-variant-numeric: tabular-nums`) 锁定百分号与前缀不抖动 |
| 自选列表/看板卡片长按拖拽排序 | **dnd kit** | 分层抽象 (`abstract`/`dom`/`sortable`) + 乐观相邻让位 + 松手弹簧落位 | 邻居让位 `220ms cubic-bezier(0.25, 1, 0.5, 1)` | 移动端必须区分滚动与拖拽（长按触发或专用拖拽手柄 + 触觉反馈 `vibrateShort`） |
| 开关回弹、加载→完成状态按钮、弹窗/手风琴基础组件 | **Animate UI** | Radix/Base UI/React Aria 无痛替换导入 + 统一弹簧 Token | 交互按压 `120ms`，图标切换微模糊 `2px` 桥接 `180ms` | 图标切换外框尺寸须锁死居中，防止按钮文字/图标抖动 |
| Hero 标题逐字入场、低速动态底图、科技感质感背景 | **React Bits** | Copy-paste JS/TS + CSS/Tailwind 动画组件与低频 Ambient Shader | 逐字错峰 `30~45ms/字`，背景周期 `12~24s` 极慢漂移 | 背景动效绝对不能抢文字对比度；单屏最多 1 个主视觉锚点 |
| 复制按钮、流光扫边、进度条/微交互 CTA | **Magic UI** | Shadcn Registry (`@magicui/*`) 拿来即用微交互组件 | 流光周期 `3.5~6s`，反馈态保持 `1400~1800ms` 复位 | 同一首屏避免叠加超过 2 个高注意力流光/粒子特效 |
| Canvas / JS 逐帧动画、自定义起步/减速节奏 | **Bézier Easing** | 代数法（Cardano/三角）精确求 `cubic-bezier(x1,y1,x2,y2)` | 见下方缓动曲谱表 | `x1, x2` 必须在 `[0, 1]`；`y1, y2` 可超界（如 `1.28`）模拟弹簧过冲 |

---

## 二、八大开源库核心用法与交互特性精要

### 1. Liquid Glass React | 液态玻璃
- **仓库**：`github.com/rdev/liquid-glass-react`
- **安装**：`npm install liquid-glass-react`
- **核心原理**：
  - 使用内联 SVG `<filter>` + `<feImage>` 位移贴图（支持 `standard` / `polar` / `prominent` / `shader` 四种折射模式）对边缘像素进行透镜折射，并叠加 RGB 通道微偏移实现色散（Chromatic Aberration），配合 `backdrop-filter: blur() saturate()` 与边缘高光描边，还原 Apple Liquid Glass 质感。
- **关键 Props**：
  - `displacementScale` (默认 `70`)：边缘折射弯曲强度
  - `blurAmount` (默认 `0.0625`)：磨砂模糊度
  - `saturation` (默认 `140`)：背景色彩饱和度增强（拉高通透感的关键）
  - `aberrationIntensity` (默认 `2`)：边缘色散强度
  - `elasticity` (默认 `0.15`)：鼠标靠近/按下时的液态形变弹性
  - `cornerRadius` (默认 `999`)、`overLight` (浅底增强模糊与阴影)、`mouseContainer` (扩大响应容器)
- **典型代码**：
  ```tsx
  import LiquidGlass from 'liquid-glass-react'

  <LiquidGlass
    displacementScale={64}
    blurAmount={0.1}
    saturation={140}
    aberrationIntensity={2}
    elasticity={0.25}
    cornerRadius={24}
    overLight
  >
    <div className="p-4">液态玻璃内容</div>
  </LiquidGlass>
  ```
- **交互特性**：光随底变、边缘折射高光、按压微缩回弹；适合顶部悬浮搜索栏、Hero 指标浮窗、悬浮操作胶囊。

---

### 2. Motion | 弹簧与布局（原 Framer Motion）
- **仓库**：`github.com/motiondivision/motion`（官网 `motion.dev`）
- **安装**：`npm install motion`（Vue 用 `motion-v`）
- **核心原理**：混合引擎（GPU 硬件加速 WAAPI + JS 物理弹簧），最核心杀手锏是 **FLIP 自动布局动画（`layout` / `layoutId`）**——当面板展开、Tab 切换或兄弟元素尺寸改变时，自动计算前后几何框差值并用 `transform` 逆推插值，让相邻元素平滑让位，零生硬跳变。
- **核心 API**：
  - `layout` / `layout="position"`：自动平滑位移/改宽
  - `layoutId="active-pill"`：跨组件共享指示条平滑滑行（如分段控件、Tab 底部红条）
  - `<AnimatePresence mode="popLayout">`：离场动效 + 同级元素立即顺滑补位
  - `transition={{ type: 'spring', visualDuration: 0.35, bounce: 0.15 }}`：直觉化弹簧参数
  - `whileHover` / `whileTap={{ scale: 0.97 }}`：触控手势微回弹
- **典型代码**：
  ```tsx
  import { motion, AnimatePresence } from 'motion/react'

  {tabs.map(t => (
    <button key={t.id} onClick={() => setActive(t.id)} className="relative">
      {active === t.id && (
        <motion.span
          layoutId="tab-indicator"
          transition={{ type: 'spring', visualDuration: 0.3, bounce: 0.18 }}
          className="absolute inset-x-0 bottom-0 h-0.5 bg-red-500"
        />
      )}
      {t.label}
    </button>
  ))}
  ```

---

### 3. NumberFlow | 数字滚动
- **仓库**：`github.com/barvian/number-flow`（官网 `number-flow.barvian.me`）
- **安装**：`npm install @number-flow/react`（或 `number-flow` 原生 Web Component / `@number-flow/vue`）
- **核心原理**：
  - 基于 `Intl.NumberFormat` 将数字拆分为 `prefix`、逐位 `digit`、小数点/千分位 `symbol`、`suffix`，每位数字采用独立纵向滚轮轨道滚动；
  - 默认 `transformTiming` 为 `900ms` 阻尼弹簧近似 `linear(...)` 曲线，`opacityTiming` 为 `450ms ease-out`；
  - 通过 `trend`（默认 `(oldVal, val) => Math.sign(val - oldVal)`）决定向上滚（增）还是向下滚（减）；
  - 使用 `<NumberFlowGroup>` 可协同周边元素宽度平滑过渡，百分号与单位稳稳对齐不跳动。
- **典型代码**：
  ```tsx
  import NumberFlow, { NumberFlowGroup } from '@number-flow/react'

  <NumberFlowGroup>
    <NumberFlow
      value={83.33}
      format={{ minimumFractionDigits: 2, maximumFractionDigits: 2 }}
      suffix="%"
      trend={1}
      transformTiming={{ duration: 750, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' }}
    />
  </NumberFlowGroup>
  ```
- **交互特性**：数据刷新、日期切换、参数试算、回测结果变更时，视线自然被引导到变化的数字位，金融/量化仪表盘提升高级感最立竿见影的组件。

---

### 4. dnd kit | 拖拽排序
- **仓库**：`github.com/clauderic/dnd-kit`（官网 `dndkit.com`）
- **安装**：新一代分层架构 `@dnd-kit/react` + `@dnd-kit/dom`（经典版 `@dnd-kit/core` + `@dnd-kit/sortable` + `@dnd-kit/utilities`）
- **核心原理**：
  - 无框架耦合内核（`@dnd-kit/abstract`）+ DOM 适配层（`@dnd-kit/dom`）+ 排序扩展（`@dnd-kit/dom/sortable`）；
  - 内置 Pointer / Touch / Keyboard 传感器与碰撞检测；
  - 拖起卡片后，被拖拽项浮起（提升阴影 + 微放大 `scale(1.02)`），相邻项通过 `OptimisticSortingPlugin` 提前用 `transform: translate3d(...)` 平滑让位，松手后通过 `defaultSortableTransition` 弹簧自然落位。
- **典型代码（经典 React Sortable 范式）**：
  ```tsx
  import { DndContext, closestCenter } from '@dnd-kit/core'
  import { SortableContext, useSortable, arrayMove, verticalListSortingStrategy } from '@dnd-kit/sortable'
  import { CSS } from '@dnd-kit/utilities'

  function SortableItem({ id, children }) {
    const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id })
    return (
      <div
        ref={setNodeRef}
        style={{ transform: CSS.Transform.toString(transform), transition, zIndex: isDragging ? 20 : 1 }}
        {...attributes}
        {...listeners}
      >
        {children}
      </div>
    )
  }
  ```

---

### 5. Animate UI | 开关与按钮
- **仓库**：`github.com/imskyleen/animate-ui`（官网 `animate-ui.com`）
- **安装**：`npx @animate-ui/cli@latest animate all` 或 `npm install @animate-ui/react motion`
- **核心原理**：
  - 为 Radix UI / Base UI / React Aria（以及 Vue 的 reka-ui）提供**同 API 动画化原语**，只改 `import` 即可让所有 shadcn/ui 组件获得一致的弹簧反馈；
  - 吸收 Emil Kowalski 实用动效法则：触发点锚定、进出场用 `ease-out`、按压瞬时反馈、状态/图标切换用 `2px` 轻模糊桥接消除硬切；
  - 定义三档动效强度：**Subtle（日常克制默认）** / **More（轻增强）** / **Expressive（高光时刻）**。
- **核心交互特征**：
  - **开关（Switch）**：拨片带阻尼过冲回弹 + 轻挤压拉伸（thumb squash-stretch），图标/状态色同步过渡；
  - **状态按钮（Liquid / Ripple / Stateful Button）**：`idle → loading → success` 三态切换时，图标在固定容器内绝对居中交叉淡入淡出，按钮尺寸稳如泰山。

---

### 6. React Bits | 文字与背景
- **仓库**：`github.com/DavidHDev/react-bits`（官网 `reactbits.dev`）
- **安装**：Copy-paste 或 CLI（每组件提供 JS/TS × CSS/Tailwind 四种版本）
- **组件生态（220+ 组件）**：
  - **Text Animations (33)**：`SplitText`（逐字入场）、`BlurText`（模糊浮现）、`ShinyText`（文字微光扫过）、`DecryptedText`、`GradientText`
  - **Backgrounds (67)**：`Aurora`（低速极光渐变）、`Silk`、`DotGrid`、`Particles`、`LightRays`
  - **Animations / Components / Micro**：光标磁吸、3D 倾斜卡片、滚动显隐等
- **核心交互铁律**：标题逐字入场错峰 `30~45ms`，单字位移控制在 `12~20rpx`（`6~10px`）并配 `0 → 1` 透明度与轻模糊消散；搭配 **12s~24s 超低速柔光动态底图**，营造呼吸感而不抢正文可读性。

---

### 7. Magic UI | 微交互组件
- **仓库**：`github.com/magicuidesign/magicui`（官网 `magicui.design`）
- **安装**：在 `components.json` 配置 `"@magicui": "https://magicui.design/r/{name}.json"` 后执行 `npx shadcn@4.24.1 add @magicui/<slug>`
- **核心高价值组件**：
  - **微交互按钮**：`shiny-button`、`shimmer-button`、`ripple-button`、一键复制（图标切换 + Toast/Badge 反馈）
  - **进度与指标**：`animated-circular-progress-bar`、`number-ticker`、流光进度条
  - **边框与卡片焦点**：`border-beam`（流光扫边）、`shine-border`、`magic-card`、`bento-grid`、`blur-fade`
- **使用原则**：面向“关键转化点与高价值模块”（如策略主卡、操作主 CTA、回测进度条），克制使用，避免满屏炫技。

---

### 8. Bézier Easing | 贝塞尔缓动
- **仓库**：`github.com/gre/bezier-easing`
- **安装**：`npm install bezier-easing`
- **核心原理**：
  - 纯数学实现 CSS `cubic-bezier(x1, y1, x2, y2)`，新版采用 Dmitry Baranovskiy 的**代数闭式求解器**（`u = 1/t` 缩放 + Cardano / 三角求根），避免高次项除零不稳定，在 `x ∈ [0, 1]` 区间全精度、零迭代开销；
  - 被 React Native、Motion、Popmotion、Lottie-Web、AntV G 广泛内置。
- **典型代码**：
  ```js
  import BezierEasing from 'bezier-easing'
  const easeOutExpo = BezierEasing(0.16, 1, 0.3, 1)
  const easeSpringSoft = BezierEasing(0.34, 1.32, 0.64, 1)
  // 在 requestAnimationFrame / Canvas 中：progress = easeOutExpo(elapsed / duration)
  ```

---

## 三、统一缓动节奏调优法则（Motion Choreography）

调优任何前端页面动效时，严格按以下 **4 条工程纪律**执行：

1. **按动作性质选曲线（绝不全局乱用 `ease` 或 `linear`）**：
   - **元素入场 / 展开 / 数字滚停**：强减速 `cubic-bezier(0.16, 1, 0.3, 1)`（起步干脆，落位丝滑不拖沓）。
   - **Tab 滑块 / 布局让位 / 面板缩放**：丝滑平衡 `cubic-bezier(0.22, 1, 0.36, 1)` 或轻微过冲 `cubic-bezier(0.34, 1.24, 0.64, 1)`。
   - **按钮回弹 / 开关拨片 / 收藏星标**：物理弹簧过冲 `cubic-bezier(0.34, 1.56, 0.64, 1)`。
   - **元素离场 / 遮罩关闭**：快速干脆 `cubic-bezier(0.4, 0, 1, 1)`（时长比入场短 30%）。
2. **高频操作必须短（Speed Gate）**：
   - 按钮按压 / 开关切换：`140~220ms`
   - Tab 滑块 / 分段切换：`240~320ms`
   - 卡片错峰入场：`360~480ms`（错峰间隔 `45~65ms`，总延迟上限 `≤ 320ms`）
   - 数字滚动（NumberFlow）：`550~780ms`（高频刷新用 `520ms`，首屏亮相用 `750ms`）
   - 氛围底图 / 微光扫边：`6s~18s` 极低速循环，绝不干扰阅读
3. **只动合成层属性（60/120fps 铁律）**：
   - 优先动画 `transform`、`opacity`；折叠展开用 `grid-template-rows: 0fr → 1fr` 替代 `height: auto`。
4. **尊重减弱动效（Reduced Motion）**：
   - Web 使用 `@media (prefers-reduced-motion: reduce)` 保留透明度变化、归零位移动画。

---

## 四、复用与调用方式

以后在任意项目中（React / Next.js / Vue / 微信小程序）提出类似需求，只需直接说：
- **“调用 `ui-motion-arsenal` 给这个页面加动效并调缓动节奏”**
- **“按 `ui-motion-arsenal` 的 NumberFlow + Motion 规范重构数据看板”**
- **“用 `ui-motion-arsenal` 的贝塞尔缓动曲谱优化按钮和弹窗手感”**

本 Skill 即可按当前技术栈（Web 直接安装原库 / 小程序按 `references/miniprogram-bridge.md` 无损移植）自动选型落地。
