import { createContext, useContext, useState, useEffect } from 'react'
import { authApi } from '../lib/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const savedToken = localStorage.getItem('qbf_token')
    const savedUser = localStorage.getItem('qbf_user')
    if (savedToken && savedUser) {
      setToken(savedToken)
      try { setUser(JSON.parse(savedUser)) } catch {}
    }
    setIsLoading(false)
  }, [])

  const login = async (username, password) => {
    const res = await authApi.login({ username, password })
    const { access_token, user: u } = res.data
    localStorage.setItem('qbf_token', access_token)
    localStorage.setItem('qbf_user', JSON.stringify(u))
    setToken(access_token)
    setUser(u)
  }

  const register = async (data) => {
    const res = await authApi.register(data)
    const { access_token, user: u } = res.data
    localStorage.setItem('qbf_token', access_token)
    localStorage.setItem('qbf_user', JSON.stringify(u))
    setToken(access_token)
    setUser(u)
  }

  const logout = () => {
    localStorage.removeItem('qbf_token')
    localStorage.removeItem('qbf_user')
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, token, login, register, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be inside AuthProvider')
  return ctx
}
