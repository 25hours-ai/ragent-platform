import { createRouter, createWebHistory } from 'vue-router'
import Login from '@/components/Login.vue'
import AIChat from '@/components/AIChat.vue'
import KnowledgeManagement from '@/components/KnowledgeManagement.vue'
import SystemManagement from '@/components/SystemManagement.vue'
import ResetPassword from '@/components/ResetPassword.vue'
import ResetPasswordConfirm from '@/components/ResetPasswordConfirm.vue'
import Register from '@/components/Register.vue'
import Dashboard from '@/components/Dashboard.vue'
import Header from '@/components/Header.vue'
import ChangePassword from '@/components/ChangePassword.vue'
import PdfMineruCompare from '@/components/PdfMineruCompare.vue'
import KnowledgeGraph from '@/components/KnowledgeGraph.vue'
import { isLoggedIn } from '@/utils/auth'

const routes = [
  {
    path: '/',
    name: 'Login',
    component: Login,
    meta: {
      requiresAuth: false
    }
  },
  {
    path: '/ai-chat',
    name: 'AIChat',
    component: AIChat,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/knowledge-management',
    name: 'KnowledgeManagement',
    component: KnowledgeManagement,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/pdf-compare',
    name: 'PdfMineruCompare',
    component: PdfMineruCompare,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/knowledge-graph',
    name: 'KnowledgeGraph',
    component: KnowledgeGraph,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/system-management',
    name: 'SystemManagement',
    component: SystemManagement,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/reset-password',
    name: 'ResetPassword',
    component: ResetPassword,
    meta: {
      requiresAuth: false
    }
  },
  {
    path: '/reset-password-confirm',
    name: 'ResetPasswordConfirm',
    component: ResetPasswordConfirm,
    meta: {
      requiresAuth: false
    }
  },
  {
    path: '/register',
    name: 'Register',
    component: Register,
    meta: {
      requiresAuth: false
    }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: {
      requiresAuth: true
    }
  },
  {
    path: '/change-password',
    name: 'ChangePassword',
    component: ChangePassword,
    meta: {
      requiresAuth: true
    }
  },
  // 重定向到登录页
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 添加路由守卫
router.beforeEach((to, from, next) => {
  // 检查路由是否需要认证
  if (to.meta.requiresAuth) {
    // 检查是否有有效 token（access_token 或 refresh_token）
    if (!isLoggedIn()) {
      next('/');
    } else {
      next();
    }
  } else {
    // 不需要认证的路由，直接通过
    next();
  }
})

export default router