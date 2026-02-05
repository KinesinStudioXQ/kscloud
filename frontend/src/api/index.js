import axios from 'axios'

// ============ 基础服务 (端口 8001) ============
const baseApi = axios.create({
  baseURL: 'http://localhost:8001',
  timeout: 60000
})

// 基础服务响应拦截器
baseApi.interceptors.response.use(
  response => response.data,
  error => {
    console.error('Base API Error:', error)
    return Promise.reject(error)
  }
)

// ============ 绘图服务 (端口 8002) ============
const plotApi = axios.create({
  baseURL: 'http://localhost:8002',
  timeout: 120000  // 绘图可能需要更长时间
})

// 绘图服务响应拦截器
plotApi.interceptors.response.use(
  response => response.data,
  error => {
    console.error('Plot API Error:', error)
    return Promise.reject(error)
  }
)

// ============ Base Service APIs ============

export const createSession = () => baseApi.post('/api/session')

export const deleteSession = (sessionId) => baseApi.delete(`/api/session/${sessionId}`)

export const getSessionList = () => baseApi.get('/api/sessions')

export const uploadFile = (sessionId, file, onProgress) => {
  const formData = new FormData()
  formData.append('file', file)
  return baseApi.post(`/api/upload/${sessionId}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
  })
}

export const getDataInfo = (sessionId) => baseApi.get(`/api/data/${sessionId}`)

// ============ Plot Service APIs ============

export const createPlot = (sessionId, params) => {
  return plotApi.post(`/api/plot/${sessionId}`, {
    basis: params.basis,
    color: params.color,
    continuous_color: params.continuousColor,
    size: params.size,
    alpha: params.alpha,
    palette: params.palette,
    cmap: params.cmap,
    width: params.width,
    height: params.height,
    dpi: params.dpi,
    frameon: params.frameon
  })
}

export const getDownloadUrl = (sessionId, type = 'pdf') => {
  return `http://localhost:8002/api/download/${sessionId}/${type}`
}

// Base64 转 Blob
export const base64ToBlob = (base64, mimeType = 'application/pdf') => {
  const byteCharacters = atob(base64)
  const byteNumbers = new Array(byteCharacters.length)
  for (let i = 0; i < byteCharacters.length; i++) {
    byteNumbers[i] = byteCharacters.charCodeAt(i)
  }
  const byteArray = new Uint8Array(byteNumbers)
  return new Blob([byteArray], { type: mimeType })
}

export default {
  // Base Service
  createSession,
  deleteSession,
  getSessionList,
  uploadFile,
  getDataInfo,
  // Plot Service
  createPlot,
  getDownloadUrl,
  base64ToBlob
}
