// 鲸鱼智投 - API 地址与运行模式配置
module.exports = {
  // 本地开发连 FastAPI 后端（微信开发者工具里请勾选「不校验合法域名」）
  // 上线部署后替换为你的 HTTPS 域名，例如 https://api.jingyuzhitou.com
  API_BASE: 'http://127.0.0.1:8000',

  // true: 优先请求真实后端 API，若后端未启动或网络不通则自动无感切换内置离线引擎
  ENABLE_OFFLINE_FALLBACK: true,
  REQUEST_TIMEOUT: 3500,
};
