<template>
  <div class="panel-card">
    <div class="panel-header">
      <h3 class="panel-title">统计信息</h3>
      <button class="btn-icon" @click="$emit('refresh')" title="刷新">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
      </button>
    </div>

    <div class="stats-grid">
      <div class="stat-mini" v-for="(s, i) in statItems" :key="i">
        <div class="stat-mini-value data-value">{{ s.value }}</div>
        <div class="stat-mini-label">{{ s.label }}</div>
      </div>
    </div>

    <div class="panel-section">
      <h4 class="section-title">最近活动</h4>
      <div class="activity-list">
        <div v-if="recentActivities.length === 0" class="empty-activity">暂无活动记录</div>
        <div v-for="(a, i) in recentActivities" :key="i" class="activity-item">
          <span class="activity-icon">{{ a.icon }}</span>
          <div class="activity-content">
            <div class="activity-text">{{ a.text }}</div>
            <div class="activity-time">{{ a.time }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'StatisticsPanel',
  props: {
    stats: { type: Object, default: () => ({ total: 0, indexed: 0, processing: 0, totalSizeFormatted: '0 Bytes' }) },
    recentActivities: { type: Array, default: () => [] }
  },
  emits: ['refresh'],
  computed: {
    statItems() {
      return [
        { value: this.stats.total, label: '总文档数' },
        { value: this.stats.indexed, label: '已索引' },
        { value: this.stats.processing, label: '处理中' },
        { value: this.stats.totalSizeFormatted, label: '总大小' },
      ]
    }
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
  height: fit-content;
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

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-sm);
  margin-bottom: var(--space-lg);
}

.stat-mini {
  text-align: center;
  padding: 14px;
  border-radius: var(--radius-md);
  background: var(--bg-tertiary);
  transition: all var(--transition-fast);
}
.stat-mini:hover { transform: translateY(-2px); box-shadow: var(--shadow-sm); }

.stat-mini-value {
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--accent-primary);
  margin-bottom: 2px;
}

.stat-mini-label {
  color: var(--text-secondary);
  font-size: 0.8rem;
}

.panel-section {
  border-top: 1px solid var(--border-subtle);
  padding-top: var(--space-md);
}

.section-title {
  margin: 0 0 var(--space-sm) 0;
  color: var(--text-primary);
  font-size: 0.95rem;
  font-weight: 600;
}

.activity-list { display: flex; flex-direction: column; gap: 10px; }

.activity-item {
  display: flex;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-sm);
  background: var(--bg-tertiary);
  transition: background var(--transition-fast);
}
.activity-item:hover { background: var(--border-subtle); }

.activity-icon { font-size: 1rem; align-self: flex-start; width: 20px; text-align: center; }
.activity-content { flex: 1; }
.activity-text { margin-bottom: 2px; color: var(--text-primary); font-size: 0.85rem; }
.activity-time { font-size: 0.75rem; color: var(--text-muted); }

.empty-activity { text-align: center; padding: 30px; color: var(--text-muted); font-size: 0.85rem; }

@media (max-width: 480px) { .stats-grid { grid-template-columns: 1fr; } }
</style>
