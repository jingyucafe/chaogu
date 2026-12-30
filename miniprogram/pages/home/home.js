const api = require('../../utils/api');
const { haptic } = require('../../utils/bezier-easing');

Page({
  data: {
    brandChars: ['鲸', '鱼', '看', '盘', '笔', '记'],
    dataSource: 'local_engine',
    tradingSessionLabel: '',
    tail: { win_rate: 83.33, max_gain: 3.23 },
    early: { win_rate: 100.0, max_gain: 5.42 },
    newsChannels: [
      { key: '7x24', label: '盘面备忘' },
      { key: '财经', label: '宏观' },
      { key: '公司', label: '公司公告' },
      { key: '基金', label: '行业观察' },
    ],
    activeChannel: '7x24',
    activeChannelIndex: 0,
    newsSwitching: false,
    newsList: [],
    displayedNews: [],
    newsExpanded: false,
  },

  onShow() {
    this.loadHome(false);
  },

  onPullDownRefresh() {
    haptic('light');
    this.loadHome(true).finally(() => wx.stopPullDownRefresh());
  },

  async loadHome(forceRefresh = false) {
    try {
      const res = await api.getHome(forceRefresh);
      const tail = (res.quant_summary && res.quant_summary.tail) || this.data.tail;
      const early = (res.quant_summary && res.quant_summary.early) || this.data.early;
      this.setData({
        tail,
        early,
        dataSource: res.data_source || 'local_engine',
        tradingSessionLabel: (res.trading_session && res.trading_session.label) || '',
      });
      this.loadNews(this.data.activeChannel, forceRefresh);
    } catch (e) {
      // 忽略异常
    }
  },

  async loadNews(channel, forceRefresh = false) {
    const res = await api.getNews(channel, forceRefresh);
    const all = res.items || [];
    this.setData({
      newsList: all,
      newsExpanded: false,
      displayedNews: all.slice(0, 8),
      newsSwitching: false,
    });
  },

  toggleNewsExpand() {
    haptic('light');
    const next = !this.data.newsExpanded;
    this.setData({
      newsExpanded: next,
      displayedNews: next ? this.data.newsList : this.data.newsList.slice(0, 8),
    });
  },

  switchNewsChannel(e) {
    const channel = e.currentTarget.dataset.channel;
    const index = Number(e.currentTarget.dataset.index || 0);
    if (channel === this.data.activeChannel) return;
    haptic('light');
    this.setData({
      activeChannel: channel,
      activeChannelIndex: index,
      newsSwitching: true,
    });
    this.loadNews(channel);
  },

  goSearch() {
    wx.navigateTo({ url: '/pages/search/search' });
  },

  goResearch(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/research-list/research-list?key=${key}` });
  },

  goStrategy(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/strategy-detail/strategy-detail?key=${key}` });
  },

  switchQuantTab() {
    wx.switchTab({ url: '/pages/quant/quant' });
  },

  goIndicator(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/indicator/indicator?key=${key}` });
  },

  goLab() {
    wx.navigateTo({ url: '/pages/strategy-lab/strategy-lab' });
  },
});
