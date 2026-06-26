import axios from 'axios'

// 创建 Axios 实例
const apiClient = axios.create({
  baseURL: '/api',  // 使用 Vite proxy 代理到 FastAPI 后端
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 响应拦截器:统一错误处理
apiClient.interceptors.response.use(
  (response) => response.data as any,
  error => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export default apiClient