<template>
  <div class="auth-page">
    <div class="auth-bg">
      <div class="auth-grid"></div>
      <div class="auth-orb auth-orb--1"></div>
      <div class="auth-orb auth-orb--2"></div>
      <div class="auth-orb auth-orb--3"></div>
    </div>

    <div class="auth-card">
      <div class="auth-header">
        <div class="auth-logo">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/>
          </svg>
        </div>
        <h1 class="auth-title">RAGent</h1>
        <p class="auth-subtitle">智能金融问答与分析系统</p>
      </div>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label class="form-label">用户名 / 邮箱</label>
          <input type="text" class="form-input" placeholder="请输入用户名或邮箱" v-model="loginForm.email" required>
        </div>

        <div class="form-group">
          <label class="form-label">密码</label>
          <input type="password" class="form-input" placeholder="请输入密码" v-model="loginForm.password" required>
        </div>

        <div class="auth-options">
          <label class="checkbox-label">
            <input type="checkbox" v-model="loginForm.rememberMe">
            <span>记住我</span>
          </label>
          <div class="auth-links">
            <router-link to="/reset-password" class="auth-link">忘记密码？</router-link>
            <span class="link-divider">|</span>
            <router-link to="/register" class="auth-link">注册账户</router-link>
          </div>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          <span v-if="!loading">登录系统</span>
          <span v-else>登录中...</span>
        </button>

        <div v-if="sessionExpired" class="alert alert-expired">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align: middle; margin-right: 6px;">
            <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
          </svg>
          登录已过期，请重新登录
        </div>
        <div v-if="errorMessage" class="alert alert-error">{{ errorMessage }}</div>
      </form>

      <div class="auth-divider"><span>或</span></div>

      <div class="social-login">
        <button class="btn btn-secondary btn-social">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
          微信登录
        </button>
        <button class="btn btn-secondary btn-social">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
          钉钉登录
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import { setTokens } from '@/utils/auth'
export default {
  name: 'Login',
  data() {
    return {
      loginForm: { email: '', password: '', rememberMe: false },
      loading: false,
      errorMessage: '',
      sessionExpired: false
    }
  },
  created() {
    // 检测是否因登录过期被踢出
    if (this.$route.query.expired === '1' || sessionStorage.getItem('session_expired') === '1') {
      this.sessionExpired = true
      sessionStorage.removeItem('session_expired')
      // 清理 URL 中的 expired 参数（不触发导航）
      const query = { ...this.$route.query }
      delete query.expired
      this.$router.replace({ query }).catch(() => {})
    }
  },
  methods: {
    async handleLogin() {
      this.loading = true
      this.errorMessage = ''
      try {
        const response = await fetch('/api/token', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: this.loginForm.email, password: this.loginForm.password })
        })
        const data = await response.json()
        if (response.ok) {
          setTokens(data.access_token, data.refresh_token)
          this.$router.push('/ai-chat')
        } else {
          this.errorMessage = data.detail || '登录失败，请检查用户名和密码'
        }
      } catch (error) {
        this.errorMessage = '网络错误，请稍后重试'
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
/* Auth page shared styles */
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-primary);
  position: relative;
  overflow: hidden;
}

/* Background effects */
.auth-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}

.auth-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(var(--border-subtle) 1px, transparent 1px),
    linear-gradient(90deg, var(--border-subtle) 1px, transparent 1px);
  background-size: 60px 60px;
  opacity: 0.5;
  animation: gridScroll 20s linear infinite;
}

[data-variant="jade"] .auth-grid {
  opacity: 0.15;
  background-size: 80px 80px;
  animation: none;
}

.auth-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.15;
}
[data-variant="quantum"] .auth-orb--1 {
  width: 400px; height: 400px;
  top: -100px; right: -100px;
  background: var(--accent-primary);
  animation: orbFloat 12s ease-in-out infinite;
}
[data-variant="quantum"] .auth-orb--2 {
  width: 300px; height: 300px;
  bottom: -50px; left: -50px;
  background: var(--accent-secondary);
  animation: orbFloat 15s ease-in-out infinite reverse;
}
[data-variant="quantum"] .auth-orb--3 {
  width: 200px; height: 200px;
  top: 50%; left: 50%;
  background: var(--accent-primary);
  animation: orbFloat 10s ease-in-out infinite 2s;
}

