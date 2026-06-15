<template>
  <AppLayout>
    <div class="kg-page">
      <!-- 页面标题 -->
      <div class="kg-header">
        <h1 class="page-title">知识图谱</h1>
        <p class="page-desc">招股书实体关系可视化</p>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <div class="search-input-wrapper">
          <svg class="search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
          </svg>
          <input
            v-model="searchKeyword"
            class="search-input"
            placeholder="搜索公司名称..."
            @input="onSearchInput"
            @focus="onSearchFocus"
            @keydown.enter="selectFirstMatch"
          />
          <button v-if="searchKeyword" class="search-clear" @click="clearSearch">✕</button>
        </div>
        <!-- 搜索建议下拉 -->
        <div v-if="showSuggestions && suggestions.length" class="suggestions-dropdown">
          <div
            v-for="(s, i) in suggestions"
            :key="i"
            class="suggestion-item"
            :class="{ active: i === activeSuggestionIdx }"
            @click="selectCompany(s)"
            @mouseenter="activeSuggestionIdx = i"
          >
            <span class="suggestion-name">{{ s.name || s }}</span>
          </div>
        </div>
      </div>

      <!-- 主内容区 -->
      <div class="kg-main">
        <!-- 图谱画布 -->
        <div class="kg-canvas-panel">
          <div v-if="loading" class="kg-loading">
            <div class="spinner"></div>
            <span>加载图谱数据...</span>
          </div>
          <div v-else-if="!currentCompany" class="kg-placeholder">
            <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.3">
              <circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/>
              <circle cx="5" cy="18" r="2"/><circle cx="19" cy="18" r="2"/>
              <line x1="5" y1="8" x2="5" y2="16"/><line x1="19" y1="8" x2="19" y2="16"/>
              <line x1="7" y1="6" x2="17" y2="6"/><line x1="7" y1="18" x2="17" y2="18"/>
            </svg>
            <p>搜索并选择一个公司以查看其知识图谱</p>
          </div>
          <div v-else-if="graphError" class="kg-error">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.4">
              <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
            </svg>
            <p>{{ graphError }}</p>
            <button class="btn btn-sm btn-secondary" @click="fetchDetail(currentCompany)">重试</button>
          </div>
          <div v-else ref="graphContainer" class="graph-container" @click="onGraphClick"></div>
        </div>

        <!-- 详情面板 -->
        <div class="kg-detail-panel" :class="{ empty: !currentCompany }">
          <template v-if="currentCompany">
            <div class="detail-header">
              <h2 class="company-name">{{ currentCompany }}</h2>
              <span class="badge badge-count">
                {{ graphStats.total_nodes }} 节点 / {{ graphStats.total_relations }} 关系
              </span>
            </div>

            <div class="detail-section">
              <h3 class="section-title">实体分布</h3>
              <div class="entity-list">
                <div
                  v-for="item in entityBreakdown"
                  :key="item.type"
                  class="entity-item"
                  @click="focusEntityType(item.type)"
                >
                  <span class="entity-color" :style="{ background: item.color }"></span>
                  <span class="entity-label">{{ typeNameMap[item.type] || item.type }}</span>
                  <span class="entity-count">{{ item.count }}</span>
                </div>
              </div>
            </div>

            <div class="detail-section">
              <h3 class="section-title">关系类型</h3>
              <div class="relation-list">
                <div v-for="(targets, rtype) in relationsData" :key="rtype" class="relation-item">
                  <span class="relation-label">{{ rtype }}</span>
                  <span class="relation-targets">{{ targets.map(t => t.target_name).join('、') }}</span>
                </div>
              </div>
            </div>

            <div class="detail-actions">
              <button class="btn btn-secondary" @click="resetGraph">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <polyline points="1 4 1 10 7 10"/><polyline points="23 20 23 14 17 14"/>
                  <path d="M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15"/>
                </svg>
                重置视图
              </button>
            </div>
          </template>
          <div v-else class="detail-empty">
            <p>选择公司后显示详情</p>
          </div>
        </div>
      </div>
    </div>
  </AppLayout>
</template>

<script>
import { Network } from 'vis-network/standalone'
import { DataSet } from 'vis-data'
import AppLayout from './AppLayout.vue'
import { listCompanies, getCompanyDetail } from '@/api/graph'

