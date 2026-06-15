<template>
  <AppLayout>
  <div class="pdf-compare-container">
    <div class="compare-header">
      <h2>PDF 解析效果对比</h2>
      <p class="subtitle">上传 PDF 文件，对比原始解析与结构化解析效果（原生PDF用PyMuPDF，扫描件用MinerU OCR）</p>
    </div>

    <!-- 上传区域 -->
    <div class="upload-section">
      <div 
        class="upload-zone"
        :class="{ 'drag-over': isDragOver }"
        @dragover.prevent="isDragOver = true"
        @dragleave="isDragOver = false"
        @drop.prevent="handleDrop"
      >
        <div class="upload-icon">📄</div>
        <p>拖拽 PDF 文件到此处，或</p>
        <label class="upload-btn">
          选择文件
          <input 
            type="file" 
            accept=".pdf" 
            @change="handleFileSelect" 
            style="display: none"
          />
        </label>
        <p class="file-hint">支持 PDF 文件，大小限制 50MB</p>
      </div>

      <!-- MinerU 状态（仅不可用时显示警告） -->
      <div v-if="!mineruStatus.available" class="mineru-status">
        <span class="status-icon">⚠️</span>
        <span>{{ mineruStatus.message }}</span>
      </div>
    </div>

    <!-- 加载状态（仅在原始文本未就绪时显示） -->
    <div v-if="loading && !rawTextReady" class="loading-section">
      <div class="loading-spinner small"></div>
      <p>{{ loadingStatus || '正在解析文件...' }}</p>
    </div>

    <!-- 对比结果（原始文本就绪后立即显示） -->
    <div v-if="compareResult" class="compare-result">
      <!-- 统计信息 -->
      <div class="stats-cards">
        <div class="stat-card original">
          <h4>原始解析 (PyMuPDF)</h4>
          <div class="stat-value">{{ compareResult.original_stats.page_count }}</div>
          <div class="stat-label">总页数</div>
          <div class="stat-detail">
            预览页数: {{ compareResult.original_stats.preview_pages }}<br>
            字符数: {{ compareResult.original_stats.total_chars.toLocaleString() }}
          </div>
        </div>
        <div class="stat-card mineru">
          <h4>{{ parsedReady ? parsedMethodLabel : '结构化解析' }}</h4>
          <div v-if="parsedReady">
            <div class="stat-value">{{ compareResult.mineru_stats.page_count }}</div>
            <div class="stat-label">总页数</div>
            <div class="stat-detail">
              表格数: {{ compareResult.mineru_stats.table_count }}<br>
              图片数: {{ compareResult.mineru_stats.image_count }}<br>
              字符数: {{ compareResult.mineru_stats.total_chars.toLocaleString() }}
            </div>
          </div>
          <div v-else class="stat-loading">
            <div class="loading-spinner small"></div>
            <span>解析中...</span>
          </div>
        </div>
        <div class="stat-card improvement">
          <h4>解析效果提升</h4>
          <div class="stat-value improvement-ratio">
            {{ improvementRatio }}
          </div>
          <div class="stat-label">内容保留比例</div>
          <div class="stat-detail" v-html="improvementText.replace(/\n/g, '<br>')"></div>
        </div>
      </div>

      <!-- 预览标签页 -->
      <div class="preview-tabs">
        <div class="tabs-header">
          <button 
            :class="{ active: activeTab === 'sideBySide' }"
            @click="activeTab = 'sideBySide'"
          >
            并排对比
          </button>
          <button
            :class="{ active: activeTab === 'minerU' }"
            @click="activeTab = 'minerU'"
          >
            {{ parsedMethodLabel }} 效果
          </button>
        </div>

        <!-- 并排对比 -->
        <div v-show="activeTab === 'sideBySide'" class="side-by-side">
          <div class="preview-pane">
            <div class="pane-header">
              <h4>原始解析 (PyMuPDF)</h4>
              <span class="char-count">{{ compareResult.original_text.length }} 字符</span>
            </div>
            <div class="pane-content">
              <pre>{{ compareResult.original_text }}</pre>
            </div>
          </div>
          <div class="preview-pane mineru">
            <div class="pane-header">
              <h4>{{ parsedMethodLabel }} (Markdown)</h4>
              <span v-if="parsedReady" class="char-count">{{ compareResult.mineru_text.length }} 字符</span>
              <span v-else class="char-count loading-text">解析中...</span>
            </div>
            <div class="pane-content markdown-content">
              <div v-if="!parsedReady" class="pane-loading">
                <div class="loading-spinner small"></div>
                <p>{{ loadingStatus || '正在结构化解析...' }}</p>
              </div>
              <MarkdownPreview
                v-else
                :content="compareResult.mineru_text"
                :filename="selectedFile?.name || 'document'"
              />
            </div>
          </div>
        </div>

        <!-- 结构化解析单独展示 -->
        <div v-show="activeTab === 'minerU'" class="mineru-only">
          <div v-if="!parsedReady" class="pane-loading">
            <div class="loading-spinner small"></div>
            <p>{{ loadingStatus || '正在结构化解析...' }}</p>
          </div>
          <MarkdownPreview
            v-else
            :content="compareResult.mineru_text"
            :filename="selectedFile?.name || 'document'"
          />
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="action-buttons">
        <button class="btn btn-secondary" @click="resetCompare">
          重新上传
        </button>
        <button class="btn btn-primary" @click="downloadMarkdown">
          下载 Markdown
        </button>
      </div>
    </div>

    <!-- MinerU 特性说明 -->
    <div v-if="!loading && !compareResult" class="features-section">
      <h3>MinerU 解析特性</h3>
      <div class="features-grid">
        <div class="feature-item">
          <div class="feature-icon">📊</div>
          <h4>表格识别</h4>
          <p>自动识别并保留 PDF 中的表格结构，转换为 Markdown 表格格式</p>
        </div>
        <div class="feature-item">
          <div class="feature-icon">📝</div>
          <h4>公式提取</h4>
          <p>识别数学公式和化学方程式，保持原有结构</p>
        </div>
        <div class="feature-item">
          <div class="feature-icon">🔤</div>
          <h4>多语言 OCR</h4>
          <p>支持中英文混合文档的 OCR 识别</p>
        </div>
        <div class="feature-item">
          <div class="feature-icon">📑</div>
          <h4>标题层级</h4>
          <p>自动识别文档结构，保留标题层级关系</p>
        </div>
      </div>
    </div>
  </div>
  </AppLayout>
