<template>
  <div class="login-container">
    <div class="login-card">
      <div class="login-header">
        <div class="login-logo">AI</div>
        <h1 class="login-title">FinanceAI</h1>
        <p class="login-subtitle">智能金融问答与分析系统</p>
      </div>
      
      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label class="form-label">用户名 / 邮箱</label>
          <input 
            type="text" 
            class="form-input" 
            placeholder="请输入用户名或邮箱" 
            v-model="loginForm.email"
            required
          >
        </div>
        
        <div class="form-group">
          <label class="form-label">密码</label>
          <input 
            type="password" 
            class="form-input" 
            placeholder="请输入密码" 
            v-model="loginForm.password"
            required
          >
        </div>
        
        <div class="login-options">
          <label class="checkbox-label">
            <input type="checkbox" v-model="loginForm.rememberMe"> 记住我
          </label>
          <div class="login-links">
            <router-link to="/reset-password" class="forgot-link">忘记密码？</router-link>
            <span class="divider">|</span>
            <router-link to="/register" class="register-link">注册账户</router-link>
          </div>
        </div>
        
        <button type="submit" class="btn btn-primary btn-login" :disabled="loading">
          <span v-if="!loading">登录系统</span>
          <span v-else>登录中...</span>
        </button>
        
        <div v-if="errorMessage" class="error-message">
          {{ errorMessage }}
        </div>
      </form>
      
      <div class="divider">
        <span>或</span>
      </div>
      
      <div class="social-login">
        <button class="social-btn">
          <span>📱</span> 微信登录
        </button>
        <button class="social-btn">
          <span>🔷</span> 钉钉登录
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
      loginForm: {
        email: '',
        password: '',
        rememberMe: false
      },
      loading: false,
      errorMessage: ''
    };
  },
  methods: {
    async handleLogin() {
      this.loading = true;
      this.errorMessage = '';
      
      try {
        console.log('Sending login request to:', '/api/token');
        console.log('Request data:', {
          email: this.loginForm.email,
          password: '******'
        });
        
        const response = await fetch('/api/token', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            email: this.loginForm.email,
            password: this.loginForm.password
          })
        });
        
        console.log('Response status:', response.status);
        console.log('Response headers:', response.headers);
        
        try {
          const data = await response.json();
          console.log('Response data:', data);
          
          if (response.ok) {
            // 登录成功，保存双 token 到 localStorage
            setTokens(data.access_token, data.refresh_token);
            
            // 跳转到AI聊天页面
            this.$router.push('/ai-chat');
          } else {
            // 登录失败，显示错误信息
            this.errorMessage = data.detail || '登录失败，请检查用户名和密码';
          }
        } catch (jsonError) {
          console.error('JSON parsing error:', jsonError);
          console.log('Raw response text:', await response.text());
          this.errorMessage = '响应格式错误，请检查后端服务';
        }
      } catch (error) {
        console.error('Login failed:', error);
        console.log('Error details:', error.message, error.code);
        this.errorMessage = '网络错误，请稍后重试';
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>

<style scoped>
#app {
  max-width: 100%;
  margin: 0;
  padding: 0;
}

.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  position: relative;
  overflow: hidden;
  width: 100%;
  height: 100vh;
  margin: 0;
  padding: 0;
}

.login-container::before {
  content: '';
  position: absolute;
  width: 300%;
  height: 100%;
  top: auto;
  bottom: -40%;
  left: 0;
  background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 320"><path fill="white" fill-opacity="0.1" d="M0,128L48,138.7C96,149,192,171,288,170.7C384,171,480,149,576,160C672,171,768,213,864,213.3C960,213,1056,171,1152,149.3C1248,128,1344,128,1392,128L1440,128L1440,320L1392,320C1344,320,1248,320,1152,320C1056,320,960,320,864,320C768,320,672,320,576,320C480,320,384,320,288,320C192,320,96,320,48,320L0,320Z"></path></svg>') repeat-x bottom;
  background-size: 50% 100%;
  animation: wave 15s infinite linear;
}

@keyframes wave {
  0% { transform: translateX(0); }
  100% { transform: translateX(-25%); }
}

.login-card {
  background: white;
  border-radius: 20px;
  box-shadow: 0 15px 50px rgba(0, 0, 0, 0.15);
  width: 100%;
  max-width: 450px;  /* 增加最大宽度 */
  padding: 3rem;
  position: relative;
  z-index: 1;
  animation: slideUp 0.5s ease;
}

.login-header {
  text-align: center;
  margin-bottom: 2rem;
}

.login-logo {
  width: 80px;
  height: 80px;
  margin: 0 auto 1rem;
  background: linear-gradient(135deg, #4A90E2, #764ba2);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 2rem;
  font-weight: bold;
}

.login-title {
  font-size: 1.8rem;
  color: #2C3E50;
  margin-bottom: 0.5rem;
}

.login-subtitle {
  color: #6c757d;
  font-size: 0.95rem;
}

.login-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.login-links {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  color: #2C3E50;
}

.forgot-link, .register-link {
  color: #4A90E2;
  text-decoration: none;
  font-size: 0.9rem;
}

.forgot-link:hover, .register-link:hover {
  text-decoration: underline;
}

.divider {
  color: #6c757d;
}

.btn-login {
  width: 100%;
  padding: 0.875rem;
  background: linear-gradient(135deg, #4A90E2, #764ba2);
  color: white;
  border: none;
  border-radius: 10px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
}

.btn-login:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 10px 30px rgba(74, 144, 226, 0.3);
}

.btn-login:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.error-message {
  color: #D9534F;
  text-align: center;
  margin-top: 1rem;
  padding: 0.5rem;
  background-color: rgba(217, 83, 79, 0.1);
  border-radius: 5px;
}

.divider {
  display: flex;
  align-items: center;
  margin: 1.5rem 0;
  color: #6c757d;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #DEE2E6;
}

.divider span {
  padding: 0 1rem;
  font-size: 0.9rem;
}

.social-login {
  display: flex;
  gap: 1rem;
}

.social-btn {
  flex: 1;
  padding: 0.75rem;
  border: 2px solid #DEE2E6;
  background: white;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  color: #2C3E50;
  font-weight: 500;
}

.social-btn:hover {
  border-color: #4A90E2;
  background: #F8F9FA;
}
</style>