// 实体类型 → 颜色映射（vis-network 使用 background/border 字段名）
const TYPE_COLORS = {
  CompanyName: { background: '#0969da', border: '#0550ae' },
  LegalRepresentative: { background: '#cf222e', border: '#a40e26' },
  ActualController: { background: '#bf8700', border: '#9a6b00' },
  Shareholder: { background: '#b87333', border: '#8b5622' },
  KeyExecutive: { background: '#8250df', border: '#6133b0' },
  Sponsor: { background: '#1a7f37', border: '#135c26' },
  LawFirm: { background: '#0550ae', border: '#033a7a' },
  AccountingFirm: { background: '#656d76', border: '#4b535a' },
  HistoricalCompany: { background: '#636c76', border: '#495057' },
  HoldingCompany: { background: '#bf3989', border: '#99276f' },
  Client: { background: '#2da44e', border: '#1f7a37' },
  Supplier: { background: '#d4a72c', border: '#aa811f' },
  Competitor: { background: '#cf222e', border: '#a40e26' },
  Product: { background: '#1a7f37', border: '#135c26' },
  StockCode: { background: '#0969da', border: '#0550ae' },
  RegisteredCapital: { background: '#6e44ff', border: '#5229cc' },
  default: { background: '#8c959f', border: '#656d76' }
}

// 实体类型中文映射
const TYPE_NAME_MAP = {
  CompanyName: '公司名称',
  StockCode: '股票代码',
  LegalRepresentative: '法定代表人',
  ActualController: '实际控制人',
  Shareholder: '股东',
  KeyExecutive: '高管',
  Sponsor: '保荐机构',
  LawFirm: '律所',
  AccountingFirm: '审计机构',
  HistoricalCompany: '历史公司',
  HoldingCompany: '控股公司',
  Client: '客户',
  Supplier: '供应商',
  Competitor: '竞争对手',
  Product: '产品',
  RegisteredCapital: '注册资本'
}