[data-variant="jade"] .auth-orb--1 {
  width: 500px; height: 500px;
  top: -150px; right: -150px;
  background: var(--accent-primary);
  opacity: 0.08;
  animation: orbFloat 18s ease-in-out infinite;
}
[data-variant="jade"] .auth-orb--2 {
  width: 400px; height: 400px;
  bottom: -100px; left: -100px;
  background: var(--accent-secondary);
  opacity: 0.06;
  animation: orbFloat 20s ease-in-out infinite reverse;
}
[data-variant="jade"] .auth-orb--3 { display: none; }

@keyframes orbFloat {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33% { transform: translate(30px, -20px) scale(1.05); }
  66% { transform: translate(-20px, 15px) scale(0.95); }
}

@keyframes gridScroll {
  from { transform: translate(0, 0); }
  to { transform: translate(60px, 60px); }
}

/* Auth card */
.auth-card {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 440px;
  padding: var(--space-2xl);
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  animation: fadeInUp 0.5s ease;
}

[data-variant="jade"] .auth-card {
  background: var(--glass-bg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid var(--glass-border);
}

/* Auth header */
.auth-header {
  text-align: center;
  margin-bottom: var(--space-xl);
}

.auth-logo {
  width: 56px;
  height: 56px;
  margin: 0 auto var(--space-md);
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--accent-primary);
  color: var(--text-inverse);
  border-radius: var(--radius-md);
}
[data-variant="jade"] .auth-logo {
  border-radius: var(--radius-lg);
}

.auth-title {
  font-family: var(--font-display);
  font-size: 1.6rem;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: var(--space-xs);
}

.auth-subtitle {
  color: var(--text-secondary);
  font-size: 0.9rem;
}

/* Auth options row */
.auth-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-lg);
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  cursor: pointer;
  font-size: 0.85rem;
  color: var(--text-secondary);
}
.checkbox-label input[type="checkbox"] {
  accent-color: var(--accent-primary);
}

.auth-links {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.auth-link {
  color: var(--accent-primary);
  font-size: 0.85rem;
  text-decoration: none;
}
.auth-link:hover {
  text-decoration: underline;
}

.link-divider {
  color: var(--text-muted);
  font-size: 0.8rem;
}

/* Full width button */
.btn-block {
  width: 100%;
  padding: 12px;
  font-size: 0.95rem;
  font-weight: 600;
}

/* Alerts */
.alert {
  margin-top: var(--space-md);
  padding: 10px 14px;
  border-radius: var(--radius-md);
  font-size: 0.85rem;
  text-align: center;
}
.alert-error {
  background: rgba(207, 34, 46, 0.08);
  color: var(--accent-danger);
  border: 1px solid rgba(207, 34, 46, 0.15);
}

.alert-expired {
  background: rgba(207, 34, 46, 0.1);
  color: var(--accent-danger);
  border: 1px solid var(--accent-danger);
  font-weight: 600;
  font-size: 0.9rem;
}

/* Divider */
.auth-divider {
  display: flex;
  align-items: center;
  margin: var(--space-lg) 0;
  color: var(--text-muted);
  font-size: 0.85rem;
}
.auth-divider::before,
.auth-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--border-subtle);
}
.auth-divider span {
  padding: 0 var(--space-md);
}

/* Social login */
.social-login {
  display: flex;
  gap: var(--space-sm);
}

.btn-social {
  flex: 1;
  font-size: 0.85rem;
  padding: 10px;
}

/* Responsive */
@media (max-width: 480px) {
  .auth-card {
    margin: var(--space-md);
    padding: var(--space-lg);
  }
  .auth-options {
    flex-direction: column;
    gap: var(--space-sm);
    align-items: flex-start;
  }
}
</style>
