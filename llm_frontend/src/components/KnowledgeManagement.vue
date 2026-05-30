<template>
  <div class="app-container">
    <Header />
    <main class="main-container">
      <div class="knowledge-container">
        <PageHeader
          title="知识库管理"
          description="上传文档并建立向量索引，供智能问答检索使用"
        />

        <div v-if="toast.message" :class="['toast', toast.type]">
          {{ toast.message }}
        </div>

        <ActionsBar
          :search-query="searchQuery"
          @update:search-query="searchQuery = $event"
          @search="handleSearch"
          @upload-click="triggerUpload"
        />

        <input
          ref="fileInput"
          type="file"
          class="hidden-input"
          accept=".pdf,.txt,.doc,.docx,.md,.markdown,.ppt,.pptx,.xls,.xlsx,.csv"
          @change="handleFileSelected"
        />
        <input
          ref="editFileInput"
          type="file"
          class="hidden-input"
          accept=".pdf,.txt,.doc,.docx,.md,.markdown,.ppt,.pptx,.xls,.xlsx,.csv"
          @change="handleEditFileSelected"
        />

        <div class="content-grid">
          <DocumentList
            :documents="filteredDocuments"
            :loading="loading"
            :filter-type="filterType"
            @filter-change="filterType = $event"
            @view-document="handleViewDocument"
            @edit-document="handleEditDocument"
            @delete-document="handleDeleteDocument"
          />

          <StatisticsPanel
            :stats="stats"
            :recent-activities="recentActivities"
            @refresh="loadDocuments"
          />
        </div>
      </div>
    </main>

    <DocumentDialog
      :visible="uploadDialogVisible"
      title="上传文档"
      :show-confirm="false"
      confirm-text="关闭"
      @close="uploadDialogVisible = false"
      @cancel="uploadDialogVisible = false"
    >
      <p v-if="uploading" class="dialog-hint">正在上传并建立索引，请稍候…</p>
      <p v-else class="dialog-hint">
        支持 PDF、Word、Excel、TXT、Markdown 等格式。上传后将写入向量库。
      </p>
    </DocumentDialog>
  </div>
</template>

<script>
import Header from './Header.vue'
import PageHeader from './partials/PageHeader.vue'
import ActionsBar from './partials/ActionsBar.vue'
import DocumentList from './partials/DocumentList.vue'
import StatisticsPanel from './partials/StatisticsPanel.vue'
import DocumentDialog from './partials/DocumentDialog.vue'
import {
  listDocuments,
  searchDocuments,
  uploadDocument,
  deleteDocument,
  updateDocument,
} from '@/api/knowledge'

const EXT_ICONS = {
  '.pdf': '📄',
  '.doc': '📝',
  '.docx': '📝',
  '.xls': '📊',
  '.xlsx': '📊',
  '.csv': '📊',
  '.txt': '📃',
  '.md': '📃',
  '.markdown': '📃',
  '.ppt': '📑',
  '.pptx': '📑',
}