export default {
  name: 'KnowledgeGraph',
  components: { AppLayout },
  data() {
    return {
      // 搜索
      searchKeyword: '',
      suggestions: [],
      showSuggestions: false,
      activeSuggestionIdx: -1,
      // 图谱
      currentCompany: null,
      loading: false,
      relationsData: {},
      graphStats: { total_nodes: 0, total_relations: 0 },
      entityBreakdown: [],
      // vis-network 实例
      network: null,
      nodesDataset: null,
      edgesDataset: null,
      graphError: '',
      _kgTimer: null,
      // 常量
      typeNameMap: TYPE_NAME_MAP
    }
  },
  watch: {
    currentCompany(newVal) {
      if (this._kgTimer) { clearTimeout(this._kgTimer); this._kgTimer = null }
      if (newVal) {
        // 等待数据加载完成 + DOM 更新后再初始化 vis-network
        this._kgTimer = setTimeout(() => {
          this._kgTimer = null
          this.initGraph()
        }, 200)
      }
    }
  },
  mounted() {
    document.addEventListener('click', (e) => {
      if (!this.$el.querySelector('.search-input-wrapper')?.contains(e.target)) {
        this.showSuggestions = false
      }
    })
  },
  beforeUnmount() {
    if (this._kgTimer) { clearTimeout(this._kgTimer); this._kgTimer = null }
    if (this.network) {
      this.network.destroy()
      this.network = null
    }
  },
  methods: {
    // ── 搜索 ──
    async onSearchInput() {
      this.activeSuggestionIdx = -1
      if (!this.searchKeyword.trim()) {
        this.suggestions = []
        this.showSuggestions = false
        return
      }
      try {
        const res = await listCompanies(this.searchKeyword.trim(), 8)
        const companies = res.companies || res.data?.companies || []
        this.suggestions = companies.map(c => typeof c === 'string' ? c : (c.name || c.company))
        this.showSuggestions = this.suggestions.length > 0
      } catch {
        this.suggestions = []
        this.showSuggestions = false
      }
    },
    onSearchFocus() {
      if (this.suggestions.length) {
        this.showSuggestions = true
      }
    },
    selectFirstMatch() {
      if (this.activeSuggestionIdx >= 0 && this.activeSuggestionIdx < this.suggestions.length) {
        this.selectCompany(this.suggestions[this.activeSuggestionIdx])
      } else if (this.suggestions.length === 1) {
        this.selectCompany(this.suggestions[0])
      }
    },
    async selectCompany(name) {
      this.searchKeyword = typeof name === 'string' ? name : (name.name || name)
      this.showSuggestions = false
      this.currentCompany = typeof name === 'string' ? name : (name.name || name)
      await this.fetchDetail(this.currentCompany)
    },
    clearSearch() {
      if (this._kgTimer) { clearTimeout(this._kgTimer); this._kgTimer = null }
      this.searchKeyword = ''
      this.suggestions = []
      this.showSuggestions = false
      this.currentCompany = null
      this.relationsData = {}
      this.entityBreakdown = []
      this.graphStats = { total_nodes: 0, total_relations: 0 }
      this.graphError = ''
      if (this.network) {
        this.network.destroy()
        this.network = null
      }
    },

    // ── 数据获取 ──
    async fetchDetail(companyName) {
      this.loading = true
      this.graphError = ''
      try {
        const res = await getCompanyDetail(companyName)
        const data = res.data || res
        this.relationsData = data.relations || {}
        this.graphStats = {
          total_nodes: data.total_nodes || 0,
          total_relations: data.total_relations || 0
        }
        // 统计实体类型分布
        const typeCounts = {}
        for (const [rtype, targets] of Object.entries(this.relationsData)) {
          for (const t of targets) {
            const labels = t.target_labels || []
            const label = labels.find(l => l !== 'CompanyName') || labels[0] || 'Unknown'
            typeCounts[label] = (typeCounts[label] || 0) + 1
          }
        }
        this.entityBreakdown = Object.entries(typeCounts)
          .map(([type, count]) => ({ type, count }))
          .sort((a, b) => b.count - a.count)
      } catch (e) {
        console.error('[KG] 获取公司详情失败:', e)
        this.relationsData = {}
        this.entityBreakdown = []
        this.graphStats = { total_nodes: 0, total_relations: 0 }
        this.graphError = '获取图谱数据失败，请稍后重试。'
      } finally {
        this.loading = false
      }
    },

    // ── 图谱渲染 ──
    initGraph() {
      if (!this.currentCompany) return
      if (this._kgTimer) { clearTimeout(this._kgTimer); this._kgTimer = null }
      const container = this.$refs.graphContainer
      if (!container) {
        console.warn('[KG] graphContainer ref 不存在，150ms 后重试')
        this._kgTimer = setTimeout(() => this.initGraph(), 150)
        return
      }
      // 等待容器获得实际尺寸（vis-network 需要非零宽高）
      if (container.clientWidth === 0 || container.clientHeight === 0) {
        console.warn(`[KG] 容器尺寸为 ${container.clientWidth}x${container.clientHeight}，100ms 后重试`)
        this._kgTimer = setTimeout(() => this.initGraph(), 100)
        return
      }

      if (this.network) {
        this.network.destroy()
        this.network = null
      }

      const { nodes, edges } = this.buildGraphData()
      this.nodesDataset = new DataSet(nodes)
      this.edgesDataset = new DataSet(edges)

      const options = {
        nodes: {
          shape: 'dot',
          size: 20,
          font: { size: 14, face: 'PingFang SC, Microsoft YaHei, sans-serif', color: '#57606a' },
          borderWidth: 2,
          shadow: { enabled: false }
        },
        edges: {
          width: 1.5,
          color: { color: '#c0c6cf', opacity: 0.6 },
          arrows: { to: { enabled: true, scaleFactor: 0.6 } },
          font: { size: 11, face: 'PingFang SC, Microsoft YaHei, sans-serif', color: '#8c959f', align: 'middle' },
          smooth: { type: 'continuous' }
        },
        physics: {
          enabled: true,
          solver: 'forceAtlas2Based',
          forceAtlas2Based: {
            gravitationalConstant: -30,
            centralGravity: 0.005,
            springLength: 200,
            springConstant: 0.08,
            damping: 0.4
          },
          stabilization: { iterations: 200 }
        },
        interaction: {
          hover: true,
          tooltipDelay: 200,
          zoomView: true,
          dragView: true,
          navigationButtons: false,
          keyboard: { enabled: true, bindToWindow: false }
        },
        layout: { improvedLayout: true }
      }

      try {
        this.network = new Network(container, { nodes: this.nodesDataset, edges: this.edgesDataset }, options)
        this.graphError = ''

        this.network.on('click', (params) => {
          if (params.nodes.length) {
            const nodeId = params.nodes[0]
            const node = this.nodesDataset.get(nodeId)
            this.focusNode(nodeId, node && node.label)
          }
        })
      } catch (e) {
        console.error('[KG] 图谱初始化失败:', e)
        this.graphError = '图谱渲染失败: ' + (e.message || '未知错误')
        this.network = null
      }
    },

    buildGraphData() {
      const companyName = this.currentCompany
      const nodes = []
      const edges = []
      const existingNames = new Set()

      // 中心公司节点
      const cIdx = this._nodeId(companyName)
      nodes.push({
        id: cIdx,
        label: companyName,
        color: TYPE_COLORS.CompanyName,
        group: 'CompanyName',
        value: 30,
        font: { size: 16, bold: true, face: 'PingFang SC, Microsoft YaHei, sans-serif' }
      })
      existingNames.add(companyName)

      // 解析关系数据，构建节点和边
      for (const [rtype, targets] of Object.entries(this.relationsData)) {
        for (const t of targets) {
          const targetLabels = t.target_labels || []
          const targetLabel = targetLabels.find(l => l !== 'CompanyName') || targetLabels[0] || '默认'

          // 避免重复节点
          const nIdx = this._nodeId(t.target_name)
          if (!existingNames.has(t.target_name)) {
            const colors = TYPE_COLORS[targetLabel] || TYPE_COLORS.default
            nodes.push({
              id: nIdx,
              label: t.target_name,
              color: colors,
              group: targetLabel,
              value: 20,
              shape: 'dot'
            })
            existingNames.add(t.target_name)
          }

          edges.push({
            from: cIdx,
            to: nIdx,
            label: rtype,
            font: { align: 'horizontal' }
          })
        }
      }

      return { nodes, edges }
    },

    _nodeId(name) {
      return name
    },

    // ── 交互 ──
    focusNode(nodeId, label) {
      if (!this.network) return
      // 高亮选中节点
      this.nodesDataset.update({ id: nodeId, borderWidth: 3, borderWidthSelected: 4 })
      const allNodes = this.nodesDataset.getIds()
      for (const nid of allNodes) {
        if (nid !== nodeId) {
          this.nodesDataset.update({ id: nid, borderWidth: 2 })
        }
      }
    },

    focusEntityType(type) {
      if (!this.network || !this.nodesDataset) return
      const allNodes = this.nodesDataset.get()
      // 高亮匹配类型的节点
      for (const node of allNodes) {
        const colors = TYPE_COLORS[node.group] || TYPE_COLORS.default
        if (node.group === type) {
          this.nodesDataset.update({ id: node.id, color: colors, size: 25, borderWidth: 3 })
        } else if (node.group === 'CompanyName') {
          this.nodesDataset.update({ id: node.id, color: TYPE_COLORS.CompanyName, size: 30, borderWidth: 2 })
        } else {
          this.nodesDataset.update({ id: node.id, opacity: 0.3 })
        }
      }
    },

    resetGraph() {
      if (!this.network || !this.nodesDataset) return
      this.network.fit({ animation: { duration: 500, easingFunction: 'easeInOutQuad' } })
      const allNodes = this.nodesDataset.get()
      for (const node of allNodes) {
        const colors = node.group === 'CompanyName'
          ? TYPE_COLORS.CompanyName
          : (TYPE_COLORS[node.group] || TYPE_COLORS.default)
        this.nodesDataset.update({
          id: node.id,
          color: colors,
          size: node.group === 'CompanyName' ? 30 : 20,
          opacity: 1,
          borderWidth: 2
        })
      }
    },

    onGraphClick(e) {
      // 点击空白处取消选中
      if (e.target === this.$refs.graphContainer) {
        this.resetGraph()
      }
    }
  }
}
</script>

