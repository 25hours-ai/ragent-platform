<template>
  <div class="actions-bar">
    <div class="search-box">
      <input
        type="text"
        :value="searchQuery"
        @input="$emit('update:searchQuery', $event.target.value)"
        placeholder="搜索知识库..."
        class="search-input"
        @keyup.enter="handleSearch"
      >
      <button class="search-btn" @click="handleSearch">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      </button>
    </div>
    <button class="btn btn-primary" @click="handleUploadClick">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
      上传文档
    </button>
  </div>
</template>

<script>
export default {
  name: 'ActionsBar',
  props: { searchQuery: { type: String, default: '' } },
  emits: ['search', 'uploadClick'],
  methods: {
    handleSearch() { this.$emit('search') },
    handleUploadClick() { this.$emit('uploadClick') }
  }
}
</script>

<style scoped>
.actions-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-xl);
  gap: var(--space-md);
}

.search-box {
  display: flex;
  flex: 1;
  max-width: 400px;
}

.search-input {
  flex: 1;
  padding: 10px 14px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md) 0 0 var(--radius-md);
  font-size: 0.9rem;
  font-family: var(--font-body);
  outline: none;
  background: var(--bg-input);
  color: var(--text-primary);
  transition: border-color var(--transition-fast);
}
.search-input:focus { border-color: var(--accent-primary); }
.search-input::placeholder { color: var(--text-muted); }

.search-btn {
  padding: 10px 16px;
  border: 1px solid var(--border-color);
  border-left: none;
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
  background: var(--bg-tertiary);
  cursor: pointer;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
  display: flex;
  align-items: center;
}
.search-btn:hover { background: var(--border-color); color: var(--text-primary); }

@media (max-width: 768px) {
  .actions-bar { flex-direction: column; align-items: stretch; }
  .search-box { max-width: none; }
}
</style>
