<template>
  <div class="markdown-preview">
    <div class="preview-header">
      <h3>Markdown 预览</h3>
      <div class="preview-actions">
        <button class="btn-icon" @click="toggleFullscreen" :title="isFullscreen ? '退出全屏' : '全屏'">
          {{ isFullscreen ? '⊠' : '⛶' }}
        </button>
        <button class="btn-icon" @click="copyContent" title="复制内容">
          📋
        </button>
        <button class="btn-icon" @click="downloadMarkdown" title="下载 Markdown">
          ⬇️
        </button>
      </div>
    </div>
    
    <div class="preview-content" :class="{ 'fullscreen': isFullscreen }">
      <div class="markdown-body" v-html="renderedContent"></div>
    </div>
    
    <div v-if="copied" class="copy-toast">已复制到剪贴板</div>
  </div>
</template>

<script>
import { marked } from 'marked'

export default {
  name: 'MarkdownPreview',
  props: {
    content: {
      type: String,
      default: ''
    },
    filename: {
      type: String,
      default: 'document'
    }
  },
  data() {
    return {
      isFullscreen: false,
      copied: false
    }
  },
  computed: {
    renderedContent() {
      if (!this.content) return '<p class="empty-hint">暂无内容</p>'
      return marked(this.content, {
        breaks: true,
        gfm: true
      })
    }
  },
  methods: {
    toggleFullscreen() {
      this.isFullscreen = !this.isFullscreen
    },
    async copyContent() {
      try {
        await navigator.clipboard.writeText(this.content)
        this.copied = true
        setTimeout(() => {
          this.copied = false
        }, 2000)
      } catch (err) {
        console.error('复制失败:', err)
      }
    },
    downloadMarkdown() {
      const blob = new Blob([this.content], { type: 'text/markdown' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${this.filename.replace(/\.[^.]+$/, '')}.md`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    }
  }
}
</script>

<style scoped>
.markdown-preview {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--bg-secondary);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  overflow: hidden;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: var(--bg-card);
  border-bottom: 1px solid var(--border-subtle);
}

.preview-header h3 {
  margin: 0;
  font-size: 0.95rem;
  color: var(--text-primary);
  font-weight: 600;
}

.preview-actions { display: flex; gap: 6px; }

.btn-icon {
  width: 30px;
  height: 30px;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  background: var(--bg-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.9rem;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
}

.btn-icon:hover {
  border-color: var(--accent-primary);
  color: var(--accent-primary);
}

.preview-content {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-md);
}

.preview-content.fullscreen {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal);
  padding: var(--space-xl);
  background: var(--bg-secondary);
}

.markdown-body {
  font-size: 0.9rem;
  line-height: 1.7;
  color: var(--text-primary);
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
  font-weight: 600;
  line-height: 1.25;
  font-family: var(--font-display);
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 6px;
  color: var(--text-primary);
}

.markdown-body :deep(h1) { font-size: 1.8em; }
.markdown-body :deep(h2) { font-size: 1.4em; }
.markdown-body :deep(h3) { font-size: 1.15em; }

.markdown-body :deep(p) { margin-bottom: 12px; }

.markdown-body :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 12px 0;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid var(--border-subtle);
  padding: 8px 12px;
  text-align: left;
  font-size: 0.85rem;
}

.markdown-body :deep(th) {
  background: var(--bg-tertiary);
  font-weight: 600;
  color: var(--text-primary);
}

.markdown-body :deep(code) {
  background: var(--bg-tertiary);
  padding: 2px 6px;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 0.85em;
  color: var(--accent-primary);
}

.markdown-body :deep(pre) {
  background: var(--bg-tertiary);
  padding: 14px;
  border-radius: var(--radius-md);
  overflow-x: auto;
  border: 1px solid var(--border-subtle);
}

.markdown-body :deep(pre code) {
  background: transparent;
  padding: 0;
  color: var(--text-primary);
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--accent-primary);
  padding-left: 14px;
  margin: 12px 0;
  color: var(--text-secondary);
}

.markdown-body :deep(img) {
  max-width: 100%;
  height: auto;
  border-radius: var(--radius-md);
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid var(--border-subtle);
  margin: 20px 0;
}

.markdown-body :deep(.empty-hint) {
  color: var(--text-muted);
  text-align: center;
  padding: 40px;
  font-style: italic;
}

.copy-toast {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  background: var(--accent-success);
  color: #fff;
  padding: 8px 18px;
  border-radius: var(--radius-md);
  font-size: 0.85rem;
  z-index: var(--z-toast);
  animation: fadeInOut 2s ease;
}
</style>