</template>

<script>
import AppLayout from './AppLayout.vue'
import MarkdownPreview from './MarkdownPreview.vue'
import { getMineruStatus, compareParsingStream } from '@/api/preview.js'
import { consumeSseResponse } from '@/utils/sse'

export default {
  name: 'PdfMineruCompare',
  components: {
    AppLayout,
    MarkdownPreview
  },
  data() {
    return {
      mineruStatus: {
        available: false,
        message: '正在检查 MinerU 服务...'
      },
      isDragOver: false,
      selectedFile: null,
      loading: false,
      loadingStatus: '',
      compareResult: null,
      activeTab: 'sideBySide',
      rawTextReady: false,
      parsedReady: false
    }
  },
  computed: {
    parsedMethodLabel() {
      if (!this.compareResult) return 'MinerU 解析'
      return this.compareResult.parse_method === 'pymupdf'
        ? 'PyMuPDF 结构化解析'
        : 'MinerU OCR 解析'
    },
    improvementRatio() {
      if (!this.compareResult) return '-'
      const { original_stats, mineru_stats } = this.compareResult
      if (original_stats.total_chars === 0) return '-'
      const ratio = (mineru_stats.total_chars / original_stats.total_chars).toFixed(2)
      return `${ratio}x`
    },
    improvementText() {
      if (!this.compareResult) return ''
      return this.compareResult.improvement
    }
  },
  async mounted() {
    await this.checkMineruStatus()
  },
  methods: {
    async checkMineruStatus() {
      try {
        const status = await getMineruStatus()
        this.mineruStatus = {
          available: status.available,
          message: status.message
        }
      } catch (err) {
        this.mineruStatus = {
          available: false,
          message: '无法连接服务器'
        }
      }
    },
    handleFileSelect(event) {
      const file = event.target.files[0]
      if (file) {
        this.processFile(file)
      }
    },
    handleDrop(event) {
      this.isDragOver = false
      const file = event.dataTransfer.files[0]
      if (file && file.type === 'application/pdf') {
        this.processFile(file)
      }
    },
    async processFile(file) {
      if (file.size > 50 * 1024 * 1024) {
        alert('文件大小不能超过 50MB')
        return
      }

      this.selectedFile = file
      this.loading = true
      this.loadingStatus = '正在上传文件...'
      this.rawTextReady = false
      this.parsedReady = false
      this.compareResult = null

      try {
        this.loadingStatus = '正在检测 PDF 类型...'
        const response = await compareParsingStream(file)

        // authFetch 返回 null 说明 token 刷新失败，用户已被踢出
        if (!response) return

        if (!response.ok) {
          throw new Error(`服务器错误: ${response.status}`)
        }

        await consumeSseResponse(response, {
          onDelta: (text) => {
            // consumeSseResponse 只处理 response 类型，自定义事件走 onEvent
          },
          onError: (msg) => {
            alert(`解析错误: ${msg}`)
          },
          onEvent: (evt) => {
            if (evt.type === 'status') {
              this.loadingStatus = evt.data.message
            } else if (evt.type === 'raw_text') {
              // 原始文本就绪，立即展示
              this.compareResult = {
                success: true,
                filename: file.filename || file.name,
                original_text: evt.data.text,
                mineru_text: '',
                original_stats: evt.data.stats,
                mineru_stats: { page_count: 0, table_count: 0, image_count: 0, total_chars: 0 },
                improvement: '',
                detection_info: evt.data.detection_info || '',
                parse_method: '',
                markdown_filename: ''
              }
              this.rawTextReady = true
              this.loadingStatus = '正在结构化解析...'
            } else if (evt.type === 'parsed') {
              // 结构化解析完成
              if (this.compareResult) {
                this.compareResult.mineru_text = evt.data.text
                this.compareResult.mineru_stats = evt.data.stats
                this.compareResult.parse_method = evt.data.parse_method
                this.compareResult.improvement = evt.data.improvement
                this.compareResult.markdown_filename = evt.data.markdown_filename
              }
              this.parsedReady = true
              this.loading = false
              this.loadingStatus = ''
            } else if (evt.type === 'error') {
              alert(`解析错误: ${evt.data.message}`)
              this.loading = false
              this.loadingStatus = ''
            }
          }
        })
      } catch (err) {
        console.error('解析失败:', err)
        alert(`解析失败: ${err.message}`)
        this.loading = false
        this.loadingStatus = ''
      }
    },
    resetCompare() {
      this.selectedFile = null
      this.compareResult = null
      this.activeTab = 'sideBySide'
      this.rawTextReady = false
      this.parsedReady = false
    },
    async downloadMarkdown() {
      if (!this.compareResult) return

      const mdFilename = this.compareResult.markdown_filename
      if (!mdFilename) {
        alert('Markdown 文件未生成，无法下载')
        return
      }

      try {
        const res = await fetch(`/api/preview/markdown/${encodeURIComponent(mdFilename)}`)
        if (!res.ok) throw new Error('下载失败')
        const blob = await res.blob()
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = mdFilename
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
      } catch (err) {
        console.error('下载失败:', err)
        alert('下载失败: ' + err.message)
      }
    }
  }
}
</script>

