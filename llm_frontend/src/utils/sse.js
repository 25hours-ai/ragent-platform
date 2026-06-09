/**
 * 解析 SSE 缓冲（与后端 format_sse_response / format_sse_error 一致）
 * @returns {string} 未处理完的残余缓冲
 */
export function feedSseBuffer(buffer, onEvent) {
  const parts = buffer.split('\n\n')
  const remainder = parts.pop() ?? ''

  for (const block of parts) {
    const line = block.trim()
    if (!line) continue

    let payload = line
    if (line.startsWith('data: ')) {
      payload = line.slice(6).trim()
    }

    if (!payload) continue

    try {
      const data = JSON.parse(payload)
      // 支持带 type 字段的自定义事件（如 PDF 对比流式解析）
      if (data.type) {
        onEvent({ type: data.type, data })
      } else if (data.error != null && data.error !== '') {
        onEvent({ type: 'error', value: String(data.error) })
      } else if (data.response != null && data.response !== '') {
        onEvent({ type: 'response', value: String(data.response) })
      }
    } catch {
      onEvent({ type: 'response', value: payload })
    }
  }

  return remainder
}

/**
 * 消费 fetch 返回的 text/event-stream 响应体
 * @param {Response} response
 * @param {{ onDelta: (text: string) => void, onError: (msg: string) => void, onEvent: (evt: object) => void }} handlers
 * @returns {Promise<{ error?: string }>}
 */
export async function consumeSseResponse(response, { onDelta, onError, onEvent }) {
  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let fatalError = null

  const handleEvent = (evt) => {
    // 自定义事件（带 type 字段）优先分发到 onEvent
    if (evt.type && evt.data && !['response', 'error'].includes(evt.type)) {
      onEvent?.(evt)
      return
    }
    if (evt.type === 'error') {
      fatalError = evt.value
      onError?.(evt.value)
    } else if (evt.type === 'response') {
      onDelta?.(evt.value)
    }
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      buffer = feedSseBuffer(buffer, handleEvent)
    }
    if (buffer.trim()) {
      feedSseBuffer(`${buffer}\n\n`, handleEvent)
    }
  } finally {
    try {
      reader.releaseLock()
    } catch {
      /* ignore */
    }
  }

  return fatalError ? { error: fatalError } : {}
}
