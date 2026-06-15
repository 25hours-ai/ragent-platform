<template>
  <AppLayout>
    <div class="system-mgmt">
      <div class="page-header-section">
        <h1 class="page-title">系统管理</h1>
        <p class="page-desc">管理系统配置和用户权限</p>
      </div>

      <div class="content-wrapper">
        <!-- Left Sidebar -->
        <aside class="sidebar">
          <div class="sidebar-section">
            <h3 class="sidebar-label">系统管理</h3>
            <a v-for="(item, i) in menuItems" :key="i" class="menu-item" :class="{ active: activeMenu === i }" @click="activeMenu = i">
              <span class="menu-icon">{{ item.icon }}</span>
              <span>{{ item.label }}</span>
            </a>
          </div>
        </aside>

        <!-- Main Content -->
        <section class="main-content">
          <!-- Stats Grid -->
          <div class="stats-grid">
            <div class="stat-card" v-for="(s, i) in sysStats" :key="i">
              <div class="stat-header">
                <div>
                  <div class="stat-label">{{ s.label }}</div>
                  <div class="stat-value data-value">{{ s.value }}</div>
                </div>
                <div class="stat-icon-wrap" :class="s.iconClass">{{ s.icon }}</div>
              </div>
              <div class="stat-footer">
                <span class="stat-trend" :class="s.trendUp ? 'data-up' : 'data-down'">{{ s.trendUp ? '↑' : '↓' }} {{ s.trend }}</span>
                <span class="stat-compare">{{ s.compare }}</span>
              </div>
            </div>
          </div>

          <!-- Config Section -->
          <div class="config-card">
            <div class="card-header">
              <h2 class="card-title">系统配置</h2>
              <button class="btn btn-primary" @click="saveConfiguration">保存配置</button>
            </div>

            <div class="config-section">
              <h3 class="config-heading">基础设置</h3>
              <div class="form-group">
                <label class="form-label">系统名称</label>
                <input type="text" class="form-input" v-model="config.systemName" placeholder="请输入系统名称" />
              </div>
              <div class="form-group">
                <label class="form-label">系统描述</label>
                <textarea class="form-input" v-model="config.systemDescription" placeholder="请输入系统描述" rows="3"></textarea>
              </div>
              <div class="form-group">
                <label class="form-label">默认语言</label>
                <select class="form-input" v-model="config.defaultLanguage">
                  <option value="zh-CN">中文 (简体)</option>
                  <option value="en-US">English (US)</option>
                </select>
              </div>
            </div>

            <div class="config-section">
              <h3 class="config-heading">AI模型设置</h3>
              <div class="form-group">
                <label class="form-label">默认模型</label>
                <select class="form-input" v-model="config.defaultModel">
                  <option value="gpt-4">GPT-4</option>
                  <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                  <option value="llama2">Llama 2</option>
                  <option value="claude">Claude</option>
                </select>
              </div>
              <div class="form-group">
                <label class="form-label">最大上下文长度</label>
                <input type="number" class="form-input" v-model="config.maxContextLength" min="1000" max="100000" />
              </div>
              <div class="form-group">
                <label class="form-label">温度参数: <span class="data-value">{{ config.temperature }}</span></label>
                <input type="range" class="range-input" v-model="config.temperature" min="0" max="1" step="0.1" />
              </div>
            </div>

            <div class="config-section">
              <h3 class="config-heading">安全设置</h3>
              <div class="form-group">
                <label class="checkbox-label"><input type="checkbox" v-model="config.enable2FA" /> 启用两步验证</label>
              </div>
              <div class="form-group">
                <label class="checkbox-label"><input type="checkbox" v-model="config.enableSessionTimeout" /> 启用会话超时</label>
              </div>
              <div class="form-group" v-if="config.enableSessionTimeout">
                <label class="form-label">会话超时时间 (分钟)</label>
                <input type="number" class="form-input" v-model="config.sessionTimeout" min="1" max="1440" />
              </div>
            </div>

            <div class="config-section">
              <h3 class="config-heading">RAG 检索设置</h3>
              <div class="form-group">
                <label class="checkbox-label">
                  <input type="checkbox" v-model="config.kgEnabled" />
                  启用知识图谱增强检索
                </label>
                <p class="form-hint">开启后，智能问答会同时查询 Neo4j 知识图谱，为招股书相关问题提供结构化数据补充。关闭后仅使用向量检索。</p>
              </div>
            </div>
          </div>
        </section>

        <!-- Right Panel -->
        <aside class="right-panel">
          <div class="info-card">
            <h3 class="card-title">系统信息</h3>
            <div class="info-list">
              <div class="info-item" v-for="(info, i) in systemInfo" :key="i">
                <span class="info-label">{{ info.label }}</span>
                <span class="info-value data-value">{{ info.value }}</span>
              </div>
            </div>
          </div>

          <div class="info-card">
            <h3 class="card-title">最近活动</h3>
            <div class="activity-list">
              <div class="activity-item" v-for="(a, i) in activities" :key="i">
                <span class="activity-icon">{{ a.icon }}</span>
                <div class="activity-content">
                  <div class="activity-text">{{ a.text }}</div>
                  <div class="activity-meta">{{ a.user }} &middot; {{ a.time }}</div>
                </div>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </AppLayout>
