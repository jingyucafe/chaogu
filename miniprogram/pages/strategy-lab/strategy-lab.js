const api = require('../../utils/api');
const { haptic } = require('../../utils/bezier-easing');

function enrichFunnelBars(funnel) {
  const list = Array.isArray(funnel) ? funnel : [];
  if (!list.length) return [];
  const maxCount = Math.max(1, Number(list[0].count) || 1);
  return list.map((item, idx) => {
    const c = Math.max(0, Number(item.count) || 0);
    const ratio = idx === 0
      ? 100
      : Math.max(8, Math.min(96, Math.round((Math.log10(c + 1) / Math.log10(maxCount + 1)) * 100)));
    return Object.assign({}, item, { pctWidth: ratio });
  });
}

Page({
  data: {
    params: {
      pct_min: 3.0,
      pct_max: 5.0,
      volume_ratio_min: 1.0,
      turnover_min: 5.0,
      turnover_max: 10.0,
      market_cap_min: 50,
      market_cap_max: 200,
      require_volume_expand: true,
      require_ma_bullish: true,
      require_sector_resonance: true,
      min_sector_pct: 1.0,
      max_position_percentile: 0.75,
      min_risk_reward_ratio: 1.5,
      reject_tail_spike: true,
      max_tail_spike_pct: 2.2,
    },
    defaults: null,
    presets: [],
    activePreset: 'balanced',
    recommendedKey: 'balanced',
    recommendedName: '震荡标准版',
    result: null,
    funnelWithPct: [],
    backtest: null,
    simStatus: 'idle',
    saveSuccessText: '已保存',
    backtestStatus: 'idle',
  },

  async onLoad() {
    const [res, presetRes] = await Promise.all([api.getTailParams(), api.getPresets()]);
    const presets = (presetRes && presetRes.presets) || [];
    const recKey = (presetRes && presetRes.recommended_key) || 'balanced';
    const recObj = presets.find((p) => p.key === recKey);
    this.setData({
      params: res.params || this.data.params,
      defaults: res.defaults || this.data.params,
      presets,
      recommendedKey: recKey,
      recommendedName: recObj ? recObj.name : '震荡标准版',
    });
    this.runSimulation(false);
  },

  onUnload() {
    if (this._simTimer) clearTimeout(this._simTimer);
    if (this._btTimer) clearTimeout(this._btTimer);
  },

  applyPreset(e) {
    const key = e.currentTarget.dataset.key;
    const found = this.data.presets.find((p) => p.key === key);
    if (!found || !found.params) return;
    haptic('light');
    this.setData({
      activePreset: key,
      params: Object.assign({}, this.data.params, found.params),
    }, () => {
      wx.showToast({ title: `已切换：${found.name}`, icon: 'none' });
      this.runSimulation(false);
    });
  },

  async runBacktest() {
    if (this.data.backtestStatus === 'loading') return;
    this.setData({ backtestStatus: 'loading' });
    try {
      const report = await api.runBacktest(this.data.params);
      haptic('medium');
      this.setData({ backtest: report, backtestStatus: 'success' });
      if (this._btTimer) clearTimeout(this._btTimer);
      this._btTimer = setTimeout(() => {
        this.setData({ backtestStatus: 'idle' });
      }, 1800);
    } catch (e) {
      this.setData({ backtestStatus: 'idle' });
      wx.showToast({ title: '回测执行失败，请重试', icon: 'none' });
    }
  },

  onNumInput(e) {
    const field = e.currentTarget.dataset.field;
    const val = parseFloat(e.detail.value);
    if (!Number.isNaN(val)) {
      this.setData({ [`params.${field}`]: val });
    }
  },

  onSwitchChange(e) {
    const field = e.currentTarget.dataset.field;
    this.setData({ [`params.${field}`]: Boolean(e.detail.value) });
  },

  onRunAndSave() {
    this.runSimulation(true);
  },

  async runSimulation(shouldSave = true) {
    const saveFlag = typeof shouldSave === 'boolean' ? shouldSave : true;
    if (saveFlag) {
      if (this.data.simStatus === 'loading') return;
      this.setData({ simStatus: 'loading' });
    }
    try {
      const res = await api.simulateTailStrategy(this.data.params, saveFlag);
      const app = getApp();
      this.setData({
        result: res,
        funnelWithPct: enrichFunnelBars(res && res.funnel),
      });
      if (saveFlag) {
        if (app) app.setTailParams(this.data.params);
        haptic('medium');
        const cnt = (res && res.stocks && res.stocks.length) || 0;
        this.setData({
          simStatus: 'success',
          saveSuccessText: `已保存 · 匹配 ${cnt} 只`,
        });
        if (this._simTimer) clearTimeout(this._simTimer);
        this._simTimer = setTimeout(() => {
          this.setData({ simStatus: 'idle' });
        }, 1800);
      }
    } catch (e) {
      if (saveFlag) {
        this.setData({ simStatus: 'idle' });
        wx.showToast({ title: '试算失败，请稍后重试', icon: 'none' });
      }
    }
  },

  resetDefaults() {
    if (!this.data.defaults) return;
    haptic('light');
    this.setData({ params: Object.assign({}, this.data.defaults), activePreset: 'balanced' }, () => {
      this.runSimulation(true);
    });
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
  },
});
