import { createContext, useCallback, useEffect, useState } from 'react'
import { authService } from '../services/authService'

export const AuthContext = createContext(null)

const TOKEN_KEY = 'hyundai_ai_token'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem(TOKEN_KEY)))

  const persistSession = useCallback((authResponse) => {
    localStorage.setItem(TOKEN_KEY, authResponse.access_token)
    setToken(authResponse.access_token)
    setUser(authResponse.user)
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const currentToken = localStorage.getItem(TOKEN_KEY)
    if (!currentToken) {
      setLoading(false)
      return null
    }
    try {
      const profile = await authService.getMe()
      setUser(profile)
      return profile
    } catch {
      logout()
      return null
    } finally {
      setLoading(false)
    }
  }, [logout])

  useEffect(() => {
    if (token && !user) {
      refreshUser()
    } else {
      setLoading(false)
    }
  }, [token, user, refreshUser])

  const login = async (credentials) => {
    const response = await authService.login(credentials)
    persistSession(response)
    return response
  }

  const register = async (payload) => {
    const response = await authService.register(payload)
    persistSession(response)
    return response
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
        refreshUser,
        setUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}
