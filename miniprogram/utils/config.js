// 鲸鱼智投 - API 地址与运行模式配置
module.exports = {
  // === 方式 A（最推荐 · 免买服务器/免买域名/免配 HTTPS）：微信云托管内网直连 ===
  // 开通微信云托管并部署后端后，填入你的「环境 ID」和「服务名称」即可自动走 wx.cloud.callContainer：
  CLOUD_ENV: '',      // 例如：'prod-xxxxxxxx'（留空则走下方 API_BASE）
  CLOUD_SERVICE: 'jingyu-backend',

  // === 方式 B：自有服务器 / 本地开发直连 FastAPI 后端 ===
  // 本地联调保持 http://127.0.0.1:8000（微信开发者工具勾选「不校验合法域名」）
  // 自有服务器上线后替换为你的已备案 HTTPS 域名，例如 https://api.jingyuzhitou.com
  API_BASE: 'http://127.0.0.1:8000',

  // true: 优先请求真实后端 API，若后端未启动或网络不通则自动无感切换内置离线引擎
  ENABLE_OFFLINE_FALLBACK: true,
  REQUEST_TIMEOUT: 6000,
};
