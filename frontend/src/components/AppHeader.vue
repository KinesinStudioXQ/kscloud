<template>
  <header class="app-header">
    <div class="header-left">
      <h1 class="logo">
        <el-icon><Connection /></el-icon>
        KinesinStudio
      </h1>
    </div>
    <div class="header-right">
      <el-button type="info" link>
        <el-icon><User /></el-icon>
        登录/注册
      </el-button>
    </div>
  </header>
</template>

<script setup>
import { Connection, User } from '@element-plus/icons-vue'
</script>

<style scoped>
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  z-index: 100;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  text-decoration: none;
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-right :deep(.el-button) {
  color: #fff;
}

.header-right :deep(.el-button:hover) {
  background: rgba(255, 255, 255, 0.1);
}
</style>
