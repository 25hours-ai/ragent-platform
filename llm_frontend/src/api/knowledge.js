import { authFetch } from '@/utils/auth'

const BASE = '/api/knowledge'

export async function listDocuments(page = 1, pageSize = 50) {
  return authFetch(`${BASE}/list?page=${page}&page_size=${pageSize}`)
}

export async function searchDocuments(keyword) {
  return authFetch(`${BASE}/search?keyword=${encodeURIComponent(keyword)}`)
}

export async function uploadDocument(file) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/upload`, {
    method: 'POST',
    body: formData
  })
}

export async function deleteDocument(filename) {
  return authFetch(`${BASE}/${encodeURIComponent(filename)}`, {
    method: 'DELETE'
  })
}

export async function updateDocument(filename, file) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/${encodeURIComponent(filename)}`, {
    method: 'PUT',
    body: formData
  })
}