<style scoped>
.pdf-compare-container {
  width: 100%;
  box-sizing: border-box;
  padding: var(--space-lg);
}

.compare-header {
  text-align: center;
  margin-bottom: var(--space-lg);
}

.compare-header h2 {
  margin: 0 0 var(--space-xs) 0;
  font-family: var(--font-display);
  color: var(--text-primary);
  font-size: 1.5rem;
}

.subtitle {
  color: var(--text-secondary);
  margin: 0;
}

/* Upload */
.upload-section { margin-bottom: var(--space-md); }

.upload-zone {
  border: 2px dashed var(--border-color);
  border-radius: var(--radius-lg);
  padding: var(--space-lg) var(--space-lg);
  text-align: center;
  background: var(--bg-tertiary);
  transition: all var(--transition-normal);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-md);
  flex-wrap: wrap;
}

.upload-zone.drag-over {
  border-color: var(--accent-primary);
  background: var(--bg-secondary);
  box-shadow: var(--shadow-glow, 0 0 12px rgba(0,0,0,0.06));
}

.upload-icon { font-size: 1.8rem; }

.upload-zone p { margin: 0; color: var(--text-secondary); font-size: 0.9rem; }

.upload-btn {
  display: inline-block;
  padding: 6px var(--space-md);
  background: var(--accent-primary);
  color: var(--text-inverse, #fff);
  border-radius: var(--radius-md);
  cursor: pointer;
  font-weight: 500;
  transition: all var(--transition-fast);
  font-size: 0.9rem;
}

.upload-btn:hover { opacity: 0.9; }

.file-hint { font-size: 0.8rem; color: var(--text-muted); }

.mineru-status {
  margin-top: var(--space-sm);
  padding: 8px var(--space-md);
  border-radius: var(--radius-md);
  background: rgba(191,135,0,0.08);
  border: 1px solid rgba(191,135,0,0.25);
  color: var(--accent-secondary, #b87333);
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: 0.85rem;
}

.status-icon { font-size: 1rem; }

/* Loading */
.loading-section { text-align: center; padding: 40px var(--space-lg); }

.loading-spinner {
  width: 44px;
  height: 44px;
  border: 3px solid var(--border-color);
  border-top-color: var(--accent-primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto var(--space-md);
}

.loading-spinner.small {
  width: 24px;
  height: 24px;
  border-width: 2px;
  margin: 0 auto var(--space-sm);
}

@keyframes spin { to { transform: rotate(360deg); } }

.loading-detail { color: var(--text-muted); font-size: 0.9rem; }

.loading-text { color: var(--accent-primary); font-style: italic; }

.pane-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 200px;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.stat-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-md) 0;
  color: var(--text-muted);
  font-size: 0.85rem;
}

/* Stats */
.stats-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-md);
  margin-bottom: var(--space-lg);
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-md);
  box-shadow: var(--shadow-sm);
  text-align: center;
  transition: all var(--transition-normal);
}

