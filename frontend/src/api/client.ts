import axios from 'axios'
import { reportApiError } from '../support/feedbackNotifier'

const api = axios.create({
  baseURL: 'http://127.0.0.1:8765/api',
  timeout: 300000,
})

// 响应拦截器：统一错误上报与通知
api.interceptors.response.use(
  (res) => res,
  (err) => {
    // axios 在请求配置中可携带 silentGlobalFeedback 跳过全局通知
    const silent = err.config?.silentGlobalFeedback === true
    reportApiError(err, {
      silent,
      method: err.config?.method,
      url: err.config?.url,
    })
    return Promise.reject(err)
  },
)

export default api
