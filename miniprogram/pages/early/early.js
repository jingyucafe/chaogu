const api = require('../../utils/api');

Page({
  data: {
    showcase: [
      { rank: 1, masked_code: '300XXX', selected_date: '12-02', next_day_high: 25.51 },
      { rank: 2, masked_code: '002XXX', selected_date: '12-21', next_day_high: 23.57 },
      { rank: 3, masked_code: '002XXX', selected_date: '11-27', next_day_high: 22.24 },
    ],
  },

  async onShow() {
    const res = await api.getStrategyDetail('early');
    if (res && res.history_showcase) {
      this.setData({ showcase: res.history_showcase });
    }
  },

  goDetail() {
    wx.navigateTo({ url: '/pages/strategy-detail/strategy-detail?key=early' });
  },
});
