import axios from 'axios'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api', timeout: 15000 })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('greentrack_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
export const messageFromError = (error) => {
  const detail = error?.response?.data?.detail
  if (Array.isArray(detail)) return detail.map((item) => item?.msg || 'Invalid input').join(' ')
  if (typeof detail === 'string') return detail
  return error?.message || 'Something went wrong. Please try again.'
}
export default api