<style scoped>
.kg-page {
  width: 100%;
  height: calc(100vh - 56px);
  display: flex;
  flex-direction: column;
  padding: var(--space-md) var(--space-xl);
  box-sizing: border-box;
}

.kg-header {
  margin-bottom: var(--space-md);
  flex-shrink: 0;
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

/* ── 搜索栏 ── */
.search-bar {
  position: relative;
  margin-bottom: var(--space-md);
  flex-shrink: 0;
}

.search-input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
  max-width: 480px;
}

.search-icon {
  position: absolute;
  left: 12px;
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: 10px 36px 10px 38px;
  font-size: 0.9rem;
  font-family: var(--font-body);
  color: var(--text-primary);
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  outline: none;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.search-input:focus {
  border-color: var(--accent-primary);
  box-shadow: 0 0 0 3px rgba(9, 105, 218, 0.12);
}

.search-clear {
  position: absolute;
  right: 8px;
  width: 22px;
  height: 22px;
  border: none;
  background: var(--bg-tertiary);
  border-radius: 50%;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 0.7rem;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--transition-fast);
}

.search-clear:hover {
  background: var(--border-subtle);
  color: var(--text-primary);
}

.suggestions-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  max-width: 480px;
  margin-top: 4px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  z-index: var(--z-dropdown);
  overflow: hidden;
}

