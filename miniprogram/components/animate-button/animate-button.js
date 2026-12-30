/**
 * <animate-button> 原生微信小程序三态微交互按钮组件
 * 融合 Animate UI（等待/完成态图标稳稳居中 + 弹簧回弹）与 Magic UI（Shimmer 流光 CTA / 复制按钮）
 * 支持 status: 'idle' | 'loading' | 'success'
 * 支持 variant: 'primary' | 'outline' | 'warm' | 'glass' | 'chip'
 */
const { haptic } = require('../../utils/bezier-easing');

Component({
  options: {
    virtualHost: true,
    styleIsolation: 'apply-shared',
  },

  properties: {
    text: {
      type: String,
      value: '执行操作',
    },
    loadingText: {
      type: String,
      value: '计算中...',
    },
    successText: {
      type: String,
      value: '已完成',
    },
    icon: {
      type: String,
      value: '',
    },
    status: {
      type: String,
      value: 'idle', // idle | loading | success
    },
    variant: {
      type: String,
      value: 'primary', // primary | outline | warm | glass | chip
    },
    shimmer: {
      type: Boolean,
      value: false,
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

  methods: {
    onTap() {
      if (this.data.status === 'loading') return;
      haptic('light');
      this.triggerEvent('tapbtn');
    },
  },
});
