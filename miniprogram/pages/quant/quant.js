const api = require('../../utils/api');

Page({
  data: {
    strategies: [],
  },

  onShow() {
    this.loadData();
  },

  async loadData() {
    const res = await api.getStrategies();
    this.setData({ strategies: res.strategies || [] });
  },

  goStrategy(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/strategy-detail/strategy-detail?key=${key}` });
  },

  goLab() {
    wx.navigateTo({ url: '/pages/strategy-lab/strategy-lab' });
  },
});
