<template>
  <div class="auth-page">
    <div class="auth-bg">
      <div class="auth-grid"></div>
      <div class="auth-orb auth-orb--1"></div>
      <div class="auth-orb auth-orb--2"></div>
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

      <form @submit.prevent="handleRegister">
        <div class="form-group">
          <label class="form-label">用户名</label>
          <input type="text" class="form-input" placeholder="请输入用户名" v-model="registerForm.username" required>
        </div>
        <div class="form-group">
          <label class="form-label">邮箱</label>
          <input type="email" class="form-input" placeholder="请输入邮箱" v-model="registerForm.email" required>
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input type="password" class="form-input" placeholder="请输入密码" v-model="registerForm.password" required>
        </div>
        <div class="form-group">
          <label class="form-label">确认密码</label>
          <input type="password" class="form-input" placeholder="请再次输入密码" v-model="registerForm.confirmPassword" required>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          <span v-if="!loading">注册账户</span>
          <span v-else>注册中...</span>
        </button>

        <div v-if="errorMessage" class="alert alert-error">{{ errorMessage }}</div>
        <div v-if="successMessage" class="alert alert-success">{{ successMessage }}</div>
      </form>

      <div class="auth-footer">
        <p>已经有账户了？<router-link to="/" class="auth-link">立即登录</router-link></p>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Register',
  data() {
    return {
      registerForm: { username: '', email: '', password: '', confirmPassword: '' },
      loading: false,
      errorMessage: '',
      successMessage: ''
    }
  },
  methods: {
    async handleRegister() {
      this.errorMessage = ''
      this.successMessage = ''
      if (this.registerForm.password !== this.registerForm.confirmPassword) {
        this.errorMessage = '两次输入的密码不一致'
        return
      }
      this.loading = true
      try {
        const response = await fetch('/api/register', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            username: this.registerForm.username,
            email: this.registerForm.email,
            password: this.registerForm.password
          })
        })
        const data = await response.json()
        if (response.ok) {
          this.successMessage = '注册成功！即将跳转到登录页面...'
          setTimeout(() => { this.$router.push('/') }, 2000)
        } else {
          this.errorMessage = data.detail || '注册失败，请稍后重试'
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
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-primary);
  position: relative;
  overflow: hidden;
}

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
.auth-orb--1 {
  width: 400px; height: 400px;
  top: -100px; right: -100px;
  background: var(--accent-primary);
  animation: orbFloat 12s ease-in-out infinite;
}
.auth-orb--2 {
  width: 300px; height: 300px;
  bottom: -50px; left: -50px;
  background: var(--accent-secondary);
  animation: orbFloat 15s ease-in-out infinite reverse;
}
[data-variant="jade"] .auth-orb { opacity: 0.08; }

@keyframes orbFloat {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33% { transform: translate(30px, -20px) scale(1.05); }
  66% { transform: translate(-20px, 15px) scale(0.95); }
}

@keyframes gridScroll {
  from { transform: translate(0, 0); }
  to { transform: translate(60px, 60px); }
}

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
[data-variant="jade"] .auth-logo { border-radius: var(--radius-lg); }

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

.btn-block {
  width: 100%;
  padding: 12px;
  font-size: 0.95rem;
  font-weight: 600;
}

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
.alert-success {
  background: rgba(26, 127, 55, 0.08);
  color: var(--accent-success);
  border: 1px solid rgba(26, 127, 55, 0.15);
}

.auth-footer {
  text-align: center;
  margin-top: var(--space-lg);
  color: var(--text-secondary);
  font-size: 0.875rem;
}

.auth-link {
  color: var(--accent-primary);
  text-decoration: none;
  font-weight: 500;
}
.auth-link:hover {
  text-decoration: underline;
}

@media (max-width: 480px) {
  .auth-card {
    margin: var(--space-md);
    padding: var(--space-lg);
  }
}
</style>
