<template>
  <div class="app-container active">
    <Header></Header>
    <main class="main-container">
      <!-- Main Content Area -->
      <div class="content-wrapper">
        <!-- Left Sidebar -->
        <aside class="sidebar">
          
          <div class="sidebar-section">
            <div class="sidebar-header">
              <button class="add-conversation-btn" @click="createNewConversation">
                <span>➕</span>
                <span> 开启新对话</span>
              </button>
            </div>
            <div class="chat-history">
              <a 
                v-for="conversation in conversations" 
                :key="conversation.id" 
                class="history-item"
                :class="{ active: currentConversationId === conversation.id }"
                @click="selectConversation(conversation)"
              >
                <div class="history-content">
                  <div class="history-title">{{ conversation.title || '新对话' }}</div>
                  <div class="history-preview">{{ getLastMessagePreview(conversation) }}</div>
                </div>
                <div class="history-actions">
                  <button class="edit-btn" @click.stop="editConversationName(conversation)">✏️</button>
                  <button class="delete-btn" @click.stop="deleteConversation(conversation)">🗑️</button>
                </div>
              </a>
            </div>
          </div>

        </aside>
        <!-- Chat Area -->
        <section class="chat-area">
          <div class="chat-header">
            <div class="chat-title">
              <h2>{{ currentConversationName || 'DeepSeek Chat' }}</h2>
            </div>
            <div class="chat-controls">
              <button class="control-btn" @click="clearCurrentConversation">
                <span>📋</span>
                清空对话
              </button>
            </div>
          </div>
          
          <div class="chat-messages" ref="chatContainer">
            <div 
              v-for="message in messages" 
              :key="message.id"
              :class="['message', message.role === 'user' ? 'sent' : 'received']"
            >
              <div v-if="message.role === 'assistant'" class="avatar">AI</div>
              <div class="message-content">
                <div class="message-text">
                  {{ message.content }}
                </div>
                <div class="message-time">{{ formatTime(message.created_at) }}</div>
              </div>
              <div v-if="message.role === 'user'" class="avatar">U</div>
            </div>
          </div>
          
          <div class="chat-input-area">
            <div class="input-tools">
              <button class="tool-btn">📎</button>
              <button class="tool-btn">📊</button>
            </div>
            <div class="input-container">
              <textarea 
                class="message-input" 
                placeholder="输入您的问题..." 
                rows="1"
                v-model="newMessage"
                @keydown.enter.exact.prevent="sendMessage"
                @keydown.enter.shift.exact.prevent="newLine"
              ></textarea>
              <button class="send-btn" @click="sendMessage">
                <span>➤</span>
              </button>
            </div>
            <div class="input-footer">
              <span class="hint">按 Enter 发送，Shift + Enter 换行</span>
              <!-- 移除模式选择器，与原始副本保持一致 -->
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