</template>

<script>
import AppLayout from './AppLayout.vue'
import { authFetch } from '@/utils/auth'

export default {
  name: 'SystemManagement',
  components: { AppLayout },
  data() {
    return {
      activeMenu: 0,
      menuItems: [
        { icon: '⚙️', label: '系统配置' },
        { icon: '👥', label: '用户管理' },
        { icon: '📊', label: '系统监控' },
        { icon: '🔒', label: '权限管理' },
        { icon: '📝', label: '日志管理' },
      ],
      sysStats: [
        { label: '系统状态', value: '正常运行', icon: '✅', iconClass: 'icon-success', trend: '100%', trendUp: true, compare: '可用性' },
        { label: '在线用户', value: '42', icon: '👥', iconClass: 'icon-primary', trend: '5.2%', trendUp: true, compare: '较昨日' },
        { label: '今日请求', value: '1,246', icon: '📈', iconClass: 'icon-warning', trend: '12.5%', trendUp: true, compare: '较昨日' },
        { label: '存储使用', value: '68%', icon: '💾', iconClass: 'icon-danger', trend: '2.3%', trendUp: true, compare: '较昨日' },
      ],
      config: {
        systemName: 'RAGent',
        systemDescription: '智能金融问答与分析系统',
        defaultLanguage: 'zh-CN',
        defaultModel: 'gpt-4',
        maxContextLength: 8192,
        temperature: 0.7,
        enable2FA: true,
        enableSessionTimeout: true,
        sessionTimeout: 30,
        kgEnabled: false,
      },
      systemInfo: [
        { label: '版本', value: 'v2.4.2' },
        { label: '运行时间', value: '15天 6小时' },
        { label: '操作系统', value: 'Ubuntu 20.04' },
        { label: '内存使用', value: '4.2 GB / 8 GB' },
        { label: 'CPU使用率', value: '32%' },
        { label: '磁盘空间', value: '128 GB / 256 GB' },
      ],
      activities: [
        { icon: '🔧', text: '更新了系统配置', user: 'Admin', time: '10分钟前' },
        { icon: '👤', text: '添加了新用户', user: 'Manager', time: '1小时前' },
        { icon: '🔒', text: '修改了权限设置', user: 'Admin', time: '3小时前' },
        { icon: '🔄', text: '系统重启完成', user: 'System', time: '1天前' },
      ],
    }
  },
  async mounted() {
    await this.loadSettings()
  },
  methods: {
    async loadSettings() {
      try {
        const result = await authFetch('/api/settings/settings')
        if (result && result.success) {
          this.config.kgEnabled = result.data.kg_enabled
        }
      } catch (error) {
        console.error('加载系统设置失败:', error)
      }
    },
    async saveConfiguration() {
      try {
        const result = await authFetch('/api/settings/settings', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ kg_enabled: this.config.kgEnabled })
        })
        if (result && result.success) {
          alert('配置已保存成功！')
        } else {
          alert('保存失败: ' + (result.message || '未知错误'))
        }
      } catch (error) {
        console.error('保存系统设置失败:', error)
        alert('保存失败，请检查网络连接')
      }
    }
  }
}
</script>

<style scoped>
.system-mgmt {
  max-width: 1400px;
  margin: 0 auto;
  padding: var(--space-lg);
}

