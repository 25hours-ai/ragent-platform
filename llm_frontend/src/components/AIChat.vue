<template>
  <div class="chat-page">
    <Header />
    <main class="main-container">
      <div class="content-wrapper">
        <!-- Left Sidebar -->
        <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
          <div class="sidebar-toggle" @click="sidebarCollapsed = !sidebarCollapsed">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline v-if="sidebarCollapsed" points="9 18 15 12 9 6"></polyline>
              <polyline v-else points="15 18 9 12 15 6"></polyline>
            </svg>
          </div>

          <div class="sidebar-section">
            <button class="add-conversation-btn" @click="createNewConversation">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <line x1="12" y1="5" x2="12" y2="19"></line>
                <line x1="5" y1="12" x2="19" y2="12"></line>
              </svg>
              <span>新对话</span>
            </button>
          </div>

          <div class="sidebar-section conversations-section">
            <div class="sidebar-label">历史对话</div>
            <div class="chat-history">
              <a
                v-for="conversation in conversations"
                :key="conversation.id"
                class="history-item"
                :class="{ active: currentConversationId === conversation.id }"
                @click="selectConversation(conversation)"
              >
                <div class="history-icon">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                  </svg>
                </div>
                <div class="history-content">
                  <div class="history-title">{{ conversation.title || '新对话' }}</div>
                  <div class="history-preview">{{ getLastMessagePreview(conversation) }}</div>
                </div>
                <div class="history-actions" @click.stop>
                  <button class="icon-btn" @click.stop="editConversationName(conversation)" title="重命名">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                    </svg>
                  </button>
                  <button class="icon-btn icon-btn--danger" @click.stop="deleteConversation(conversation)" title="删除">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <polyline points="3 6 5 6 21 6"></polyline>
                      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                    </svg>
                  </button>
                </div>
              </a>
            </div>
          </div>
        </aside>

        <!-- Chat Area -->
        <section class="chat-area">
          <div class="chat-header">
            <div class="chat-title">
              <div class="title-icon">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                  <path d="M2 17l10 5 10-5"></path>
                  <path d="M2 12l10 5 10-5"></path>
                </svg>
              </div>
              <h2>{{ currentConversationName || '智能问答' }}</h2>
            </div>
            <div class="chat-controls">
              <button class="control-btn" @click="clearCurrentConversation" title="清空对话">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="3 6 5 6 21 6"></polyline>
                  <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
                <span>清空</span>
              </button>
            </div>
          </div>

          <div class="chat-messages" ref="chatContainer">
            <!-- Welcome Screen -->
            <div v-if="messages.length === 0" class="welcome-screen">
              <div class="welcome-icon">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="color: var(--accent-primary)">
                  <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                  <path d="M2 17l10 5 10-5"></path>
                  <path d="M2 12l10 5 10-5"></path>
                </svg>
              </div>
              <h3 class="welcome-title">你好，有什么可以帮你的？</h3>
              <p class="welcome-subtitle">我是你的金融智能助手，试试以下问题：</p>
              <div class="suggestion-grid">
                <button class="suggestion-card" @click="quickSend('分析一下贵州茅台的最新年报关键指标')">
                  <span class="suggestion-icon">📊</span>
                  <span class="suggestion-text">分析贵州茅台年报关键指标</span>
                </button>
                <button class="suggestion-card" @click="quickSend('对比宁德时代和比亚迪的营收增长趋势')">
                  <span class="suggestion-icon">📈</span>
                  <span class="suggestion-text">对比宁德时代与比亚迪营收</span>
                </button>
                <button class="suggestion-card" @click="quickSend('某公司前五大客户集中度风险如何？')">
                  <span class="suggestion-icon">🔍</span>
                  <span class="suggestion-text">客户集中度风险分析</span>
                </button>
                <button class="suggestion-card" @click="quickSend('解释一下什么是关联交易及其风险')">
                  <span class="suggestion-icon">💡</span>
                  <span class="suggestion-text">关联交易概念与风险</span>
                </button>
              </div>
            </div>

            <!-- Message List -->
            <div
              v-for="(message, index) in messages"
              :key="message.id || index"
              :class="['message', message.role === 'user' ? 'sent' : 'received']"
            >
              <div v-if="message.role === 'assistant'" class="avatar ai-avatar">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                  <path d="M2 17l10 5 10-5"></path>
                  <path d="M2 12l10 5 10-5"></path>
                </svg>
              </div>
              <div class="message-content">
                <div
                  v-if="message.role === 'assistant' && message.content"
                  class="message-text markdown-body"
                  v-html="renderMarkdown(message.content)"
                ></div>
                <div v-else-if="message.role === 'assistant' && isStreaming && processingStatus" class="processing-status">
                  <span class="processing-dot"></span>
                  <span class="processing-text">{{ processingStatus }}</span>
                </div>
                <div v-else class="message-text">{{ message.content }}</div>
                <!-- 召回来源面板 -->
                <div v-if="message.role === 'assistant' && message.sources && message.sources.length > 0" class="sources-panel">
                  <div class="sources-header" @click="message.sourcesExpanded = !message.sourcesExpanded">
                    <span class="sources-toggle-icon">{{ message.sourcesExpanded !== false ? '▾' : '▸' }}</span>
                    <span class="sources-label">参考来源</span>
                    <span class="sources-badge">{{ message.retrievalStrategy ? message.retrievalStrategy.toUpperCase() : 'RAG' }}</span>
                    <span class="sources-count">共 {{ message.sources.length }} 条</span>
                  </div>
                  <div v-if="message.sourcesExpanded !== false" class="sources-list">
                    <div v-for="(source, i) in message.sources" :key="i" class="source-item">
                      <div class="source-main">
                        <span class="source-index">#{{ i + 1 }}</span>
                        <span class="source-filename" :title="source.file_name">{{ source.file_name || '未知文档' }}</span>
                        <span v-if="source.chapter" class="source-tag">{{ source.chapter }}</span>
                      </div>
                      <div class="source-meta">
                        <span v-if="source.score != null && source.score > 0" class="source-score">相关度 {{ source.score.toFixed(2) }}</span>
                      </div>
                      <div v-if="source.content_preview" class="source-preview">{{ truncateText(source.content_preview, 200) }}</div>
                    </div>
                  </div>
                </div>
                <div class="message-time data-value">{{ formatTime(message.created_at) }}</div>
              </div>
              <div v-if="message.role === 'user'" class="avatar user-avatar">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                  <circle cx="12" cy="7" r="4"></circle>
                </svg>
              </div>
            </div>


          </div>

          <!-- Input Area -->
          <div class="chat-input-area">
            <div class="input-container">
              <textarea
                class="message-input"
                placeholder="输入你的问题..."
                rows="1"
                v-model="newMessage"
                @keydown.enter.exact.prevent="sendMessage"
                @keydown.enter.shift.exact.prevent="newLine"
                @input="autoResize"
                ref="inputRef"
              ></textarea>
              <button
                class="send-btn"
                :class="{ active: newMessage.trim() }"
                @click="sendMessage"
                :disabled="!newMessage.trim() || isStreaming"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <line x1="22" y1="2" x2="11" y2="13"></line>
                  <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                </svg>
              </button>
            </div>
            <div class="input-footer">
              <span class="hint">Enter 发送 / Shift+Enter 换行</span>
              <span class="powered-by">Powered by RAGent</span>
            </div>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>