export default {
  name: 'AIChat',
  components: {
    Header
  },
  data() {
    return {
      conversations: [],
      currentConversationId: null,
      currentConversationName: '',
      messages: [],
      newMessage: '',
      userId: null
    };
  },
  async mounted() {
    await this.fetchUserInfo();
    await this.fetchConversations();
    // 滚动到最新消息
    this.scrollToBottom();
  },
  methods: {
    scrollToBottom() {
      this.$nextTick(() => {
        const container = this.$refs.chatContainer;
        if (container) {
          container.scrollTop = container.scrollHeight;
        }
      });
    },
    
    async fetchUserInfo() {
      try {
        const token = localStorage.getItem('access_token');
        if (!token) {
          this.$router.push('/');
          return;
        }

        const response = await fetch('/api/users/me', {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });

        if (response.ok) {
          const userData = await response.json();
          this.userId = userData.id;
        } else {
          this.$router.push('/');
        }
      } catch (error) {
        console.error('获取用户信息失败:', error);
        this.$router.push('/');
      }
    },
    
    async fetchConversations() {
      if (!this.userId) return;
      
      try {
        const token = localStorage.getItem('access_token');
        const response = await fetch(`/api/conversations/user/${this.userId}`, {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });
        
        if (response.ok) {
          this.conversations = await response.json();
          // 如果没有会话，创建一个新会话
          if (this.conversations.length > 0 && !this.currentConversationId) {
            this.selectConversation(this.conversations[0]);
          } else if (this.conversations.length === 0) {
            await this.createNewConversation();
          }
        }
      } catch (error) {
        console.error('获取会话列表失败:', error);
      }
    },
    
    async createNewConversation() {
      if (!this.userId) return;
      
      try {
        const token = localStorage.getItem('access_token');
        const response = await fetch('/api/conversations', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            user_id: this.userId
          })
        });
        
        if (response.ok) {
          const newConversation = await response.json();
          this.conversations.unshift(newConversation);
          this.selectConversation(newConversation);
        }
      } catch (error) {
        console.error('创建新会话失败:', error);
      }
    },
    
    selectConversation(conversation) {
      this.currentConversationId = conversation.id;
      this.currentConversationName = conversation.title || '新对话';
      // 清空当前消息，避免显示上一个会话的消息
      this.messages = [];
      this.fetchMessages(conversation.id);
    },
    
    async fetchMessages(conversationId) {
      // 检查conversationId是否有效
      if (!conversationId || conversationId === 'undefined') {
        console.warn('无效的会话ID:', conversationId);
        return;
      }
      
      try {
        const token = localStorage.getItem('access_token');
        const response = await fetch(`/api/conversations/${conversationId}/messages?user_id=${this.userId}`, {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });
        
        if (response.ok) {
          this.messages = await response.json();
          // 确保每条消息都有created_at字段
          this.messages = this.messages.map(message => ({
            ...message,
            created_at: message.created_at || new Date().toISOString()
          }));
          this.scrollToBottom();
        }
      } catch (error) {
        console.error('获取消息失败:', error);
      }
    },
    
    async sendMessage() {
      if (!this.newMessage.trim() || !this.currentConversationId || !this.userId) return;
      
      // 检查会话ID是否有效
      if (!this.currentConversationId || this.currentConversationId === 'undefined') {
        alert('会话无效，请刷新页面或重新登录');
        return;
      }
      
      const userMessage = {
        role: 'user',
        content: this.newMessage,
        conversation_id: this.currentConversationId,
        created_at: new Date().toISOString()
      };
      
      // 添加用户消息到界面
      this.messages.push(userMessage);
      const messageToSend = this.newMessage;
      this.newMessage = '';
      this.scrollToBottom();
      
      try {
        const token = localStorage.getItem('access_token');
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream'
          },
          body: JSON.stringify({
            messages: [{ role: 'user', content: messageToSend }],
            user_id: this.userId,
            conversation_id: this.currentConversationId
          })
        });
        
        if (response.ok) {
          let aiMessage = {
            role: 'assistant',
            content: '',
            conversation_id: this.currentConversationId,
            created_at: new Date().toISOString()
          };
          this.messages.push(aiMessage);
          const aiMessageIndex = this.messages.length - 1;
          let hadContent = false;

          await consumeSseResponse(response, {
            onDelta: (text) => {
              hadContent = true;
              this.messages[aiMessageIndex].content += text;
              this.scrollToBottom();
            },
            onError: (msg) => {
              if (!hadContent) {
                this.messages[aiMessageIndex].content = msg;
              } else {
                this.messages[aiMessageIndex].content += `\n\n[错误] ${msg}`;
              }
              this.scrollToBottom();
            },
          });
          this.scrollToBottom();
        } else {
          // 处理错误响应
          const aiMessage = {
            role: 'assistant',
            content: '抱歉，我无法处理您的请求。请稍后再试。',
            conversation_id: this.currentConversationId,
            created_at: new Date().toISOString()
          };
          this.messages.push(aiMessage);
          this.scrollToBottom();
        }
      } catch (error) {
        console.error('发送消息失败:', error);
        const errorMessage = {
          role: 'assistant',
          content: '网络错误，请检查您的连接后重试。',
          conversation_id: this.currentConversationId,
          created_at: new Date().toISOString()
        };
        this.messages.push(errorMessage);
        this.scrollToBottom();
      }
    },
    
    newLine() {
      this.newMessage += '\n';
    },
    
    async deleteConversation(conversation) {
      if (!conversation) return;
      
      if (confirm('确定要删除这个会话吗？此操作不可恢复。')) {
        try {
          const token = localStorage.getItem('access_token');
          const response = await fetch(`/api/conversations/${conversation.id}?user_id=${this.userId}`, {
            method: 'DELETE',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            }
          });
          
          if (response.ok) {
            // 从列表中移除会话
            const index = this.conversations.findIndex(c => c.id === conversation.id);
            if (index !== -1) {
              this.conversations.splice(index, 1);
            }
            
            // 如果删除的是当前会话，选择另一个会话或创建新会话
            if (this.currentConversationId === conversation.id) {
              if (this.conversations.length > 0) {
                this.selectConversation(this.conversations[0]);
              } else {
                await this.createNewConversation();
              }
            }
          } else {
            console.error('删除会话失败:', response.status);
          }
        } catch (error) {
          console.error('删除会话失败:', error);
        }
      }
    },
    
    async editConversationName(conversation) {
      const newName = prompt('请输入新的会话名称:', conversation.title || '');
      if (newName !== null && newName !== conversation.title) {
        try {
          const token = localStorage.getItem('access_token');
          const response = await fetch(`/api/conversations/${conversation.id}/name`, {
            method: 'PUT',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              name: newName,
              user_id: this.userId
            })
          });
          
          if (response.ok) {
            conversation.title = newName;
            if (this.currentConversationId === conversation.id) {
              this.currentConversationName = newName;
            }
          }
        } catch (error) {
          console.error('更新会话名称失败:', error);
        }
      }
    },
    
    async clearCurrentConversation() {
      if (!this.currentConversationId || !this.userId) return;
      
      // 检查会话ID是否有效
      if (!this.currentConversationId || this.currentConversationId === 'undefined') {
        alert('会话无效，请刷新页面或重新登录');
        return;
      }
      
      if (confirm('确定要清空当前对话吗？')) {
        try {
          const token = localStorage.getItem('access_token');
          const response = await fetch(`/api/conversations/${this.currentConversationId}/messages?user_id=${this.userId}`, {
            method: 'DELETE',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            }
          });
          
          if (response.ok) {
            // 清空前端消息
            this.messages = [];
          } else {
            console.error('清空对话失败:', response.status);
            // 即使后端失败，也清空前端显示
            this.messages = [];
          }
        } catch (error) {
          console.error('清空对话失败:', error);
          // 即使网络错误，也清空前端显示
          this.messages = [];
        }
      }
    },
    
    getLastMessagePreview(conversation) {
      // 如果当前会话中有消息，返回最后一条消息的预览
      if (this.currentConversationId === conversation.id && this.messages.length > 0) {
        const lastMessage = this.messages[this.messages.length - 1];
        return lastMessage.content.substring(0, 30) + (lastMessage.content.length > 30 ? '...' : '');
      }
      
      // 如果没有加载消息，返回默认文本
      return '新对话';
    },
    
    formatTime(timestamp) {
      // 简单的时间格式化
      if (!timestamp) return '';
      const date = new Date(timestamp);
      return `${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
    }
  }
};
</script>

<style scoped>
.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: #f7f7f8;
}

/* 添加 Header 容器的样式 */
.app-container > :first-child {
  flex-shrink: 0;
}

.main-container {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.content-wrapper {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* Left Sidebar */
.sidebar {
  width: 260px;
  background: white;
  border-right: 1px solid #e5e5e6;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.sidebar-section {
  padding: 16px;
  border-bottom: 1px solid #e5e5e6;
}

.sidebar-section:last-child {
  border-bottom: none;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.sidebar-title {
  font-size: 0.9rem;
  color: #6c757d;
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.add-conversation-btn {
  background: #1e6fdd;
  color: white;
  border: none;
  cursor: pointer;
  width: -moz-fit-content;
  height: 40px;
  border-radius: 8px;
  flex-shrink: 0;
  align-items: center;
  width: 100%;
  font-size: 14px;
  font-weight: 500;
  line-height: 20px;
  display: flex;
  transition: background 0.3s ease;
  align-items: center;
  padding: 0 12px;
  justify-content: center;
  gap: 6px;
}

.add-conversation-btn:hover {
  background: #1557b0;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 15px;
  border-radius: 8px;
  text-decoration: none;
  color: #2c3e50;
  margin-bottom: 5px;
  transition: all 0.3s ease;
}

.menu-item:hover {
  background-color: #f8f9fa;
}

.menu-item.active {
  background-color: #e3f2fd;
  color: #1976d2;
  font-weight: 500;
}

.menu-icon {
  font-size: 1.2rem;
}

.chat-history {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.history-item {
  display: flex;
  justify-content: space-between;
  padding: 12px;
  border-radius: 8px;
  text-decoration: none;
  color: inherit;
  transition: background-color 0.3s ease;
  cursor: pointer;
  margin-bottom: 4px;
}

.history-item:hover {
  background-color: #f2f2f2;
}

.history-item.active {
  background-color: #e6f1ff;
}

.history-content {
  flex: 1;
  min-width: 0; /* 允许文本截断 */
}

.history-title {
  font-weight: 500;
  margin-bottom: 4px;
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: #1f2329;
}

.history-preview {
  font-size: 12px;
  color: #8f959e;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-actions {
  display: flex;
  gap: 8px;
  align-self: center;
  opacity: 0;
  transition: opacity 0.2s;
}

.history-item:hover .history-actions {
  opacity: 1;
}

.edit-btn, .delete-btn {
  border: none;
  background: none;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8f959e;
}

.edit-btn:hover, .delete-btn:hover {
  background-color: #f2f2f2;
  color: #1f2329;
}

/* Chat Area */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background-color: #f7f7f8;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  border-bottom: 1px solid #e5e5e6;
  background: white;
}

.chat-title h2 {
  margin: 0;
  font-size: 18px;
  color: #1f2329;
  font-weight: 600;
}

.control-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid #e5e5e6;
  background: white;
  cursor: pointer;
  color: #1f2329;
  font-size: 13px;
  transition: all 0.3s ease;
}

.control-btn:hover {
  background: #f2f2f2;
}

.chat-messages {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.message {
  display: flex;
  gap: 12px;
  max-width: 100%;
}

.message.received {
  align-self: flex-start;
  flex-direction: row;
}

.message.sent {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.avatar {
  width: 28px;
  height: 28px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  flex-shrink: 0;
  margin-top: 4px;
  background: #e6f1ff;
  color: #1e6fdd;
}

.message.sent .avatar {
  background: #1976d2;
  color: white;
  order: 2;
}

.message-content {
  display: flex;
  flex-direction: column;
  max-width: 80%;
}

.message.received .message-content {
  align-items: flex-start;
}

.message.sent .message-content {
  align-items: flex-end;
}

.message-text {
  padding: 12px 16px;
  border-radius: 8px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 14px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.message.received .message-text {
  background: white;
  color: #1f2329;
  border-top-left-radius: 5px;
}

.message.sent .message-text {
  background: #1976d2;
  color: white;
  border-top-right-radius: 5px;
}

.message-time {
  font-size: 11px;
  margin-top: 6px;
  color: #8f959e;
}

.message.sent .message-time {
  color: #8f959e;
  align-self: flex-end;
}

.chat-input-area {
  padding: 16px 24px 24px;
  background: white;
  border-top: 1px solid #e5e5e6;
}

.input-tools {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.tool-btn {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        border: 1px solid #e1e5e9;
        background: white;
        cursor: pointer;
        font-size: 1rem;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.3s ease;
        color: #8f959e;
      }

.tool-btn:hover {
  background: #f2f2f2;
  color: #1f2329;
}

.input-container {
        display: flex;
        gap: 10px;
        align-items: flex-end;
      }

.message-input {
        flex: 1;
        padding: 15px;
        border: 1px solid #e1e5e9;
        border-radius: 18px;
        resize: none;
        font-family: inherit;
        font-size: 14px;
        outline: none;
        max-height: 150px;
        line-height: 1.5;
        transition: border-color 0.3s ease;
      }

      .message-input:focus {
        border-color: #4A90E2;
      }

.send-btn {
        width: 46px;
        height: 46px;
        border-radius: 50%;
        border: none;
        background: #1976d2;
        color: white;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.3s ease;
        flex-shrink: 0;
      }

      .send-btn:hover {
        background: #1565c0;
      }

      .send-btn span {
        transform: rotate(90deg);
        font-size: 1.2rem;
      }

.input-footer {
        margin-top: 10px;
        text-align: right;
      }

.hint {
  font-size: 12px;
  color: #8f959e;
}

.mode-selectors {
  display: flex;
  gap: 8px;
}

.mode-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #e5e5e6;
  background: white;
  cursor: pointer;
  color: #8f959e;
  font-size: 12px;
  transition: all 0.3s ease;
}

.mode-btn.active {
  background: #e6f1ff;
  color: #1e6fdd;
  border-color: #1e6fdd;
}

.mode-btn:hover {
  background: #f2f2f2;
}

/* Right Sidebar */
.sidebar-right {
  width: 320px;
  background: white;
  border-left: 1px solid #e1e5e9;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.knowledge-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.knowledge-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  text-decoration: none;
  color: inherit;
  transition: background-color 0.3s ease;
}

.knowledge-item:hover {
  background-color: #f8f9fa;
}

.knowledge-icon {
  font-size: 1.5rem;
}

.knowledge-info {
  flex: 1;
}

.knowledge-title {
  font-weight: 500;
  margin-bottom: 3px;
  font-size: 0.95rem;
}

.knowledge-meta {
  font-size: 0.8rem;
  color: #6c757d;
}

.system-info {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.info-item {
  display: flex;
  justify-content: space-between;
}

.info-label {
  color: #6c757d;
  font-size: 0.9rem;
}

.info-value {
  font-weight: 500;
  font-size: 0.9rem;
}

.info-value.success {
  color: #27AE60;
}

@media (max-width: 1200px) {
  .sidebar-right {
    display: none;
  }
}

@media (max-width: 768px) {
  .sidebar {
    display: none;
  }
  
  .content-wrapper {
    flex-direction: column;
  }
  
  .chat-header {
    padding: 12px 16px;
  }
  
  .chat-messages {
    padding: 16px;
  }
  
  .chat-input-area {
    padding: 12px 16px 16px;
  }
  
  .message {
    max-width: 90%;
  }
  
  .input-footer {
    flex-direction: column;
    gap: 8px;
  }
  
  .mode-selectors {
    align-self: flex-end;
  }
}
</style>