.page-header-section { margin-bottom: var(--space-xl); }
.page-title {
  font-family: var(--font-display);
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0 0 var(--space-xs) 0;
}
.page-desc { color: var(--text-secondary); font-size: 0.9rem; margin: 0; }

.content-wrapper {
  display: grid;
  grid-template-columns: 220px 1fr 280px;
  gap: var(--space-lg);
}

/* Sidebar */
.sidebar {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-md);
  height: fit-content;
  position: sticky;
  top: 72px;
}

.sidebar-label {
  font-size: 0.7rem;
  font-family: var(--font-mono);
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 1.5px;
  margin: 0 0 var(--space-sm) 0;
  font-weight: 600;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 0.85rem;
  transition: all var(--transition-fast);
  text-decoration: none;
}
.menu-item:hover { background: var(--bg-tertiary); color: var(--text-primary); }
.menu-item.active { background: var(--accent-primary); color: var(--text-inverse); }
.menu-icon { width: 20px; text-align: center; }

/* Stats Grid */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-md);
  margin-bottom: var(--space-lg);
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-md);
  box-shadow: var(--shadow-sm);
  transition: all var(--transition-normal);
}
.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); }

.stat-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: var(--space-sm); }
.stat-label { color: var(--text-secondary); font-size: 0.8rem; margin-bottom: 2px; }
.stat-value { font-size: 1.4rem; font-weight: 700; color: var(--text-primary); }
.stat-icon-wrap { width: 40px; height: 40px; border-radius: var(--radius-md); display: flex; align-items: center; justify-content: center; font-size: 1.2rem; }
.icon-primary { background: rgba(9,105,218,0.1); }
.icon-success { background: rgba(26,127,55,0.1); }
.icon-warning { background: rgba(191,135,0,0.1); }
.icon-danger { background: rgba(207,34,46,0.1); }

.stat-footer { display: flex; align-items: center; gap: var(--space-sm); padding-top: var(--space-sm); border-top: 1px solid var(--border-subtle); font-size: 0.75rem; }
.stat-trend { font-weight: 600; font-family: var(--font-mono); }
.stat-compare { color: var(--text-muted); }

/* Config Card */
.config-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  box-shadow: var(--shadow-sm);
}

.card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-lg); }
.card-title { font-family: var(--font-display); font-size: 1.1rem; font-weight: 600; color: var(--text-primary); margin: 0; }

.config-section { margin-bottom: var(--space-lg); padding-bottom: var(--space-lg); border-bottom: 1px solid var(--border-subtle); }
.config-section:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
.config-heading { font-size: 0.95rem; font-weight: 600; color: var(--text-primary); margin: 0 0 var(--space-md) 0; }

.checkbox-label {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  cursor: pointer;
  font-size: 0.9rem;
  color: var(--text-primary);
}
.checkbox-label input[type="checkbox"] { accent-color: var(--accent-primary); }

.form-hint {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: var(--space-xs) 0 0 0;
  line-height: 1.5;
}

.range-input {
  width: 100%;
  accent-color: var(--accent-primary);
}

/* Right Panel */
.right-panel { display: flex; flex-direction: column; gap: var(--space-md); }

.info-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-md);
  box-shadow: var(--shadow-sm);
}
.info-card .card-title { margin-bottom: var(--space-md); }

.info-list { display: flex; flex-direction: column; gap: 2px; }
.info-item {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-subtle);
  font-size: 0.85rem;
}
.info-item:last-child { border-bottom: none; }
.info-label { color: var(--text-secondary); }
.info-value { font-weight: 500; color: var(--text-primary); }

.activity-list { display: flex; flex-direction: column; gap: 8px; }
.activity-item {
  display: flex;
  gap: 10px;
  padding: 8px;
  border-radius: var(--radius-sm);
  transition: background var(--transition-fast);
}
.activity-item:hover { background: var(--bg-tertiary); }
.activity-icon { font-size: 1rem; flex-shrink: 0; }
.activity-content { flex: 1; }
.activity-text { font-size: 0.85rem; color: var(--text-primary); margin-bottom: 2px; }
.activity-meta { font-size: 0.75rem; color: var(--text-muted); }

@media (max-width: 1200px) {
  .content-wrapper { grid-template-columns: 1fr; }
  .sidebar, .right-panel { display: none; }
}
@media (max-width: 768px) {
  .stats-grid { grid-template-columns: 1fr; }
}
</style>
