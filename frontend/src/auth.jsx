import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import api from './api'

const AuthContext = createContext(null)
export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem('greentrack_user') || 'null') } catch { return null }
  })
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('greentrack_token')))
  useEffect(() => {
    if (!localStorage.getItem('greentrack_token')) { setLoading(false); return }
    api.get('/auth/me').then(({ data }) => { setUser(data); localStorage.setItem('greentrack_user', JSON.stringify(data)) })
      .catch(() => { localStorage.removeItem('greentrack_token'); localStorage.removeItem('greentrack_user'); setUser(null) })
      .finally(() => setLoading(false))
  }, [])
  const value = useMemo(() => ({ user, loading, async login(endpoint, values) {
    const { data } = await api.post(endpoint, values)
    localStorage.setItem('greentrack_token', data.access_token)
    localStorage.setItem('greentrack_user', JSON.stringify(data.user)); setUser(data.user)
    return data.user
  }, async register(values) {
    const { data } = await api.post('/auth/register', values)
    return data.user
  }, async logout() { try { await api.post('/auth/logout') } catch (_) {} localStorage.removeItem('greentrack_token'); localStorage.removeItem('greentrack_user'); setUser(null) } }), [user, loading])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
export const useAuth = () => useContext(AuthContext)
