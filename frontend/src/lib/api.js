// src/lib/api.js
// Explanation:
// - Creates a preconfigured Axios instance that always sends cookies (withCredentials: true)
//   so HttpOnly tokens are included automatically. Base URL points to FastAPI backend.
// - Response interceptor: on 401, it automatically attempts to refresh the access token by
//   calling /refresh-token and retries the original request once.
// - This pattern centralizes auth handling and keeps components clean.

import axios from 'axios'

const api = axios.create({
  baseURL: 'http://localhost:8000',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json'
  }
})

let isRefreshing = false
let pendingQueue = []

function processQueue(error, token) {
  pendingQueue.forEach(({ resolve, reject }) => {
    if (error) reject(error)
    else resolve(token)
  })
  pendingQueue = []
}

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response && error.response.status === 401 && !original._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push({ resolve, reject })
        }).then(() => api(original))
      }

      original._retry = true
      isRefreshing = true
      try {
        await api.post('/refresh-token')
        processQueue(null, null)
        return api(original)
      } catch (err) {
        processQueue(err, null)
        // if refresh fails, redirect to login if on protected page
        if (typeof window !== 'undefined') {
          if (window.location.pathname !== '/login') {
            window.location.href = '/login'
          }
        }
        return Promise.reject(err)
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(error)
  }
)

export default api
