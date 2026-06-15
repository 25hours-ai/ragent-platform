/**
 * MinerU PDF 预览 API 客户端
 */
import { authFetch } from '@/utils/auth'

const BASE = '/api/preview'

/**
 * 获取 MinerU 解析服务状态
 */
export async function getMineruStatus() {
  return authFetch(`${BASE}/status`)
}

/**
 * 使用 MinerU 解析 PDF 文件
 * @param {File} file - PDF 文件
 * @param {boolean} useMineru - 是否使用 MinerU (默认 true)
 */
export async function parsePdfPreview(file, useMineru = true) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/parse?use_mineru=${useMineru}`, {
    method: 'POST',
    body: formData
  })
}

/**
 * 对比原始解析 vs MinerU 解析
 * @param {File} file - PDF 文件
 */
export async function compareParsing(file) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/compare`, {
    method: 'POST',
    body: formData
  })
}

/**
 * 流式对比解析（SSE）
 * @param {File} file - PDF 文件
 * @returns {Promise<Response>} 原始 Response 对象，用于流式消费
 */
export async function compareParsingStream(file) {
  const formData = new FormData()
  formData.append('file', file)
  return authFetch(`${BASE}/compare-stream`, {
    method: 'POST',
    body: formData
  }, { rawResponse: true })
}

/**
 * 获取 PDF 文件统计信息
 * @param {string} filename - 文件名
 */
export async function getPdfStatistics(filename) {
  return authFetch(`${BASE}/statistics/${encodeURIComponent(filename)}`)
}

/**
 * 获取 Markdown 文件内容
 * @param {string} filename - 文件名
 */
export async function getMarkdownFile(filename) {
  const res = await authFetch(`${BASE}/markdown/${encodeURIComponent(filename)}`, {}, { rawResponse: true })
  // authFetch 返回 null 说明 token 刷新失败，用户已被踢出
  if (!res) throw new Error('Markdown 文件获取失败')
  if (!res.ok) {
    throw new Error('Markdown 文件不存在')
  }
  return res.text()
}
