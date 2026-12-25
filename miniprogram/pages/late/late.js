const api = require('../../utils/api');

Page({
  data: {
    showcase: [
      { rank: 1, masked_code: '301XXX', selected_date: '11-23', next_day_high: 11.43 },
      { rank: 2, masked_code: '600XXX', selected_date: '12-10', next_day_high: 10.05 },
      { rank: 3, masked_code: '603XXX', selected_date: '11-13', next_day_high: 10.02 },
    ],
  },

  async onShow() {
    const res = await api.getStrategyDetail('tail');
    if (res && res.history_showcase) {
      this.setData({ showcase: res.history_showcase });
    }
  },

  goDetail() {
    wx.navigateTo({ url: '/pages/strategy-detail/strategy-detail?key=tail' });
  },

  goLab() {
    wx.navigateTo({ url: '/pages/strategy-lab/strategy-lab' });
  },
});