.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }

.stat-card h4 {
  margin: 0 0 var(--space-sm) 0;
  font-size: 0.9rem;
  color: var(--text-secondary);
  font-weight: 500;
}

.stat-card.original { border-top: 3px solid var(--text-muted); }
.stat-card.mineru { border-top: 3px solid var(--accent-primary); }
.stat-card.improvement { border-top: 3px solid var(--accent-success); }

.stat-value {
  font-size: 2.2rem;
  font-weight: 700;
  font-family: var(--font-mono);
  color: var(--text-primary);
  margin-bottom: 4px;
}

.stat-value.improvement-ratio { color: var(--accent-success); }

.stat-label {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-bottom: var(--space-xs);
}

.stat-detail {
  font-size: 0.8rem;
  color: var(--text-secondary);
  line-height: 1.6;
}

/* Tabs */
.preview-tabs {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  width: 100%;
  box-sizing: border-box;
}

.tabs-header {
  display: flex;
  border-bottom: 1px solid var(--border-subtle);
}

.tabs-header button {
  flex: 1;
  padding: 12px var(--space-md);
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 0.9rem;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
  font-family: var(--font-body);
}

.tabs-header button.active {
  color: var(--accent-primary);
  border-bottom: 2px solid var(--accent-primary);
  margin-bottom: -1px;
}

/* Side by side */
.side-by-side {
  display: grid;
  grid-template-columns: 1fr 1fr;
  min-height: 500px;
  width: 100%;
}

.preview-pane {
  border-right: 1px solid var(--border-subtle);
  min-width: 0;
}
.preview-pane:last-child { border-right: none; }

.pane-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px var(--space-md);
  background: var(--bg-tertiary);
  border-bottom: 1px solid var(--border-subtle);
}

.pane-header h4 { margin: 0; font-size: 0.9rem; color: var(--text-primary); font-weight: 500; }
.char-count { font-size: 0.8rem; color: var(--text-muted); font-family: var(--font-mono); }

.pane-content {
  height: 450px;
  overflow-y: auto;
  padding: var(--space-md);
}

.pane-content pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 0.85rem;
  line-height: 1.6;
  font-family: var(--font-mono);
  color: var(--text-primary);
}

.pane-content.markdown-content { padding: 0; }

.mineru-only { height: 500px; }

/* Actions */
.action-buttons {
  display: flex;
  justify-content: center;
  gap: var(--space-sm);
  margin-top: var(--space-lg);
}

/* Features */
.features-section { margin-top: var(--space-2xl); }

.features-section h3 {
  text-align: center;
  font-family: var(--font-display);
  color: var(--text-primary);
  margin-bottom: var(--space-lg);
  font-size: 1.2rem;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-md);
}

.feature-item {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-lg) var(--space-md);
  text-align: center;
  box-shadow: var(--shadow-sm);
  transition: all var(--transition-normal);
}

.feature-item:hover { transform: translateY(-3px); box-shadow: var(--shadow-md); }

.feature-icon { font-size: 2rem; margin-bottom: var(--space-sm); }

.feature-item h4 {
  margin: 0 0 var(--space-xs) 0;
  color: var(--text-primary);
  font-size: 0.95rem;
}

.feature-item p {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-secondary);
  line-height: 1.5;
}

@media (max-width: 1200px) { .features-grid { grid-template-columns: repeat(2, 1fr); } }

@media (max-width: 768px) {
  .stats-cards { grid-template-columns: 1fr; }
  .side-by-side { grid-template-columns: 1fr; }
  .preview-pane { border-right: none; border-bottom: 1px solid var(--border-subtle); }
  .features-grid { grid-template-columns: 1fr; }
}
</style>