.suggestion-item {
  padding: 10px 14px;
  font-size: 0.875rem;
  color: var(--text-primary);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.suggestion-item:hover,
.suggestion-item.active {
  background: var(--bg-tertiary);
}

.suggestion-name {
  font-weight: 500;
}

/* ── 主内容区 ── */
.kg-main {
  display: flex;
  gap: var(--space-md);
  flex: 1;
  min-height: 0;
}

/* ── 图谱画布 ── */
.kg-canvas-panel {
  flex: 1;
  min-width: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  overflow: hidden;
  position: relative;
}

.graph-container {
  width: 100%;
  height: 100%;
}

.kg-loading,
.kg-placeholder,
.kg-error {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-md);
  color: var(--text-muted);
  font-size: 0.9rem;
}

.kg-error p {
  color: var(--danger, #cf222e);
}

.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid var(--border-subtle);
  border-top-color: var(--accent-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ── 详情面板 ── */
.kg-detail-panel {
  width: 320px;
  flex-shrink: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.kg-detail-panel.empty {
  justify-content: center;
  align-items: center;
}

.detail-empty {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.detail-header {
  margin-bottom: var(--space-lg);
}

.company-name {
  font-family: var(--font-display);
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: var(--space-xs);
  word-break: break-all;
}

.badge-count {
  display: inline-block;
  padding: 2px 10px;
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--accent-primary);
  background: rgba(9, 105, 218, 0.08);
  border-radius: var(--radius-sm);
}

.detail-section {
  margin-bottom: var(--space-lg);
}

.section-title {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-sm);
  padding-bottom: var(--space-xs);
  border-bottom: 1px solid var(--border-subtle);
}

/* 实体列表 */
.entity-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: 6px 0;
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: background var(--transition-fast);
}

.entity-item:hover {
  background: var(--bg-tertiary);
  margin: 0 -6px;
  padding: 6px 6px;
}

.entity-color {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.entity-label {
  flex: 1;
  font-size: 0.85rem;
  color: var(--text-primary);
}

.entity-count {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

/* 关系列表 */
.relation-item {
  padding: 6px 0;
  border-bottom: 1px solid var(--border-subtle);
}

.relation-item:last-child {
  border-bottom: none;
}

.relation-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--accent-primary);
  display: block;
  margin-bottom: 2px;
}

.relation-targets {
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.5;
}

/* 操作按钮 */
.detail-actions {
  margin-top: auto;
  padding-top: var(--space-md);
  border-top: 1px solid var(--border-subtle);
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 0.85rem;
  font-family: var(--font-body);
  font-weight: 500;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-secondary {
  background: var(--bg-card);
  color: var(--text-secondary);
}

.btn-secondary:hover {
  background: var(--bg-tertiary);
  color: var(--text-primary);
}

/* ── 响应式 ── */
@media (max-width: 900px) {
  .kg-page {
    padding: var(--space-md);
  }
  .kg-main {
    flex-direction: column;
  }
  .kg-detail-panel {
    width: 100%;
    max-height: 280px;
  }
  .kg-canvas-panel {
    min-height: 360px;
  }
}
</style>