<script>
import Header from './Header.vue'
import { consumeSseResponse } from '@/utils/sse'
import { authFetch, isLoggedIn } from '@/utils/auth'
import { marked } from 'marked'

marked.setOptions({ breaks: true, gfm: true })

export default {
  name: 'AIChat',
  components: { Header },
  data() {
    return {
      conversations: [],
      currentConversationId: 'temp-' + Date.now(),
      currentConversationName: '',
      messages: [],
      newMessage: '',
      userId: null,
      isCreatingConversation: false,
      isStreaming: false,
      processingStatus: '',      // v2.4: 当前处理阶段提示文字
      _cycleTimer: null,         // 进度动画定时器
      _cycleIdx: 0,             // 当前动画步骤
      sidebarCollapsed: false,
    }
  },
  async mounted() {
    try {
      await this.fetchUserInfo()
      if (this.userId) await this.fetchConversations()
      this.scrollToBottom()
    } catch (error) {
      console.error('组件初始化失败:', error)
    }
  },
  watch: {
    // v2.4: 流式开始/结束时控制进度动画
    isStreaming(val) {
      if (val) this._startProgressCycle()
      else this._stopProgressCycle()
    },
  },
  methods: {
    _startProgressCycle() {
      this._cycleIdx = 0
      const steps = ['正在分析您的问题...', '正在检索相关文档...', '正在组织回答...']
      this.processingStatus = steps[0]
      this._cycleTimer = setInterval(() => {
        this._cycleIdx++
        if (this._cycleIdx >= steps.length - 1) {
          // 停在最后一步，不再循环回去
          clearInterval(this._cycleTimer)
          this._cycleTimer = null
          this.processingStatus = steps[steps.length - 1]
          return
        }
        this.processingStatus = steps[this._cycleIdx]
      }, 2000)
    },
    _stopProgressCycle() {
      clearInterval(this._cycleTimer)
      this._cycleTimer = null
      this.processingStatus = ''
    },
    renderMarkdown(text) {
      if (!text) return ''
      try { return marked.parse(text) } catch { return text.replace(/\n/g, '<br>') }
    },
    truncateText(text, maxLen) {
      if (!text) return ''
      return text.length > maxLen ? text.substring(0, maxLen) + '...' : text
    },
    autoResize() {
      const el = this.$refs.inputRef
      if (el) { el.style.height = 'auto'; el.style.height = Math.min(el.scrollHeight, 150) + 'px' }
    },
    quickSend(text) { this.newMessage = text; this.sendMessage() },
    scrollToBottom() {
      this.$nextTick(() => {
        const c = this.$refs.chatContainer
        if (!c) return
        // 使用 requestAnimationFrame 等待浏览器完成 Markdown 渲染布局后再滚动
        requestAnimationFrame(() => {
          requestAnimationFrame(() => {
            c.scrollTo({ top: c.scrollHeight, behavior: 'smooth' })
          })
        })
      })
    },
    async fetchUserInfo() {
      if (!isLoggedIn()) { this.$router.push('/'); return }
      try {
        const userData = await authFetch('/api/users/me')
        if (userData) this.userId = userData.id
      } catch (error) { this.$router.push('/') }
    },
    async fetchConversations() {
      if (!this.userId) return
      try {
        this.conversations = await authFetch(`/api/conversations/user/${this.userId}`) || []
        if (this.conversations.length === 0) { await this.createNewConversation() }
        else if (!this.currentConversationId || String(this.currentConversationId).startsWith('temp-')) { this.selectConversation(this.conversations[0]) }
      } catch (error) { console.error('获取会话列表失败:', error) }
    },
    async createNewConversation() {
      if (this.isCreatingConversation) return
      if (!this.userId) { await this.fetchUserInfo(); if (!this.userId) return }
      try {
        this.isCreatingConversation = true
        const newConv = await authFetch('/api/conversations', { method: 'POST', body: JSON.stringify({ user_id: this.userId }) })
        if (newConv && newConv.id) {
          this.conversations = [newConv, ...this.conversations]
          this.currentConversationId = newConv.id
          this.currentConversationName = newConv.title || '新对话'
          this.messages = []
          if (this.conversations.length === 1) this.selectConversation(newConv)
        }
      } catch (error) {
        this.currentConversationId = 'temp-' + Date.now()
        this.currentConversationName = '临时对话'
        this.messages = []
      } finally { this.isCreatingConversation = false }
    },
    selectConversation(conv) {
      if (!conv || !conv.id) return
      this.currentConversationId = conv.id
      this.currentConversationName = conv.title || '新对话'
      this.messages = []
      if (!this.userId) { this.fetchUserInfo().then(() => { if (this.userId) this.fetchMessages(conv.id) }); return }
      this.fetchMessages(conv.id)
    },
    async fetchMessages(conversationId) {
      if (!conversationId || String(conversationId).startsWith('temp-') || !this.userId) { this.messages = []; return }
      try {
        const msgs = await authFetch(`/api/conversations/${encodeURIComponent(conversationId)}/messages?user_id=${encodeURIComponent(this.userId)}`)
        this.messages = (msgs || []).map(m => ({
          ...m,
          created_at: m.created_at || new Date().toISOString(),
          sources: (m.metadata && m.metadata.sources) || [],
          retrievalStrategy: (m.metadata && m.metadata.retrieval_strategy) || '',
          retrievalCount: (m.metadata && m.metadata.retrieval_count) || 0,
          sourcesExpanded: false,  // 历史消息默认折叠
        }))
        this.scrollToBottom()
      } catch (error) { this.messages = [] }
    },
    async sendMessage() {
      if (!this.newMessage.trim() || this.isStreaming) return
      if (!this.userId) { alert('用户信息无效，请重新登录'); return }
      if (!this.currentConversationId || String(this.currentConversationId).startsWith('temp-')) {
        try { await this.createNewConversation() } catch { alert('无法创建会话，请重试'); return }
        if (!this.currentConversationId || String(this.currentConversationId).startsWith('temp-')) { alert('无法创建会话，请重试'); return }
      }
      const userMsg = { role: 'user', content: this.newMessage, conversation_id: this.currentConversationId, created_at: new Date().toISOString() }
      this.messages.push(userMsg)
      const msgToSend = this.newMessage
      this.newMessage = ''
      this.isStreaming = true
      this.processingStatus = '正在分析您的问题...'
      this.scrollToBottom()
      this.autoResize()
      try {
        const response = await authFetch('/api/chat', { method: 'POST', body: JSON.stringify({ messages: [{ role: 'user', content: msgToSend }], user_id: this.userId, conversation_id: this.currentConversationId }) }, { rawResponse: true })
        // authFetch 返回 null 说明 token 刷新失败，用户已被踢出，无需展示错误
        if (response === null) {
          this.isStreaming = false
          this.processingStatus = ''
          return
        }
        if (response.ok) {
          const aiMsg = { role: 'assistant', content: '', conversation_id: this.currentConversationId, created_at: new Date().toISOString() }
          this.messages.push(aiMsg)
          const idx = this.messages.length - 1
          let hadContent = false
          try {
            await consumeSseResponse(response, {
              onDelta: (text) => { hadContent = true; this.messages[idx].content += text; this.scrollToBottom() },
              onError: (msg) => { this.isStreaming = false; this.processingStatus = ''; if (!hadContent) this.messages[idx].content = msg; else this.messages[idx].content += `\n\n[错误] ${msg}`; this.scrollToBottom() },
              onEvent: (evt) => {
                if (evt.type === 'progress') {
                  // v2.4: SSE 进度事件 — 覆盖轮播文字（不计 streaming，由 watch 清理）
                  if (evt.data.status !== 'streaming') {
                    this.processingStatus = evt.data.message || ''
                  }
                }
                if (evt.type === 'retrieval_metadata') {
                  this.messages[idx].sources = evt.data.sources || []
                  this.messages[idx].retrievalStrategy = evt.data.retrieval_strategy || ''
                  this.messages[idx].retrievalCount = evt.data.retrieval_count || 0
                  this.messages[idx].sourcesExpanded = true
                }
              },
            })
          } catch (e) { this.isStreaming = false; this.processingStatus = ''; this.messages[idx].content = '流式响应读取失败，请稍后重试。' }
          this.isStreaming = false
          this.processingStatus = ''
          this.scrollToBottom()
        } else {
          this.isStreaming = false
          this.processingStatus = ''
          let errMsg = '抱歉，我无法处理您的请求。请稍后再试。'
          if (response.status === 422) errMsg = '请求格式错误，请检查您的输入并重试。'
          else if (response.status === 401) errMsg = '认证失败，请重新登录。'
          else if (response.status === 500) errMsg = '服务器内部错误，请稍后再试。'
          this.messages.push({ role: 'assistant', content: errMsg, conversation_id: this.currentConversationId, created_at: new Date().toISOString() })
          this.scrollToBottom()
        }
      } catch (error) {
        this.isStreaming = false
        this.processingStatus = ''
        this.messages.push({ role: 'assistant', content: '网络错误，请检查您的连接后重试。', conversation_id: this.currentConversationId, created_at: new Date().toISOString() })
        this.scrollToBottom()
      }
    },
    newLine() { this.newMessage += '\n' },
    async deleteConversation(conv) {
      if (!conv) return
      if (confirm('确定要删除这个会话吗？此操作不可恢复。')) {
        try {
          await authFetch(`/api/conversations/${conv.id}?user_id=${this.userId}`, { method: 'DELETE' })
          const i = this.conversations.findIndex(c => c.id === conv.id)
          if (i !== -1) this.conversations.splice(i, 1)
          if (this.currentConversationId === conv.id) {
            if (this.conversations.length > 0) this.selectConversation(this.conversations[0])
            else await this.createNewConversation()
          }
        } catch (error) { console.error('删除会话失败:', error) }
      }
    },
    async editConversationName(conv) {
      const newName = prompt('请输入新的会话名称:', conv.title || '')
      if (newName !== null && newName !== conv.title) {
        try {
          await authFetch(`/api/conversations/${conv.id}/name`, { method: 'PUT', body: JSON.stringify({ name: newName, user_id: this.userId }) })
          conv.title = newName
          if (this.currentConversationId === conv.id) this.currentConversationName = newName
        } catch (error) { console.error('更新会话名称失败:', error) }
      }
    },
    async clearCurrentConversation() {
      if (!this.currentConversationId || !this.userId) return
      if (String(this.currentConversationId).startsWith('temp-')) { alert('会话无效，请刷新页面或重新登录'); return }
      if (confirm('确定要清空当前对话吗？')) {
        try { await authFetch(`/api/conversations/${this.currentConversationId}/messages?user_id=${this.userId}`, { method: 'DELETE' }) } catch {}
        this.messages = []
      }
    },
    getLastMessagePreview(conv) {
      if (this.currentConversationId === conv.id && this.messages.length > 0) {
        const last = this.messages[this.messages.length - 1]
        return last.content.substring(0, 30) + (last.content.length > 30 ? '...' : '')
      }
      return '新对话'
    },
    formatTime(ts) {
      if (!ts) return ''
      const d = new Date(ts)
      return `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
    }
  }
}
</script>

<style scoped>
/* ===== Layout ===== */
.chat-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--bg-primary);
}
.chat-page > :first-child { flex-shrink: 0; }
.main-container { flex: 1; display: flex; overflow: hidden; }
.content-wrapper { display: flex; flex: 1; overflow: hidden; }

/* ===== Sidebar ===== */
.sidebar {
  width: 280px;
  background: var(--bg-secondary);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  position: relative;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}
.sidebar.collapsed { width: 0; }

.sidebar-toggle {
  position: absolute;
  top: 16px;
  right: -16px;
  width: 32px;
  height: 32px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 10;
  color: var(--text-secondary);
  transition: all 0.2s;
}
.sidebar-toggle:hover {
  color: var(--text-primary);
  border-color: var(--accent-primary);
}

.sidebar-section { padding: 16px; }
.conversations-section {
  flex: 1;
  overflow-y: auto;
  padding-top: 8px;
}
.conversations-section::-webkit-scrollbar { width: 4px; }
.conversations-section::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 2px; }

.sidebar-label {
  font-size: 0.7rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 1.5px;
  padding: 0 4px 12px;
  font-weight: 600;
  font-family: var(--font-mono);
}

.add-conversation-btn {
  background: var(--accent-primary);
  color: var(--text-inverse);
  border: none;
  cursor: pointer;
  width: 100%;
  height: 42px;
  border-radius: var(--radius-md);
  font-size: 14px;
  font-weight: 500;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: all var(--transition-normal);
  box-shadow: var(--shadow-glow);
}
.add-conversation-btn:hover {
  transform: translateY(-1px);
  opacity: 0.9;
}

.chat-history { display: flex; flex-direction: column; gap: 4px; }

.history-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
  gap: 10px;
}
.history-item:hover {
  background: var(--bg-tertiary);
  color: var(--text-primary);
}
.history-item.active {
  background: var(--bg-tertiary);
  color: var(--accent-primary);
}
.history-icon { flex-shrink: 0; opacity: 0.5; }
.history-item.active .history-icon { opacity: 1; color: var(--accent-primary); }

.history-content { flex: 1; min-width: 0; }
.history-title {
  font-size: 0.85rem;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.3;
}
.history-preview {
  font-size: 0.75rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 2px;
}

.history-actions { display: flex; gap: 4px; opacity: 0; transition: opacity 0.2s; flex-shrink: 0; }
.history-item:hover .history-actions { opacity: 1; }

.icon-btn {
  border: none;
  background: var(--bg-tertiary);
  cursor: pointer;
  padding: 4px;
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s;
}
.icon-btn:hover { background: var(--border-color); color: var(--text-primary); }
.icon-btn--danger:hover { background: rgba(207,34,46,0.15); color: var(--accent-danger); }

/* ===== Chat Area ===== */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--bg-primary);
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: var(--bg-header);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-subtle);
}
.chat-title { display: flex; align-items: center; gap: 12px; }
.title-icon {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  background: var(--accent-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-inverse);
}
.chat-title h2 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 600;
  color: var(--text-primary);
  font-family: var(--font-body);
}

.control-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-color);
  background: var(--bg-secondary);
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 0.85rem;
  transition: all var(--transition-fast);
}
.control-btn:hover { border-color: var(--accent-primary); color: var(--accent-primary); }

/* ===== Messages ===== */
.chat-messages {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
  scroll-behavior: smooth;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.chat-messages::-webkit-scrollbar { width: 6px; }
.chat-messages::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 3px; }

.welcome-screen {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  animation: fadeIn 0.6s ease;
}
.welcome-icon {
  margin-bottom: 24px;
  width: 72px;
  height: 72px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-tertiary);
  border-radius: var(--radius-lg);
  color: var(--accent-primary);
}
.welcome-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
  font-family: var(--font-display);
}
.welcome-subtitle {
  color: var(--text-secondary);
  font-size: 0.95rem;
  margin-bottom: 32px;
}

.suggestion-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  max-width: 560px;
  width: 100%;
}
.suggestion-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 16px;
  cursor: pointer;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  text-align: left;
  transition: all var(--transition-normal);
  box-shadow: var(--shadow-sm);
  color: var(--text-primary);
  font-family: var(--font-body);
}
.suggestion-card:hover {
  border-color: var(--accent-primary);
  box-shadow: var(--shadow-md), var(--shadow-glow);
  transform: translateY(-2px);
}
.suggestion-icon { font-size: 1.3rem; flex-shrink: 0; margin-top: 1px; }
.suggestion-text { font-size: 0.88rem; color: var(--text-secondary); line-height: 1.4; }

/* Message Bubbles */
.message {
  display: flex;
  gap: 12px;
  max-width: 80%;
  animation: msgIn 0.3s ease;
}
.message.received { align-self: flex-start; }
.message.sent { align-self: flex-end; flex-direction: row-reverse; }

.avatar {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}
.ai-avatar {
  background: var(--accent-primary);
  color: var(--text-inverse);
  box-shadow: var(--shadow-glow);
}
.user-avatar {
  background: var(--accent-secondary);
  color: var(--text-inverse);
}

.message-content { display: flex; flex-direction: column; }
.message.sent .message-content { align-items: flex-end; }

.message-text {
  padding: 12px 16px;
  border-radius: var(--radius-lg);
  line-height: 1.65;
  font-size: 0.92rem;
  word-wrap: break-word;
}
.message.received .message-text {
  background: var(--bg-card);
  border-top-left-radius: var(--radius-sm);
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--border-subtle);
}
.message.sent .message-text {
  background: var(--accent-primary);
  border-top-right-radius: var(--radius-sm);
  color: var(--text-inverse);
}
.message.sent .message-text::selection {
  background: rgba(255, 255, 255, 0.4);
  color: #ffffff;
}

/* Markdown */
.markdown-body :deep(p) { margin: 0 0 8px; }
.markdown-body :deep(p:last-child) { margin-bottom: 0; }
.markdown-body :deep(code) {
  background: var(--bg-tertiary);
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  font-size: 0.85em;
  font-family: var(--font-mono);
}
.markdown-body :deep(pre) {
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  color: var(--text-primary);
  padding: 14px;
  border-radius: var(--radius-md);
  overflow-x: auto;
  margin: 10px 0;
}
.markdown-body :deep(pre code) { background: none; padding: 0; color: inherit; }
.markdown-body :deep(ul), .markdown-body :deep(ol) { padding-left: 20px; margin: 6px 0; }
.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--accent-primary);
  padding-left: 12px;
  margin: 8px 0;
  color: var(--text-secondary);
}
.markdown-body :deep(strong) { font-weight: 600; }
.markdown-body :deep(table) { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 0.88em; }
.markdown-body :deep(th), .markdown-body :deep(td) {
  border: 1px solid var(--border-color);
  padding: 8px 12px;
  text-align: left;
}
.markdown-body :deep(th) { background: var(--bg-tertiary); font-weight: 600; }

/* Recall Sources Panel */
.sources-panel {
  margin-top: 8px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  overflow: hidden;
  font-size: 0.78rem;
}
.sources-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  user-select: none;
  color: var(--text-secondary);
  transition: background 0.15s;
}
.sources-header:hover { background: var(--bg-tertiary); color: var(--text-primary); }
.sources-toggle-icon { font-size: 0.65rem; width: 12px; text-align: center; flex-shrink: 0; }
.sources-label { font-weight: 600; }
.sources-badge {
  font-size: 0.68rem;
  padding: 1px 6px;
  border-radius: var(--radius-sm);
  background: var(--accent-primary);
  color: var(--text-inverse);
  font-family: var(--font-mono);
  font-weight: 500;
}
.sources-count {
  margin-left: auto;
  color: var(--text-muted);
  font-size: 0.7rem;
  font-family: var(--font-mono);
}

.sources-list {
  border-top: 1px solid var(--border-subtle);
  padding: 4px;
  max-height: 240px;
  overflow-y: auto;
}
.sources-list::-webkit-scrollbar { width: 3px; }
.sources-list::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 2px; }

.source-item {
  padding: 6px 8px;
  border-radius: var(--radius-sm);
  transition: background 0.12s;
}
.source-item:hover { background: var(--bg-tertiary); }
.source-main {
  display: flex;
  align-items: center;
  gap: 8px;
}
.source-index {
  color: var(--text-muted);
  font-size: 0.7rem;
  font-family: var(--font-mono);
  flex-shrink: 0;
  min-width: 18px;
}
.source-filename {
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.source-tag {
  font-size: 0.65rem;
  padding: 0 5px;
  border-radius: 2px;
  background: var(--bg-tertiary);
  color: var(--text-muted);
  white-space: nowrap;
  flex-shrink: 0;
}
.source-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-left: 26px;
  margin-top: 2px;
}
.source-score {
  font-size: 0.7rem;
  color: var(--accent-primary);
  font-family: var(--font-mono);
  flex-shrink: 0;
}
.source-preview {
  font-size: 0.73rem;
  color: var(--text-muted);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.45;
  margin-top: 4px;
  white-space: normal;
  word-break: break-all;
}

.message-time {
  font-size: 0.7rem;
  margin-top: 4px;
  color: var(--text-muted);
  padding: 0 4px;
  font-family: var(--font-mono);
}

/* Processing Status Indicator (v2.4) */
.processing-status {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 18px;
  background: var(--bg-card, #fff);
  border: 1px solid var(--border-subtle, #e2e8f0);
  border-radius: var(--radius-lg, 12px);
  border-top-left-radius: var(--radius-sm, 4px);
  box-shadow: var(--shadow-sm, 0 1px 3px rgba(0,0,0,0.1));
  min-height: 42px;
}
.processing-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent-primary, #2563eb);
  flex-shrink: 0;
  animation: pulse-dot 1.2s infinite ease-in-out;
}
.processing-text {
  font-size: 0.88rem;
  color: #475569;
  line-height: 1.4;
  font-weight: 500;
}

@keyframes pulse-dot {
  0%, 100% { opacity: 0.4; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1.2); }
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
@keyframes msgIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

/* ===== Input Area ===== */
.chat-input-area {
  padding: 16px 24px 20px;
  background: var(--bg-header);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-top: 1px solid var(--border-subtle);
}

.input-container {
  display: flex;
  gap: 10px;
  align-items: flex-end;
  background: var(--bg-card);
  border: 1.5px solid var(--border-color);
  border-radius: var(--radius-lg);
  padding: 8px 8px 8px 18px;
  transition: border-color 0.25s, box-shadow 0.25s;
}
.input-container:focus-within {
  border-color: var(--accent-primary);
  box-shadow: 0 0 0 3px rgba(0, 212, 255, 0.1);
}
[data-variant="jade"] .input-container:focus-within {
  box-shadow: 0 0 0 3px rgba(26, 107, 74, 0.1);
}

.message-input {
  flex: 1;
  border: none;
  resize: none;
  font-family: var(--font-body);
  font-size: 0.95rem;
  outline: none;
  line-height: 1.5;
  max-height: 150px;
  padding: 6px 0;
  color: var(--text-primary);
  background: transparent;
}
.message-input::placeholder { color: var(--text-muted); }

.send-btn {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  border: none;
  background: var(--bg-tertiary);
  color: var(--text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition-normal);
  flex-shrink: 0;
}
.send-btn.active {
  background: var(--accent-primary);
  color: var(--text-inverse);
  box-shadow: var(--shadow-glow);
}
.send-btn.active:hover { transform: scale(1.05); }
.send-btn:disabled { cursor: not-allowed; opacity: 0.6; }

.input-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  padding: 0 4px;
}
.hint { font-size: 0.72rem; color: var(--text-muted); }
.powered-by { font-size: 0.72rem; color: var(--text-muted); font-weight: 500; letter-spacing: 0.5px; font-family: var(--font-mono); }

/* ===== Responsive ===== */
@media (max-width: 768px) {
  .sidebar { position: absolute; z-index: 20; height: 100%; }
  .sidebar.collapsed { width: 0; }
  .suggestion-grid { grid-template-columns: 1fr; }
  .message { max-width: 92%; }
  .chat-messages { padding: 16px; }
  .chat-input-area { padding: 12px 16px 16px; }
}
</style>
