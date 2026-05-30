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
  background: #fafbfc;
  border-radius: 8px;
  border: 1px solid #e1e5e9;
  overflow: hidden;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: white;
  border-bottom: 1px solid #e1e5e9;
}

.preview-header h3 {
  margin: 0;
  font-size: 1rem;
  color: #2c3e50;
}

.preview-actions {
  display: flex;
  gap: 8px;
}

.btn-icon {
  width: 32px;
  height: 32px;
  border: 1px solid #e1e5e9;
  border-radius: 6px;
  background: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  transition: all 0.2s;
}

.btn-icon:hover {
  background: #f5f6f7;
  border-color: #1976d2;
}

.preview-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.preview-content.fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 1000;
  padding: 30px;
  background: #fafbfc;
}

.markdown-body {
  font-size: 0.95rem;
  line-height: 1.7;
  color: #24292e;
}

.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3) {
  margin-top: 24px;
  margin-bottom: 16px;
  font-weight: 600;
  line-height: 1.25;
  border-bottom: 1px solid #eaecef;
  padding-bottom: 8px;
}

.markdown-body :deep(h1) { font-size: 2em; }
.markdown-body :deep(h2) { font-size: 1.5em; }
.markdown-body :deep(h3) { font-size: 1.25em; }

.markdown-body :deep(p) {
  margin-bottom: 16px;
}

.markdown-body :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 16px 0;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid #dfe2e5;
  padding: 8px 12px;
  text-align: left;
}

.markdown-body :deep(th) {
  background: #f6f8fa;
  font-weight: 600;
}

.markdown-body :deep(code) {
  background: #f6f8fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Monaco', 'Menlo', monospace;
  font-size: 0.9em;
}

.markdown-body :deep(pre) {
  background: #f6f8fa;
  padding: 16px;
  border-radius: 6px;
  overflow-x: auto;
}

.markdown-body :deep(pre code) {
  background: transparent;
  padding: 0;
}

.markdown-body :deep(blockquote) {
  border-left: 4px solid #dfe2e5;
  padding-left: 16px;
  margin: 16px 0;
  color: #6a737d;
}

.markdown-body :deep(img) {
  max-width: 100%;
  height: auto;
  border-radius: 6px;
}

.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid #e1e5e9;
  margin: 24px 0;
}

.markdown-body :deep(.empty-hint) {
  color: #6c757d;
  text-align: center;
  padding: 40px;
  font-style: italic;
}

.copy-toast {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  background: #27AE60;
  color: white;
  padding: 10px 20px;
  border-radius: 6px;
  font-size: 0.9rem;
  animation: fadeInOut 2s ease;
}
</style>
