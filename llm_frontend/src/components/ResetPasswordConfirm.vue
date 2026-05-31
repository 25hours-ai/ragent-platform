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
            <rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>
          </svg>
        </div>
        <h1 class="auth-title">重置密码</h1>
        <p class="auth-subtitle">请输入新密码</p>
      </div>

      <form @submit.prevent="handleResetPasswordConfirm">
        <div class="form-group">
          <label class="form-label">新密码</label>
          <input type="password" class="form-input" placeholder="请输入新密码" v-model="resetForm.newPassword" required>
        </div>
        <div class="form-group">
          <label class="form-label">确认新密码</label>
          <input type="password" class="form-input" placeholder="请再次输入新密码" v-model="resetForm.confirmPassword" required>
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          <span v-if="!loading">重置密码</span>
          <span v-else>重置中...</span>
        </button>

        <div v-if="errorMessage" class="alert alert-error">{{ errorMessage }}</div>
        <div v-if="successMessage" class="alert alert-success">{{ successMessage }}</div>
      </form>

      <div class="auth-footer">
        <router-link to="/" class="auth-link">&larr; 返回登录</router-link>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ResetPasswordConfirm',
  data() {
    return {
      resetForm: { newPassword: '', confirmPassword: '' },
      loading: false,
      errorMessage: '',
      successMessage: '',
      token: ''
    }
  },
  created() {
    const urlParams = new URLSearchParams(window.location.search)
    this.token = urlParams.get('token')
    if (!this.token) this.errorMessage = '无效的重置链接'
  },
  methods: {
    async handleResetPasswordConfirm() {
      this.errorMessage = ''
      this.successMessage = ''
      if (this.resetForm.newPassword !== this.resetForm.confirmPassword) {
        this.errorMessage = '新密码与确认密码不一致'
        return
      }
      if (this.resetForm.newPassword.length < 6) {
        this.errorMessage = '密码长度至少为6位'
        return
      }
      if (!this.token) {
        this.errorMessage = '重置令牌无效'
        return
      }
      this.loading = true
      try {
        const response = await fetch('/api/users/reset-password-confirm', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ token: this.token, new_password: this.resetForm.newPassword })
        })
        const data = await response.json()
        if (response.ok) {
          this.successMessage = '密码重置成功，您可以使用新密码登录'
          this.resetForm.newPassword = ''
          this.resetForm.confirmPassword = ''
        } else {
          this.errorMessage = data.detail || '密码重置失败，请稍后重试'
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
.auth-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: var(--bg-primary); position: relative; overflow: hidden; }
.auth-bg { position: absolute; inset: 0; z-index: 0; overflow: hidden; }
.auth-grid { position: absolute; inset: 0; background-image: linear-gradient(var(--border-subtle) 1px, transparent 1px), linear-gradient(90deg, var(--border-subtle) 1px, transparent 1px); background-size: 60px 60px; opacity: 0.5; animation: gridScroll 20s linear infinite; }
[data-variant="jade"] .auth-grid { opacity: 0.15; animation: none; }
.auth-orb { position: absolute; border-radius: 50%; filter: blur(80px); opacity: 0.15; }
.auth-orb--1 { width: 400px; height: 400px; top: -100px; right: -100px; background: var(--accent-primary); animation: orbFloat 12s ease-in-out infinite; }
.auth-orb--2 { width: 300px; height: 300px; bottom: -50px; left: -50px; background: var(--accent-secondary); animation: orbFloat 15s ease-in-out infinite reverse; }
[data-variant="jade"] .auth-orb { opacity: 0.08; }
@keyframes orbFloat { 0%, 100% { transform: translate(0,0) scale(1); } 33% { transform: translate(30px,-20px) scale(1.05); } 66% { transform: translate(-20px,15px) scale(0.95); } }
@keyframes gridScroll { from { transform: translate(0,0); } to { transform: translate(60px,60px); } }

.auth-card { position: relative; z-index: 1; width: 100%; max-width: 440px; padding: var(--space-2xl); background: var(--bg-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); box-shadow: var(--shadow-lg); animation: fadeInUp 0.5s ease; }
[data-variant="jade"] .auth-card { background: var(--glass-bg); backdrop-filter: blur(16px); border: 1px solid var(--glass-border); }
.auth-header { text-align: center; margin-bottom: var(--space-xl); }
.auth-logo { width: 56px; height: 56px; margin: 0 auto var(--space-md); display: flex; align-items: center; justify-content: center; background: var(--accent-primary); color: var(--text-inverse); border-radius: var(--radius-md); }
[data-variant="jade"] .auth-logo { border-radius: var(--radius-lg); }
.auth-title { font-family: var(--font-display); font-size: 1.6rem; font-weight: 700; color: var(--text-primary); margin-bottom: var(--space-xs); }
.auth-subtitle { color: var(--text-secondary); font-size: 0.9rem; }

.btn-block { width: 100%; padding: 12px; font-size: 0.95rem; font-weight: 600; }
.alert { margin-top: var(--space-md); padding: 10px 14px; border-radius: var(--radius-md); font-size: 0.85rem; text-align: center; }
.alert-error { background: rgba(207,34,46,0.08); color: var(--accent-danger); border: 1px solid rgba(207,34,46,0.15); }
.alert-success { background: rgba(26,127,55,0.08); color: var(--accent-success); border: 1px solid rgba(26,127,55,0.15); }
.auth-footer { text-align: center; margin-top: var(--space-lg); }
.auth-link { color: var(--accent-primary); text-decoration: none; font-size: 0.875rem; }
.auth-link:hover { text-decoration: underline; }
@media (max-width: 480px) { .auth-card { margin: var(--space-md); padding: var(--space-lg); } }
</style>
