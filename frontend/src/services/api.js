import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Attach access token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post(
            `${original.baseURL}/auth/refresh`,
            { refresh_token: refresh }
          )
          localStorage.setItem('access_token', data.access_token)
          original.headers.Authorization = `Bearer ${data.access_token}`
          return api(original)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

// ── Auth ──────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  logout: (refresh_token) => api.post('/auth/logout', { refresh_token }),
  me: () => api.get('/auth/me'),
}

// ── Face ──────────────────────────────────────────────────
export const faceAPI = {
  enroll: (images) => api.post('/faces/enroll', { images }),
  verify: (image, user_id) => api.post('/faces/verify', { image, user_id }),
  status: () => api.get('/faces/status'),
  deleteTemplate: () => api.delete('/faces/template'),
}

// ── History ───────────────────────────────────────────────
export const historyAPI = {
  getHistory: (page = 1, limit = 20) =>
    api.get('/history', { params: { page, limit } }),
}

// ── Admin ─────────────────────────────────────────────────
export const adminAPI = {
  getUsers: (page = 1) => api.get('/admin/users', { params: { page } }),
  suspendUser: (id) => api.put(`/admin/users/${id}/suspend`),
  activateUser: (id) => api.put(`/admin/users/${id}/activate`),
  getStats: () => api.get('/admin/stats'),
  getAuditLog: (page = 1) => api.get('/admin/audit-log', { params: { page } }),
}

export default api