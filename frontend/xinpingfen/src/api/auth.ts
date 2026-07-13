/* ═══════════════════════════════════════
   认证模块 API 函数
   每个函数负责一个后端接口的调用
   ═══════════════════════════════════════ */

import request from '@/utils/request'
import { AUTH } from './endpoints'
import { unwrap } from './http'

/* ── 类型定义 ── */

/** 登录请求参数 */
export interface LoginParams {
  username?: string
  account?: string
  password: string
}

/** 用户信息（后端返回） */
export interface UserInfo {
  id: number
  name: string
  account: string
  username: string
  role: string
  roleCode?: string
}

/** 登录成功返回值 */
export interface LoginResult {
  accessToken: string
  refreshToken: string
  tokenType: string
  expiresIn: number
  user: UserInfo
}

/* ── API 函数 ── */

/**
 * 登录
 * POST /auth/login
 *
 * 调用:
 *   const res = await loginApi({ username: 'admin', password: 'admin123' })
 *   // res.data.accessToken → JWT token
 */
export function loginApi(params: LoginParams) {
  return unwrap<LoginResult>(request.post(AUTH.LOGIN, params))
}

/**
 * 获取当前用户信息
 * GET /auth/me
 */
export function getMeApi() {
  return unwrap<{ user: UserInfo }>(request.get(AUTH.ME))
}

/**
 * 退出登录
 * POST /auth/logout
 */
export function logoutApi() {
  return unwrap<{ loggedOutAt: string }>(request.post(AUTH.LOGOUT))
}
