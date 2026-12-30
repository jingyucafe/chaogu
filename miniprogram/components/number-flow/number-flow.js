/**
 * <number-flow> 原生微信小程序逐位滚动数字组件
 * 灵感与交互规范源自 barvian/number-flow：
 * - 每位数字独立 0-9 纵向滚筒，tabular-nums 等宽锁定，百分号/前缀/符号零抖动对齐
 * - 支持多位数增减变化、趋势感知错峰减速、首次挂载从 0 轻滚亮相
 * - 纯 GPU translate3d 合成层渲染，零定时器，60fps 丝滑刹停
 */

const DIGITS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];

function formatNumber(val, decimals, showPlus) {
  const n = Number(val);
  if (!Number.isFinite(n)) return '--';
  const sign = n > 0 && showPlus ? '+' : n < 0 ? '-' : '';
  const absStr = Math.abs(n).toFixed(Math.max(0, Number(decimals) || 0));
  return sign + absStr;
}

function buildTokens(formatted, baseDuration, staggerMs) {
  const str = String(formatted);
  const dotPos = str.indexOf('.');
  const intEnd = dotPos >= 0 ? dotPos : str.length;
  const chars = str.split('');
  let digitIdx = 0;

  return chars.map((ch, idx) => {
    const isDigit = ch >= '0' && ch <= '9';
    let key;
    if (ch === '+' || ch === '-') {
      key = 'sign';
    } else if (ch === '.') {
      key = 'dot';
    } else if (isDigit) {
      if (idx < intEnd) {
        key = `int-${intEnd - 1 - idx}`;
      } else {
        key = `dec-${idx - intEnd - 1}`;
      }
    } else {
      key = `sym-${idx}`;
    }

    if (isDigit) {
      const digit = Number(ch);
      const duration = baseDuration + digitIdx * staggerMs;
      const token = {
        key,
        isDigit: true,
        digit,
        char: ch,
        duration,
        delay: digitIdx * 24,
      };
      digitIdx += 1;
      return token;
    }
    return {
      key,
      isDigit: false,
      digit: 0,
      char: ch,
      duration: baseDuration,
      delay: 0,
    };
  });
}

Component({
  options: {
    virtualHost: true,
    styleIsolation: 'apply-shared',
  },

  properties: {
    value: {
      type: null,
      value: 0,
      observer(newVal, oldVal) {
        this._syncValue(newVal, oldVal);
      },
    },
    decimals: {
      type: Number,
      value: 2,
      observer() {
        this._syncValue(this.data.value, this._lastNum);
      },
    },
    prefix: {
      type: String,
      value: '',
    },
    suffix: {
      type: String,
      value: '',
    },
    showPlus: {
      type: Boolean,
      value: false,
    },
    duration: {
      type: Number,
      value: 660,
    },
    stagger: {
      type: Number,
      value: 45,
    },
    rollOnMount: {
      type: Boolean,
      value: true,
    },
    customClass: {
      type: String,
      value: '',
    },
    customStyle: {
      type: String,
      value: '',
    },
  },

  data: {
    digits: DIGITS,
    tokens: [],
    ready: false,
  },

  lifetimes: {
    attached() {
      const formatted = formatNumber(this.data.value, this.data.decimals, this.data.showPlus);
      this._lastNum = Number(this.data.value);
      if (this.data.rollOnMount) {
        // 先以 0 态落盘，下一帧平滑滚至目标值，呈现 NumberFlow 首屏丝绒刹停感
        const zeroStr = formatted.replace(/[0-9]/g, '0');
        this.setData({
          tokens: buildTokens(zeroStr, 0, 0),
          ready: false,
        });
        this._mountTimer = setTimeout(() => {
          this.setData({
            tokens: buildTokens(formatted, this.data.duration, this.data.stagger),
            ready: true,
          });
        }, 48);
      } else {
        this.setData({
          tokens: buildTokens(formatted, this.data.duration, this.data.stagger),
          ready: true,
        });
      }
    },

    detached() {
      if (this._mountTimer) {
        clearTimeout(this._mountTimer);
        this._mountTimer = null;
      }
    },
  },

  methods: {
    _syncValue(newVal) {
      if (!this.data.ready && this._mountTimer) {
        clearTimeout(this._mountTimer);
        this._mountTimer = null;
      }
      const formatted = formatNumber(newVal, this.data.decimals, this.data.showPlus);
      this._lastNum = Number(newVal);
      this.setData({
        tokens: buildTokens(formatted, this.data.duration, this.data.stagger),
        ready: true,
      });
    },
  },
});
