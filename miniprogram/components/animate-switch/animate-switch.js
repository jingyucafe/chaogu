/**
 * <animate-switch> 原生微信小程序弹簧开关组件
 * 灵感源自 imskyleen/animate-ui Switch Primitive：
 * - 拨片按压微挤压拉伸（squash & stretch）+ 松手弹簧过冲回弹（cubic-bezier(0.34, 1.38, 0.64, 1)）
 * - 轨道色与高光同步渐变 + 居中状态符号 + 轻触觉震动反馈
 */
const { haptic } = require('../../utils/bezier-easing');

Component({
  options: {
    styleIsolation: 'apply-shared',
  },

  properties: {
    checked: {
      type: Boolean,
      value: false,
    },
    activeColor: {
      type: String,
      value: '#E53935',
    },
    disabled: {
      type: Boolean,
      value: false,
    },
  },

  data: {
    pressing: false,
  },

  methods: {
    onTouchStart() {
      if (this.data.disabled) return;
      this.setData({ pressing: true });
    },

    onTouchEnd() {
      if (this.data.pressing) {
        this.setData({ pressing: false });
      }
    },

    onTap() {
      if (this.data.disabled) return;
      const next = !this.data.checked;
      haptic('light');
      this.setData({ checked: next, pressing: false });
      this.triggerEvent('change', { value: next });
    },
  },
});