function formatSize(bytes) {
  if (!bytes && bytes !== 0) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function formatTime(ts) {
  if (!ts) return '-'
  const d = typeof ts === 'number' ? new Date(ts * 1000) : new Date(ts)
  return Number.isNaN(d.getTime()) ? '-' : d.toLocaleString()
}

function mapDocument(raw) {
  const ext = (raw.extension || '').toLowerCase()
  return {
    filename: raw.filename,
    extension: ext,
    size: raw.size,
    sizeFormatted: formatSize(raw.size),
    modifiedTimeFormatted: formatTime(raw.modified_time),
    status: raw.status || 'indexed',
    icon: EXT_ICONS[ext] || '📎',
  }
}

export default {
  name: 'KnowledgeManagement',
  components: {
    Header,
    PageHeader,
    ActionsBar,
    DocumentList,
    StatisticsPanel,
    DocumentDialog,
  },
  data() {
    return {
      documents: [],
      loading: false,
      uploading: false,
      searchQuery: '',
      filterType: 'all',
      searchMode: false,
      uploadDialogVisible: false,
      editingFilename: null,
      recentActivities: [],
      toast: { message: '', type: 'info' },
    }
  },
  computed: {
    filteredDocuments() {
      if (this.filterType === 'all') return this.documents
      const ext = this.filterType.startsWith('.')
        ? this.filterType
        : `.${this.filterType}`
      return this.documents.filter(
        (d) => d.extension === ext || d.extension === `.${this.filterType}`
      )
    },
    stats() {
      const total = this.documents.length
      const indexed = this.documents.filter((d) => d.status === 'indexed').length
      const processing = this.documents.filter((d) => d.status === 'processing').length
      const totalSize = this.documents.reduce((sum, d) => sum + (d.size || 0), 0)
      return {
        total,
        indexed,
        processing,
        totalSizeFormatted: formatSize(totalSize),
      }
    },
  },
  mounted() {
    this.loadDocuments()
  },
  methods: {
    showToast(message, type = 'info') {
      this.toast = { message, type }
      setTimeout(() => {
        if (this.toast.message === message) {
          this.toast = { message: '', type: 'info' }
        }
      }, 4000)
    },
    pushActivity(icon, text) {
      this.recentActivities.unshift({
        icon,
        text,
        time: '刚刚',
      })
      if (this.recentActivities.length > 8) {
        this.recentActivities.pop()
      }
    },
    async loadDocuments() {
      this.loading = true
      this.searchMode = false
      try {
        const res = await listDocuments(1, 100)
        const list = res.data?.documents || []
        this.documents = list.map(mapDocument)
      } catch (e) {
        console.error(e)
        this.showToast(e.message || '加载文档列表失败', 'error')
      } finally {
        this.loading = false
      }
    },
    async handleSearch() {
      const keyword = this.searchQuery.trim()
      if (!keyword) {
        await this.loadDocuments()
        return
      }
      this.loading = true
      this.searchMode = true
      try {
        const res = await searchDocuments(keyword)
        const list = res.data?.documents || []
        this.documents = list.map(mapDocument)
      } catch (e) {
        console.error(e)
        this.showToast(e.message || '搜索失败', 'error')
      } finally {
        this.loading = false
      }
    },
    triggerUpload() {
      this.uploadDialogVisible = true
      this.$refs.fileInput?.click()
    },
    async handleFileSelected(event) {
      const file = event.target.files?.[0]
      event.target.value = ''
      if (!file) {
        this.uploadDialogVisible = false
        return
      }
      this.uploading = true
      try {
        const res = await uploadDocument(file)
        const chunkCount = res.chunks
        const name = res.filename || file.name
        this.showToast(
          chunkCount != null
            ? `上传成功：${name}（${chunkCount} 个切片）`
            : `上传成功：${name}`,
          'success'
        )
        this.pushActivity(
          '📤',
          chunkCount != null
            ? `上传并索引了「${name}」，${chunkCount} 个切片`
            : `上传并索引了「${name}」`
        )
        await this.loadDocuments()
      } catch (e) {
        console.error(e)
        this.showToast(e.message || '上传失败', 'error')
      } finally {
        this.uploading = false
        this.uploadDialogVisible = false
      }
    },
    handleViewDocument(doc) {
      this.showToast(`「${doc.filename}」已索引，可在对话中检索引用`, 'info')
    },
    handleEditDocument(doc) {
      this.editingFilename = doc.filename
      this.$refs.editFileInput?.click()
    },
    async handleEditFileSelected(event) {
      const file = event.target.files?.[0]
      event.target.value = ''
      const filename = this.editingFilename
      this.editingFilename = null
      if (!file || !filename) return

      this.loading = true
      try {
        await updateDocument(filename, file)
        this.showToast(`已更新「${filename}」`, 'success')
        this.pushActivity('✏️', `更新了「${filename}」`)
        await this.loadDocuments()
      } catch (e) {
        console.error(e)
        this.showToast(e.message || '更新失败', 'error')
      } finally {
        this.loading = false
      }
    },
    async handleDeleteDocument(doc) {
      if (!confirm(`确定删除「${doc.filename}」？`)) return
      this.loading = true
      try {
        await deleteDocument(doc.filename)
        this.showToast(`已删除「${doc.filename}」`, 'success')
        this.pushActivity('🗑️', `删除了「${doc.filename}」`)
        await this.loadDocuments()
      } catch (e) {
        console.error(e)
        this.showToast(e.message || '删除失败', 'error')
      } finally {
        this.loading = false
      }
    },
  },
}
</script>

<style scoped>
.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.main-container {
  flex: 1;
  padding: 20px;
  background-color: #f5f7fa;
}

.knowledge-container {
  max-width: 1200px;
  margin: 0 auto;
}

.content-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 30px;
}

.hidden-input {
  display: none;
}

.toast {
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 0.95rem;
}

.toast.success {
  background: #e8f5e9;
  color: #2e7d32;
  border: 1px solid #c8e6c9;
}

.toast.error {
  background: #ffebee;
  color: #c62828;
  border: 1px solid #ffcdd2;
}

.toast.info {
  background: #e3f2fd;
  color: #1565c0;
  border: 1px solid #bbdefb;
}

.dialog-hint {
  margin: 0;
  color: #6c757d;
  line-height: 1.6;
}

@media (max-width: 768px) {
  .content-grid {
    grid-template-columns: 1fr;
  }
}
</style>
