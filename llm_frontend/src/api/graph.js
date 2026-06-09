import { authFetch } from '@/utils/auth'

const BASE = '/api/graph'

// ---- 查询 ----

export async function getGraphStats() {
  return authFetch(`${BASE}/stats`)
}

export async function listCompanies(keyword = '', limit = 50, offset = 0) {
  const params = new URLSearchParams({ limit, offset })
  if (keyword) params.set('keyword', keyword)
  return authFetch(`${BASE}/companies?${params}`)
}

export async function getCompanyDetail(name) {
  return authFetch(`${BASE}/company/${encodeURIComponent(name)}`)
}

export async function listEntitiesByType(label, limit = 50, offset = 0) {
  return authFetch(`${BASE}/entities/${label}?limit=${limit}&offset=${offset}`)
}

// ---- 抽取（⚠️ 消耗 LLM Token） ----

export async function extractFromText(text) {
  const params = new URLSearchParams({ text })
  return authFetch(`${BASE}/extract?${params}`, {
    method: 'POST'
  })
}

export async function extractFromFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/extract-file`, {
    method: 'POST',
    body: formData
  })
}

// ---- 删除 ----

export async function deleteCompany(name) {
  return authFetch(`${BASE}/company/${encodeURIComponent(name)}`, {
    method: 'DELETE'
  })
}
