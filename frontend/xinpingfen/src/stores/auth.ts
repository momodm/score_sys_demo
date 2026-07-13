import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { getMeApi, loginApi, logoutApi, type UserInfo } from '@/api/auth'
import { STORAGE_KEYS } from '@/api/config'

export interface User {
  id: number
  username: string
  name: string
  role: 'expert' | 'exporter'
  roleCode?: string
}

function normalizeUser(user: UserInfo): User {
  const roleCode = user.roleCode?.toUpperCase()
  const role = user.role === 'exporter' || roleCode === 'ADMIN' ? 'exporter' : 'expert'
  return {
    id: user.id,
    username: user.username || user.account,
    name: user.name,
    role,
    roleCode: user.roleCode,
  }
}

function saveSession(accessToken: string, refreshToken: string, nextUser: User) {
  localStorage.setItem(STORAGE_KEYS.TOKEN, accessToken)
  localStorage.setItem(STORAGE_KEYS.REFRESH_TOKEN, refreshToken)
  localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(nextUser))
}

function clearSession() {
  localStorage.removeItem(STORAGE_KEYS.TOKEN)
  localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN)
  localStorage.removeItem(STORAGE_KEYS.USER)
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)

  const isLoggedIn = computed(() => user.value !== null && !!localStorage.getItem(STORAGE_KEYS.TOKEN))
  const isExpert = computed(() => user.value?.role === 'expert')
  const isExporter = computed(() => user.value?.role === 'exporter')
  const userName = computed(() => user.value?.name ?? '')

  async function login(username: string, password: string): Promise<boolean> {
    const result = await loginApi({ username, password })
    const nextUser = normalizeUser(result.user)
    user.value = nextUser
    saveSession(result.accessToken, result.refreshToken, nextUser)
    return true
  }

  async function refreshMe() {
    const token = localStorage.getItem(STORAGE_KEYS.TOKEN)
    if (!token) return
    const result = await getMeApi()
    const nextUser = normalizeUser(result.user)
    user.value = nextUser
    localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(nextUser))
  }

  async function logout() {
    try {
      if (localStorage.getItem(STORAGE_KEYS.TOKEN)) {
        await logoutApi()
      }
    } finally {
      user.value = null
      clearSession()
    }
  }

  function restore() {
    const raw = localStorage.getItem(STORAGE_KEYS.USER)
    const token = localStorage.getItem(STORAGE_KEYS.TOKEN)
    if (!raw || !token) {
      clearSession()
      return
    }
    try {
      const parsed = JSON.parse(raw) as User
      if (parsed?.username && parsed?.name && parsed?.role) {
        user.value = parsed
      } else {
        clearSession()
      }
    } catch {
      clearSession()
    }
  }

  return { user, isLoggedIn, isExpert, isExporter, userName, login, logout, restore, refreshMe }
})
