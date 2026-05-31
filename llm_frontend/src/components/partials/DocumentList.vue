<template>
  <div class="panel-card">
    <div class="panel-header">
      <h3 class="panel-title">文档列表</h3>
      <select class="filter-select form-input" v-model="localFilterType" @change="handleFilterChange">
        <option value="all">全部类型</option>
        <option value="pdf">PDF</option>
        <option value="docx">Word</option>
        <option value="xlsx">Excel</option>
        <option value="csv">CSV</option>
        <option value="txt">文本</option>
        <option value="md">Markdown</option>
      </select>
    </div>

    <div class="documents-list">
      <div v-if="loading" class="loading-container">
        <div class="loading-spinner"></div>
        <span>加载中...</span>
      </div>

      <div v-else-if="documents.length === 0" class="empty-state">
        <div class="empty-icon">📚</div>
        <p>暂无文档</p>
        <span>点击"上传文档"按钮添加新文档</span>
      </div>

      <div v-else class="document-items">
        <div v-for="doc in documents" :key="doc.filename" class="document-item">
          <div class="document-info">
            <div class="document-icon">{{ doc.icon }}</div>
            <div class="document-details">
              <h4>{{ doc.filename }}</h4>
              <div class="document-meta">
                <span class="meta-item">{{ doc.sizeFormatted }}</span>
                <span class="meta-item">{{ doc.modifiedTimeFormatted }}</span>
                <span class="meta-item" :class="'status-' + doc.status">{{ getStatusText(doc.status) }}</span>
              </div>
            </div>
          </div>
          <div class="document-actions">
            <button class="btn-icon" @click="$emit('viewDocument', doc)" title="查看">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn-icon" @click="$emit('editDocument', doc)" title="编辑">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button class="btn-icon btn-icon--danger" @click="$emit('deleteDocument', doc)" title="删除">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'DocumentList',
  props: {
    documents: { type: Array, default: () => [] },
    loading: { type: Boolean, default: false },
    filterType: { type: String, default: 'all' }
  },
  emits: ['filterChange', 'viewDocument', 'editDocument', 'deleteDocument'],
  data() { return { localFilterType: this.filterType } },
  watch: { filterType(v) { this.localFilterType = v } },
  methods: {
    handleFilterChange() { this.$emit('filterChange', this.localFilterType) },
    getStatusText(s) { return { indexed: '已索引', processing: '索引中', error: '索引失败', not_indexed: '未索引' }[s] || s }
  }
}
</script>

<style scoped>
.panel-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-sm);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-md);
}

.panel-title {
  font-family: var(--font-display);
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.filter-select {
  padding: 6px 10px;
  font-size: 0.85rem;
  min-width: 120px;
}

.documents-list { display: flex; flex-direction: column; gap: var(--space-sm); }

.document-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  transition: all var(--transition-fast);
}
.document-item:hover {
  border-color: var(--accent-primary);
  box-shadow: var(--shadow-sm);
}

.document-info { display: flex; align-items: center; gap: 14px; flex: 1; min-width: 0; }
.document-icon { font-size: 1.8rem; flex-shrink: 0; }
.document-details { min-width: 0; }
.document-details h4 {
  margin: 0 0 6px 0;
  color: var(--text-primary);
  font-size: 0.9rem;
  font-weight: 500;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.document-meta { display: flex; gap: 12px; flex-wrap: wrap; }
.meta-item { font-size: 0.8rem; color: var(--text-muted); }
.status-indexed { color: var(--accent-success); font-weight: 500; }
.status-processing { color: var(--accent-warning); font-weight: 500; }
.status-error { color: var(--accent-danger); font-weight: 500; }

.document-actions { display: flex; gap: 6px; flex-shrink: 0; }

.btn-icon {
  width: 32px; height: 32px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  background: var(--bg-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
}
.btn-icon:hover { border-color: var(--accent-primary); color: var(--accent-primary); }
.btn-icon--danger:hover { border-color: var(--accent-danger); color: var(--accent-danger); }

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
  color: var(--text-secondary);
}

.loading-spinner {
  border: 3px solid var(--border-subtle);
  border-top: 3px solid var(--accent-primary);
  border-radius: 50%;
  width: 28px;
  height: 28px;
  animation: spin 1s linear infinite;
  margin-bottom: 10px;
}
@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 60px 20px;
  text-align: center;
  color: var(--text-secondary);
}
.empty-icon { font-size: 3rem; margin-bottom: 12px; }
.empty-state p { font-size: 1.1rem; margin: 0 0 6px 0; color: var(--text-primary); }
.empty-state span { font-size: 0.85rem; }

@media (max-width: 768px) {
  .document-item { flex-direction: column; align-items: flex-start; gap: 12px; }
  .document-actions { align-self: flex-end; }
  .document-details h4 { max-width: 100%; }
}
</style>
