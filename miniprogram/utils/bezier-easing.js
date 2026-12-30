/**
 * 鲸鱼看盘笔记 - Bézier Easing 精确缓动引擎 & 动效曲谱
 * 移植自 gre/bezier-easing（MIT License，Dmitry Baranovskiy 代数闭式求解器）
 * 用于：Canvas 2D K线/图表动画、JS 数值插值、以及与 WXSS cubic-bezier 保持严格同步的缓动曲谱
 */

function linearEasing(x) {
  return x <= 0 ? 0 : x >= 1 ? 1 : x;
}

const { min, max, cbrt, sqrt, acos, cos } = Math;

function x2t(x, a, b, c) {
  const j = 1 / max(c, sqrt(x));
  const k = x * j;
  const l = k * j;
  const s = c * j;
  const q = b * l;
  const m = s * s + q;
  const h = -s * (s * s + 1.5 * q) - a * k * l;
  const D = h * h - m * m * m;
  let v;
  if (!m || D > 1e-12 * h * h) {
    const U = -cbrt(h < 0 ? h - sqrt(D) : h + sqrt(D));
    v = U + m / U || 0;
  } else {
    const r = sqrt(m);
    v = 2 * r * cos(acos(max(-1, min(1, -h / (m * r)))) / 3);
  }
  return min(1, k / (v + s));
}

function calcY(t, ay, by, cy) {
  return ((ay * t + by) * t + cy) * t;
}

/**
 * 构造精确的 cubic-bezier(mX1, mY1, mX2, mY2) 缓动函数
 * 注意：mX1 / mX2 须在 [0, 1] 之间；mY1 / mY2 允许超出 [0, 1]（用于弹簧过冲）
 */
function bezier(mX1, mY1, mX2, mY2) {
  if (!(0 <= mX1 && mX1 <= 1 && 0 <= mX2 && mX2 <= 1)) {
    throw new Error('bezier x values must be in [0, 1] range');
  }
  if (mX1 === mY1 && mX2 === mY2) {
    return linearEasing;
  }

  const a = (3 * mX1 - 3 * mX2 + 1) / 2;
  const b = mX2 - 2 * mX1;
  const c = mX1;

  const ay = 3 * mY1 - 3 * mY2 + 1;
  const by = 3 * (mY2 - 2 * mY1);
  const cy = 3 * mY1;

  return function BezierEasing(x) {
    if (!(x > 0 && x < 1)) {
      return linearEasing(x);
    }
    return calcY(x2t(x, a, b, c), ay, by, cy);
  };
}

/** 与 app.wxss 严格一一对应的动效曲谱 */
const CURVES = {
  // 极速起步 + 丝绒刹停：卡片入场、NumberFlow 滚停、抽屉弹出
  easeOutExpo: bezier(0.16, 1, 0.3, 1),
  // 稳健干脆减速：dnd-kit 邻居让位、折叠展开、列表刷新
  easeOutQuart: bezier(0.25, 1, 0.5, 1),
  // 顺滑重心转移：Motion layoutId 滑块、Tab 指示条
  easeLayout: bezier(0.22, 1, 0.36, 1),
  // 轻微弹簧过冲 (~3%)：开关拨片、预设切换
  springSoft: bezier(0.34, 1.24, 0.64, 1),
  // 明快回弹 (~9%)：收藏星标、复制成功对勾
  springBouncy: bezier(0.34, 1.56, 0.64, 1),
  // 瞬时跟手按压
  press: bezier(0.2, 0, 0, 1),
  // 利落退场
  exit: bezier(0.4, 0, 1, 1),
};

const CSS_CURVES = {
  easeOutExpo: 'cubic-bezier(0.16, 1, 0.3, 1)',
  easeOutQuart: 'cubic-bezier(0.25, 1, 0.5, 1)',
  easeLayout: 'cubic-bezier(0.22, 1, 0.36, 1)',
  springSoft: 'cubic-bezier(0.34, 1.24, 0.64, 1)',
  springBouncy: 'cubic-bezier(0.34, 1.56, 0.64, 1)',
  press: 'cubic-bezier(0.2, 0, 0, 1)',
  exit: 'cubic-bezier(0.4, 0, 1, 1)',
};

/**
 * 轻量数值补间驱动器（适配小程序逻辑层 & Canvas 动画，返回 cancel 取消句柄）
 */
function animateValue({
  from = 0,
  to = 1,
  duration = 520,
  easing = CURVES.easeOutExpo,
  onUpdate,
  onComplete,
}) {
  const easeFn = typeof easing === 'function' ? easing : CURVES[easing] || CURVES.easeOutExpo;
  const start = Date.now();
  let stopped = false;
  let timer = null;

  function step() {
    if (stopped) return;
    const elapsed = Date.now() - start;
    const raw = duration <= 0 ? 1 : Math.min(1, elapsed / duration);
    const eased = easeFn(raw);
    const current = from + (to - from) * eased;
    if (typeof onUpdate === 'function') {
      onUpdate(current, raw);
    }
    if (raw < 1) {
      timer = setTimeout(step, 16);
    } else if (typeof onComplete === 'function') {
      onComplete(to);
    }
  }

  step();

  return function cancel() {
    stopped = true;
    if (timer) clearTimeout(timer);
  };
}

/** 统一轻触觉反馈封装（静默兼容不支持震动的设备/开发者工具） */
function haptic(type = 'light') {
  try {
    if (typeof wx !== 'undefined' && wx.vibrateShort) {
      wx.vibrateShort({ type });
    }
  } catch (e) {
    // 忽略低版本或模拟环境异常
  }
}

module.exports = {
  bezier,
  CURVES,
  CSS_CURVES,
  animateValue,
  haptic,
};
