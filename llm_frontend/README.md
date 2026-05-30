# RAGent Frontend

RAGent 是一个基于检索增强生成 (RAG) 技术的智能代理平台。[llm_frontend](file:///e:/00_25HLab/RAGent-Platform/llm_frontend/src) 是其前端项目，采用 Vue 3 技术栈构建，提供现代化的用户界面和流畅的交互体验。

## 项目介绍

RAGent 前端项目是一个基于 Vue 3 的单页应用 (SPA)，提供完整的用户界面用于与 RAG 系统交互。主要功能包括：

- 用户认证系统（注册、登录、密码重置）
- AI 对话界面，支持流式消息显示
- 知识库管理功能
- 系统管理功能
- 响应式设计，适配多种设备

项目通过 RESTful API 与后端服务通信，支持流式消息传输，能够实时显示 AI 的回答内容。

## 环境配置要求

在开始之前，请确保您的开发环境满足以下要求：

- Node.js >= 16.0.0
- npm >= 8.0.0 或 yarn >= 1.22.0 或 pnpm >= 7.0.0
- 现代浏览器（Chrome, Firefox, Safari, Edge 等）

## 技术栈

- Vue 3 (Composition API)
- JavaScript (ECMAScript 6+)
- Vite
- Vue Router (路由管理)
- Axios (HTTP 客户端)

## 安装与运行

### 1. 安装依赖

使用 npm:
```bash
npm install
```

或使用 yarn:
```bash
yarn install
```

或使用 pnpm:
```bash
pnpm install
```

### 2. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
VITE_API_BASE_URL=http://localhost:8000
```

请根据实际后端服务地址修改 `VITE_API_BASE_URL` 的值。

### 3. 启动开发服务器

```bash
npm run dev
```

默认情况下，应用将在 http://localhost:5173 上运行。

### 4. 构建生产版本

```bash
npm run build
```

构建后的文件将位于 `dist` 目录中。

### 5. 预览生产构建

```bash
npm run preview
```

## 项目结构

```
src/
├── assets/           # 静态资源文件
├── components/       # 可复用组件
├── router/           # 路由配置
├── App.vue           # 根组件
└── main.js           # 应用入口
```

主要页面组件包括：
- 登录/注册页面
- AI 对话界面
- 知识库管理页面
- 系统管理页面
- 密码重置页面

## 功能模块

### 用户认证
支持用户注册、登录和密码管理功能。

### AI 对话
提供与 AI 模型交互的界面，支持实时流式消息显示。

### 知识库管理
允许用户管理用于 RAG 的知识库内容。

### 系统管理
提供系统配置和管理功能。

## 开发指南

### 路由

项目使用 Vue Router 进行路由管理，所有路由定义在 [src/router/index.js](file:///e:/00_25HLab/RAGent-Platform/llm_frontend/src/router/index.js) 中。

### 组件

所有可复用组件位于 [src/components](file:///e:/00_25HLab/RAGent-Platform/llm_frontend/src/components) 目录中，每个组件都是一个独立的 Vue 文件。

## 常见问题

### API 连接问题

如果遇到 API 连接问题，请检查：
1. 后端服务是否正在运行
2. `.env` 文件中的 `VITE_API_BASE_URL` 配置是否正确
3. 网络连接是否正常

### 开发服务器启动失败

如果开发服务器启动失败，请尝试：
1. 删除 `node_modules` 目录并重新安装依赖
2. 检查 Node.js 版本是否符合要求
3. 清除 npm 缓存：`npm cache clean --force`