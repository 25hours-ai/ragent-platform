<template>
  <div class="pdf-compare-container">
    <div class="compare-header">
      <h2>PDF 解析效果对比</h2>
      <p class="subtitle">上传 PDF 文件，对比原始解析与 MinerU 解析效果</p>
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

      <!-- MinerU 状态 -->
      <div class="mineru-status" :class="{ 'available': mineruStatus.available }">
        <span class="status-icon">{{ mineruStatus.available ? '✅' : '⚠️' }}</span>
        <span>{{ mineruStatus.message }}</span>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-section">
      <div class="loading-spinner"></div>
      <p>正在解析文件，请稍候...</p>
      <p class="loading-detail">{{ loadingStatus }}</p>
    </div>

    <!-- 对比结果 -->
    <div v-else-if="compareResult" class="compare-result">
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
          <h4>MinerU 解析</h4>
          <div class="stat-value">{{ compareResult.mineru_stats.page_count }}</div>
          <div class="stat-label">总页数</div>
          <div class="stat-detail">
            表格数: {{ compareResult.mineru_stats.table_count }}<br>
            图片数: {{ compareResult.mineru_stats.image_count }}<br>
            字符数: {{ compareResult.mineru_stats.total_chars.toLocaleString() }}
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
            MinerU 效果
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
              <h4>MinerU 解析 (Markdown)</h4>
              <span class="char-count">{{ compareResult.mineru_text.length }} 字符</span>
            </div>
            <div class="pane-content markdown-content">
              <MarkdownPreview 
                :content="compareResult.mineru_text" 
                :filename="selectedFile?.name || 'document'"
              />
            </div>
          </div>
        </div>

        <!-- MinerU 单独展示 -->
        <div v-show="activeTab === 'minerU'" class="mineru-only">
          <MarkdownPreview 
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
</template>

<script>
import MarkdownPreview from './MarkdownPreview.vue'
import { getMineruStatus, compareParsing, parsePdfPreview } from '@/api/preview.js'

export default {
  name: 'PdfMineruCompare',
  components: {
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
      activeTab: 'sideBySide'
    }
  },
  computed: {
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
      
      try {
        this.loadingStatus = '正在进行解析对比...'
        const result = await compareParsing(file)
        this.compareResult = result
        this.activeTab = 'sideBySide'
      } catch (err) {
        console.error('解析失败:', err)
        alert(`解析失败: ${err.message}`)
      } finally {
        this.loading = false
        this.loadingStatus = ''
      }
    },
    resetCompare() {
      this.selectedFile = null
      this.compareResult = null
      this.activeTab = 'sideBySide'
    },
    downloadMarkdown() {
      if (!this.compareResult) return
      
      const content = this.compareResult.mineru_text
      const blob = new Blob([content], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${this.selectedFile?.name?.replace('.pdf', '') || 'document'}_mineru.md`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    }
  }
}
</script>

<style scoped>
.pdf-compare-container {
  max-width: 1400px;
  margin: 0 auto;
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
.upload-section { margin-bottom: var(--space-lg); }

.upload-zone {
  border: 2px dashed var(--border-color);
  border-radius: var(--radius-lg);
  padding: 50px var(--space-lg);
  text-align: center;
  background: var(--bg-tertiary);
  transition: all var(--transition-normal);
}

.upload-zone.drag-over {
  border-color: var(--accent-primary);
  background: var(--bg-secondary);
  box-shadow: var(--shadow-glow, 0 0 12px rgba(0,0,0,0.06));
}

.upload-icon { font-size: 3rem; margin-bottom: var(--space-sm); }

.upload-zone p { margin: var(--space-xs) 0; color: var(--text-secondary); }

.upload-btn {
  display: inline-block;
  padding: 10px var(--space-lg);
  background: var(--accent-primary);
  color: var(--text-inverse, #fff);
  border-radius: var(--radius-md);
  cursor: pointer;
  font-weight: 500;
  margin: var(--space-sm) 0;
  transition: all var(--transition-fast);
}

.upload-btn:hover { opacity: 0.9; }

.file-hint { font-size: 0.85rem; color: var(--text-muted); }

.mineru-status {
  margin-top: var(--space-sm);
  padding: 10px var(--space-md);
  border-radius: var(--radius-md);
  background: rgba(191,135,0,0.08);
  border: 1px solid rgba(191,135,0,0.25);
  color: var(--accent-secondary, #b87333);
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: 0.9rem;
}

.mineru-status.available {
  background: rgba(26,127,55,0.08);
  border-color: rgba(26,127,55,0.25);
  color: var(--accent-success);
}

.status-icon { font-size: 1.1rem; }

/* Loading */
.loading-section { text-align: center; padding: 60px var(--space-lg); }

.loading-spinner {
  width: 44px;
  height: 44px;
  border: 3px solid var(--border-color);
  border-top-color: var(--accent-primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto var(--space-md);
}

@keyframes spin { to { transform: rotate(360deg); } }

.loading-detail { color: var(--text-muted); font-size: 0.9rem; }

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
}

.preview-pane { border-right: 1px solid var(--border-subtle); }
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
