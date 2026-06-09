<template>
  <AppLayout>
    <div class="dashboard">
      <div class="dashboard-header">
        <h1 class="page-title">数据看板</h1>
        <p class="page-desc">系统运行状态与市场概览</p>
      </div>

      <!-- Stats Grid -->
      <div class="stats-grid">
        <div class="stat-card" v-for="(stat, i) in stats" :key="i" :style="{ animationDelay: i * 80 + 'ms' }">
          <div class="stat-header">
            <div>
              <div class="stat-label">{{ stat.label }}</div>
              <div class="stat-value data-value">{{ stat.value }}</div>
            </div>
            <div class="stat-icon" :class="stat.iconClass">
              <span>{{ stat.icon }}</span>
            </div>
          </div>
          <div class="stat-footer">
            <span class="stat-trend" :class="stat.trendUp ? 'data-up' : 'data-down'">
              {{ stat.trendUp ? '↑' : '↓' }} {{ stat.trend }}
            </span>
            <span class="stat-compare">{{ stat.compare }}</span>
          </div>
        </div>
      </div>

      <!-- Market Overview -->
      <div class="panel-card">
        <div class="panel-header">
          <h3 class="panel-title">市场概览</h3>
          <a href="#" class="panel-link">查看全部</a>
        </div>
        <div class="market-list">
          <div class="market-item" v-for="(m, i) in markets" :key="i">
            <div class="market-info">
              <span class="market-name">{{ m.name }}</span>
              <span class="market-code data-value">{{ m.code }}</span>
            </div>
            <div class="market-price">
              <div class="price-value data-value">{{ m.price }}</div>
              <span class="price-change" :class="m.up ? 'data-up' : 'data-down'">
                {{ m.up ? '+' : '' }}{{ m.change }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </AppLayout>
</template>

<script>
import AppLayout from './AppLayout.vue'

export default {
  name: 'Dashboard',
  components: { AppLayout },
  data() {
    return {
      stats: [
        { label: '今日查询次数', value: '1,246', icon: '📊', iconClass: 'icon-primary', trend: '12.5%', trendUp: true, compare: '较昨日' },
        { label: '文档处理数', value: '89', icon: '📄', iconClass: 'icon-success', trend: '8.3%', trendUp: true, compare: '较昨日' },
        { label: '活跃用户', value: '423', icon: '👥', iconClass: 'icon-warning', trend: '5.2%', trendUp: true, compare: '较昨日' },
        { label: '系统响应时间', value: '0.8s', icon: '⚡', iconClass: 'icon-danger', trend: '15%', trendUp: false, compare: '优化提升' },
      ],
      markets: [
        { name: '上证指数', code: '000001.SH', price: '3,125.45', change: '1.23%', up: true },
        { name: '深证成指', code: '399001.SZ', price: '10,456.78', change: '0.89%', up: true },
        { name: '创业板指', code: '399006.SZ', price: '2,234.56', change: '-0.45%', up: false },
      ]
    }
  }
}
</script>

<style scoped>
.dashboard {
  width: 100%;
  padding: var(--space-lg) var(--space-xl);
  box-sizing: border-box;
}

.dashboard-header {
  margin-bottom: var(--space-xl);
}

.page-title {
  font-family: var(--font-display);
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: var(--space-xs);
}

.page-desc {
  color: var(--text-secondary);
  font-size: 0.9rem;
}

/* Stats Grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-md);
  margin-bottom: var(--space-xl);
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-sm);
  transition: all var(--transition-normal);
  animation: fadeInUp 0.4s ease both;
}
.stat-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-md), var(--shadow-glow);
}

.stat-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: var(--space-md);
}

.stat-label {
  color: var(--text-secondary);
  font-size: 0.85rem;
  margin-bottom: var(--space-xs);
}

.stat-value {
  font-size: 1.8rem;
  font-weight: 700;
  color: var(--text-primary);
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
}
.icon-primary { background: rgba(9, 105, 218, 0.1); }
.icon-success { background: rgba(26, 127, 55, 0.1); }
.icon-warning { background: rgba(191, 135, 0, 0.1); }
.icon-danger { background: rgba(207, 34, 46, 0.1); }

.stat-footer {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-top: var(--space-md);
  padding-top: var(--space-md);
  border-top: 1px solid var(--border-subtle);
  font-size: 0.8rem;
}

.stat-trend {
  font-weight: 600;
  font-family: var(--font-mono);
}

.stat-compare {
  color: var(--text-muted);
}

/* Market Panel */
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
}

.panel-link {
  color: var(--accent-primary);
  text-decoration: none;
  font-size: 0.85rem;
}
.panel-link:hover { text-decoration: underline; }

.market-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid var(--border-subtle);
}
.market-item:last-child { border-bottom: none; }

.market-info { display: flex; flex-direction: column; gap: 2px; }
.market-name { font-weight: 600; color: var(--text-primary); font-size: 0.9rem; }
.market-code { font-size: 0.75rem; color: var(--text-muted); }

.market-price { text-align: right; }
.price-value { font-size: 1.05rem; font-weight: 600; color: var(--text-primary); }
.price-change {
  font-size: 0.8rem;
  font-family: var(--font-mono);
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  margin-top: 2px;
  display: inline-block;
}
.data-up { color: var(--accent-success); background: rgba(26, 127, 55, 0.08); }
.data-down { color: var(--accent-danger); background: rgba(207, 34, 46, 0.08); }

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(16px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
