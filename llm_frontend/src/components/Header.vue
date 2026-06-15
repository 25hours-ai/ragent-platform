<template>
  <header class="app-header">
    <nav class="nav-container">
      <div class="nav-left">
        <div class="logo">
          <span class="logo-icon">R</span>
          <span class="logo-text">RAGent</span>
        </div>
        <ul class="nav-menu">
          <li>
            <router-link to="/ai-chat" :class="{ active: isActive('/ai-chat') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
              智能问答
            </router-link>
          </li>
          <li>
            <router-link to="/dashboard" :class="{ active: isActive('/dashboard') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
              数据看板
            </router-link>
          </li>
          <li>
            <router-link to="/knowledge-management" :class="{ active: isActive('/knowledge-management') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
              知识库
            </router-link>
          </li>
          <li>
            <router-link to="/pdf-compare" :class="{ active: isActive('/pdf-compare') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
              PDF解析预览
            </router-link>
          </li>
          <li>
            <router-link to="/knowledge-graph" :class="{ active: isActive('/knowledge-graph') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="5" r="2"/><circle cx="5" cy="18" r="2"/><circle cx="19" cy="18" r="2"/><line x1="12" y1="7" x2="5" y2="16"/><line x1="12" y1="7" x2="19" y2="16"/><line x1="5" y1="16" x2="19" y2="16"/></svg>
              知识图谱
            </router-link>
          </li>
          <li>
            <router-link to="/system-management" :class="{ active: isActive('/system-management') }">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
              系统设置
            </router-link>
          </li>
        </ul>
      </div>
      <div class="nav-right">
        <ThemeToggle />
        <div class="user-menu" @click.stop="toggleUserMenu">
          <div class="user-avatar">{{ userAvatar }}</div>
          <span class="user-name">{{ username }}</span>
          <svg class="dropdown-arrow" :class="{ open: showUserMenu }" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>
          <Transition name="dropdown">
            <div v-if="showUserMenu" class="user-dropdown">
              <div class="dropdown-item" @click="goToChangePassword">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                修改密码
              </div>
              <div class="divider" style="margin: 4px 0;"></div>
              <div class="dropdown-item dropdown-item--danger" @click="goToLogout">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
                退出登录
              </div>
            </div>
          </Transition>
        </div>
      </div>
    </nav>
  </header>
</template>

<script>
import { authFetch, logout, isLoggedIn } from '@/utils/auth'
import ThemeToggle from './ThemeToggle.vue'

export default {
  name: 'Header',
  components: { ThemeToggle },
  data() {
    return {
      username: 'username',
      userAvatar: 'U',
      showUserMenu: false
    }
  },
  methods: {
    isActive(path) {
      return this.$route.path === path
    },
    toggleUserMenu() {
      this.showUserMenu = !this.showUserMenu
    },
    closeUserMenu() {
      this.showUserMenu = false
    },
    goToChangePassword() {
      this.$router.push('/change-password')
      this.showUserMenu = false
    },
    goToLogout() {
      logout()
    },
    async fetchUserInfo() {
      if (!isLoggedIn()) {
        this.$router.push('/')
        return
      }
      try {
        const userData = await authFetch('/api/users/me')
        if (userData) {
          this.username = userData.username || userData.email || '用户'
          this.userAvatar = this.username.charAt(0).toUpperCase() || 'U'
        }
      } catch (error) {
        // silent
      }
    }
  },
  mounted() {
    this.fetchUserInfo()
    document.addEventListener('click', (event) => {
      if (!this.$el.contains(event.target)) {
        this.showUserMenu = false
      }
    })
  }
}
</script>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: var(--z-header);
  background: var(--bg-header);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-subtle);
}

.nav-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 56px;
  padding: 0 var(--space-lg);
  max-width: 100%;
}

.nav-left {
  display: flex;
  align-items: center;
  gap: var(--space-xl);
}

.logo {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  text-decoration: none;
}

.logo-icon {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--accent-primary);
  color: var(--text-inverse);
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 0.85rem;
  border-radius: var(--radius-sm);
}

.logo-text {
  font-family: var(--font-display);
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

[data-variant="quantum"] .logo-text {
  font-family: var(--font-mono);
}

.nav-menu {
  display: flex;
  list-style: none;
  gap: var(--space-xs);
}

.nav-menu li a {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-secondary);
  text-decoration: none;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.nav-menu li a:hover {
  color: var(--text-primary);
  background: var(--bg-tertiary);
}

.nav-menu li a.active {
  color: var(--accent-primary);
  background: var(--bg-tertiary);
}

[data-variant="quantum"] .nav-menu li a.active {
  box-shadow: inset 0 -2px 0 var(--accent-primary);
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
}

[data-variant="jade"] .nav-menu li a.active {
  box-shadow: inset 3px 0 0 var(--accent-primary);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
}

.nav-right {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.user-menu {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  cursor: pointer;
  position: relative;
  padding: 4px 8px;
  border-radius: var(--radius-sm);
  transition: background var(--transition-fast);
}
.user-menu:hover {
  background: var(--bg-tertiary);
}

.user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--accent-primary);
  color: var(--text-inverse);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 0.8rem;
  font-family: var(--font-display);
}

.user-name {
  font-size: 0.85rem;
  color: var(--text-primary);
  font-weight: 500;
}

.dropdown-arrow {
  color: var(--text-muted);
  transition: transform var(--transition-fast);
}
.dropdown-arrow.open {
  transform: rotate(180deg);
}

.user-dropdown {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-lg);
  min-width: 160px;
  z-index: var(--z-dropdown);
  overflow: hidden;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: 10px 14px;
  font-size: 0.85rem;
  color: var(--text-primary);
  cursor: pointer;
  transition: background var(--transition-fast);
}
.dropdown-item:hover {
  background: var(--bg-tertiary);
}

.dropdown-item--danger {
  color: var(--accent-danger);
}
.dropdown-item--danger:hover {
  background: var(--bg-tertiary);
}

/* Dropdown transition */
.dropdown-enter-active,
.dropdown-leave-active {
  transition: all 0.2s ease;
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

/* Responsive */
@media (max-width: 768px) {
  .nav-container {
    padding: 0 var(--space-md);
  }
  .nav-menu {
    gap: 2px;
  }
  .nav-menu li a {
    padding: 6px 8px;
    font-size: 0.8rem;
  }
  .nav-menu li a svg {
    display: none;
  }
  .user-name {
    display: none;
  }
}

@media (max-width: 480px) {
  .logo-text {
    display: none;
  }
}
</style>
