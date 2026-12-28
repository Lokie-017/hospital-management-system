import { api } from './api'
import type { TokenResponse, User } from '../types/auth'

export async function login(email: string, password: string): Promise<TokenResponse> {
  const response = await api.post<TokenResponse>('/auth/login', { email, password })
  return response.data
}

export async function register(
  email: string,
  fullName: string,
  password: string,
): Promise<TokenResponse> {
  const response = await api.post<TokenResponse>('/auth/register', {
    email,
    full_name: fullName,
    password,
  })
  return response.data
}

export async function getCurrentUser(): Promise<User> {
  const response = await api.get<User>('/auth/me')
  return response.data
}
