import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { getCurrentUser, login, register } from '../services/authService'
import type { User, UserRole } from '../types/auth'

interface AuthContextValue {
  user: User | null
  loading: boolean
  signIn: (email: string, password: string) => Promise<UserRole>
  signUp: (email: string, fullName: string, password: string) => Promise<UserRole>
  signOut: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('hms_access_token')
    if (!token) {
      setLoading(false)
      return
    }
    getCurrentUser()
      .then(setUser)
      .catch(() => {
        localStorage.removeItem('hms_access_token')
        localStorage.removeItem('hms_refresh_token')
      })
      .finally(() => setLoading(false))
  }, [])

  async function storeSession(accessToken: string, refreshToken: string) {
    localStorage.setItem('hms_access_token', accessToken)
    localStorage.setItem('hms_refresh_token', refreshToken)
    const currentUser = await getCurrentUser()
    setUser(currentUser)
    return currentUser.role
  }

  async function signIn(email: string, password: string) {
    const tokens = await login(email, password)
    return storeSession(tokens.access_token, tokens.refresh_token)
  }

  async function signUp(email: string, fullName: string, password: string) {
    const tokens = await register(email, fullName, password)
    return storeSession(tokens.access_token, tokens.refresh_token)
  }

  function signOut() {
    localStorage.removeItem('hms_access_token')
    localStorage.removeItem('hms_refresh_token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, signIn, signUp, signOut }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
