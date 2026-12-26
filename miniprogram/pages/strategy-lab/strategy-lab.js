const api = require('../../utils/api');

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
    result: null,
    backtest: null,
  },

  async onLoad() {
    const res = await api.getTailParams();
    this.setData({
      params: res.params || this.data.params,
      defaults: res.defaults || this.data.params,
    });
    this.runSimulation(false);
  },

  async runBacktest() {
    wx.showLoading({ title: '60日逐日回测中...' });
    try {
      const report = await api.runBacktest(this.data.params);
      this.setData({ backtest: report });
    } finally {
      wx.hideLoading();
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

  async runSimulation(shouldSave = true) {
    const saveFlag = typeof shouldSave === 'boolean' ? shouldSave : true;
    const res = await api.simulateTailStrategy(this.data.params, saveFlag);
    const app = getApp();
    if (saveFlag && app) {
      app.setTailParams(this.data.params);
      wx.showToast({ title: `已保存！选出 ${res.stocks.length} 只`, icon: 'success' });
    }
    this.setData({ result: res });
  },

  resetDefaults() {
    if (!this.data.defaults) return;
    this.setData({ params: Object.assign({}, this.data.defaults) }, () => {
      this.runSimulation(true);
    });
  },

  goStock(e) {
    const code = e.currentTarget.dataset.code;
    wx.navigateTo({ url: `/pages/stock-detail/stock-detail?code=${code}` });
  },
});
