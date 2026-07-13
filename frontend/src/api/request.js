import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const request = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
request.interceptors.request.use(
  config => {
    const userId = sessionStorage.getItem('userId')
    if (userId) {
      config.headers['X-User-Id'] = userId
    }
    
    // 如果是FormData，移除Content-Type让浏览器自动设置（包含boundary）
    if (config.data instanceof FormData) {
      delete config.headers['Content-Type']
    }
    
    return config
  },
  error => Promise.reject(error)
)

// 响应拦截器
request.interceptors.response.use(
  response => response.data,
  error => {
    if (error.response) {
      const { status, data } = error.response
      const config = error.config || {}

      // 401: 未登录/登录过期
      if (status === 401) {
        const userId = sessionStorage.getItem('userId')
        if (userId) {
          sessionStorage.clear()
          ElMessage.warning('登录已过期，请重新登录')
          router.push('/login')
        }
        return Promise.reject(error)
      }

      // 静默处理非关键API的错误（这些API失败不影响核心功能）
      const silentPaths = ['/detect/models', '/dashboard', '/userinfo', '/ai-config/status', '/ai-config/models', '/conversation/list']
      const isSilent = silentPaths.some(p => config.url?.includes(p))
      if (isSilent) {
        return Promise.reject(error)
      }

      // 其他错误
      const msg = data?.message || data?.detail || `请求失败 (${status})`
      ElMessage.error(msg)
    } else if (error.request) {
      // 网络错误 - 静默处理
      return Promise.reject(error)
    }
    return Promise.reject(error)
  }
)

export default request