/**
 * 全局认证工具 —— 统一 Token 管理、401 拦截、自动刷新
 *
 * 使用方式：
 *   import { authFetch, logout } from '@/utils/auth'
 *   const res = await authFetch('/api/some-endpoint', { method: 'POST', ... })
 */

// ─── Token 存取 ──────────────────────────────────────────────

const ACCESS_TOKEN_KEY = 'access_token'
const REFRESH_TOKEN_KEY = 'refresh_token'

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setTokens(access, refresh) {
  localStorage.setItem(ACCESS_TOKEN_KEY, access)
  localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

export function isLoggedIn() {
  return !!getAccessToken()
}

// ─── 登出 ────────────────────────────────────────────────────

const SESSION_EXPIRED_KEY = 'session_expired'

export function logout() {
  clearTokens()
  // 使用 window.location 确保即使 router 未就绪也能跳转
  window.location.href = '/'
}

/**
 * 会话过期时强制踢出：清除 token、标记过期、跳转登录页
 */
function forceLogoutOnExpiry() {
  clearTokens()
  sessionStorage.setItem(SESSION_EXPIRED_KEY, '1')
  window.location.href = '/?expired=1'
}

// ─── Token 刷新（带互斥锁） ──────────────────────────────────

let refreshPromise = null

async function refreshAccessToken() {
  // 如果已有正在进行的刷新请求，复用同一个 Promise
  if (refreshPromise) return refreshPromise

  const refreshToken = getRefreshToken()
  if (!refreshToken) {
    // 没有 refresh token，无法续期，强制踢出
    forceLogoutOnExpiry()
    throw new Error('No refresh token available')
  }

  refreshPromise = (async () => {
    try {
      const response = await fetch('/api/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken })
      })

      if (!response.ok) {
        // 刷新失败，清除 token、标记过期、跳转登录页
        forceLogoutOnExpiry()
        throw new Error('Refresh token expired')
      }

      const data = await response.json()
      setTokens(data.access_token, data.refresh_token)
      return data.access_token
    } finally {
      refreshPromise = null
    }
  })()

  return refreshPromise
}

// ─── 全局 fetch 拦截器 ────────────────────────────────────────

/**
 * 带 Token 和 401 自动刷新的 fetch 封装
 *
 * 行为：
 * 1. 自动附加 Authorization 头（如有 access_token）
 * 2. 遇到 401 → 尝试 refresh → 成功后自动重发原请求
 * 3. refresh 也失败 → 清 token、跳转登录页
 *
 * @param {string} url - 请求 URL
 * @param {RequestInit} [options] - fetch 参数
 * @param {object} [hooks] - 钩子
 * @param {boolean} [hooks.skipAuth] - 跳过附加 Token（如登录请求本身）
 * @param {boolean} [hooks.rawResponse] - 返回原始 Response 而不自动解析
 * @returns {Promise<any|Response>} 默认返回 parsed JSON，rawResponse 时返回 Response
 */
export async function authFetch(url, options = {}, { skipAuth = false, rawResponse = false } = {}) {
  // 构造请求头
  const headers = { ...(options.headers || {}) }

  if (!skipAuth) {
    const token = getAccessToken()
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }
  }

  // 如果没有显式设置 Content-Type 且 body 不是 FormData，默认 JSON
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }

  const fetchOptions = { ...options, headers }

  let response = await fetch(url, fetchOptions)

  // ── 401 处理：尝试刷新 Token ──
  if (response.status === 401 && !skipAuth) {
    try {
      const newToken = await refreshAccessToken()
      // 用新 Token 重发原请求
      headers['Authorization'] = `Bearer ${newToken}`
      const retryOptions = { ...options, headers }
      response = await fetch(url, retryOptions)
    } catch {
      // 刷新失败，forceLogoutOnExpiry() 内部已清理 token 并跳转登录页
      // 返回 null 阻止调用方展示错误信息（用户正在被踢出）
      return null
    }
  }

  if (rawResponse) {
    return response
  }

  // 解析响应
  if (response.status === 204) return null

  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('text/event-stream')) {
    return response
  }

  if (contentType.includes('application/json')) {
    const data = await response.json()
    if (!response.ok) {
      const detail = data.detail || data.message || response.statusText
      throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
    }
    return data
  }

  // 其他 content-type 直接返回 text
  if (!response.ok) {
    throw new Error(response.statusText || `HTTP ${response.status}`)
  }
  return response.text()
}
