<template>
  <header>
    <nav class="nav-container">
      <div class="nav-left">
        <div class="logo">RAGent</div>
        <ul class="nav-menu">
          <li><router-link to="/ai-chat" :class="{ active: isActive('/ai-chat') }">智能问答</router-link></li>
          <li><router-link to="/dashboard" :class="{ active: isActive('/dashboard') }">数据看板</router-link></li>
          <li><router-link to="/knowledge-management" :class="{ active: isActive('/knowledge-management') }">知识库</router-link></li>
          <li><router-link to="/pdf-compare" :class="{ active: isActive('/pdf-compare') }">PDF解析预览</router-link></li>
        </ul>
      </div>
      <div class="nav-right">
        <div class="user-menu" @click="toggleUserMenu">
          <div class="user-avatar">{{ userAvatar }}</div>
          <span>{{ username }}</span>
          <div class="dropdown-arrow">▼</div>
          <div v-if="showUserMenu" class="user-dropdown">
            <div class="dropdown-item" @click="goToChangePassword">修改密码</div>
            <div class="dropdown-item dropdown-item--danger" @click="goToLogout">退出登录</div>
          </div>
        </div>
      </div>
    </nav>
  </header>
</template>

<script>
import { authFetch, logout, isLoggedIn } from '@/utils/auth'
export default {
  name: 'Header',
  data() {
    return {
      username: 'username',
      userAvatar: 'U',
      showUserMenu: false
    };
  },
  methods: {
    isActive(path) {
      return this.$route.path === path;
    },
    toggleUserMenu() {
      this.showUserMenu = !this.showUserMenu;
    },
    goToChangePassword() {
      this.$router.push('/change-password');
      this.showUserMenu = false;
    },
    goToLogout() {
      logout()
    },
    async fetchUserInfo() {
      if (!isLoggedIn()) {
        this.$router.push('/');
        return;
      }
      try {
        const userData = await authFetch('/api/users/me');
        if (userData) {
          this.username = userData.username || userData.email || '用户';
          this.userAvatar = this.username.charAt(0).toUpperCase() || 'U';
        }
      } catch (error) {
        console.error('获取用户信息失败:', error);
      }
    }
  },
  mounted() {
    this.fetchUserInfo();
    
    // 点击其他地方关闭下拉菜单
    document.addEventListener('click', (event) => {
      if (!this.$el.contains(event.target)) {
        this.showUserMenu = false;
      }
    });
  }
};
</script>

<style scoped>
.nav-container {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0 2rem;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
}

.nav-left {
  display: flex;
  align-items: center;
  height: 60px;
}

.logo {
  font-size: 1.5rem;
  font-weight: bold;
  margin-right: 2rem;
}

.nav-menu {
  display: flex;
  list-style: none;
  gap: 1rem;
}

.nav-menu li a {
  color: rgba(255, 255, 255, 0.8);
  text-decoration: none;
  padding: 0.5rem 1rem;
  border-radius: 5px;
  transition: all 0.3s ease;
}

.nav-menu li a:hover,
.nav-menu li a.active {
  color: white;
  background: rgba(255, 255, 255, 0.1);
}

.nav-right {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.notification-btn {
  background: none;
  border: none;
  color: white;
  font-size: 1.2rem;
  cursor: pointer;
  position: relative;
  padding: 0.5rem;
}

.notification-badge {
  position: absolute;
  top: -5px;
  right: -5px;
  background: #ff4757;
  color: white;
  border-radius: 50%;
  font-size: 0.7rem;
  width: 18px;
  height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  position: relative;
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.dropdown-arrow {
  font-size: 0.7rem;
  margin-left: 0.3rem;
  transition: transform 0.3s ease;
}

.user-menu:hover .dropdown-arrow {
  transform: rotate(180deg);
}

.user-dropdown {
  position: absolute;
  top: 100%;
  right: 0;
  background: white;
  color: #333;
  border-radius: 5px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  min-width: 120px;
  z-index: 1000;
  margin-top: 0.5rem;
}

.dropdown-item {
  padding: 0.8rem 1rem;
  cursor: pointer;
  transition: background 0.3s ease;
}

.dropdown-item:hover {
  background: #f5f5f5;
}

.dropdown-item--danger {
  color: #e74c3c;
}

.dropdown-item--danger:hover {
  background: #fdf0ef;
}

.nav-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>