<template>
  <aside class="app-sidebar" :style="{ width: collapsed ? '0' : '240px' }">
    <div class="sidebar-content">
      <el-menu
        :default-active="activeMenu"
        class="sidebar-menu"
        :collapse="collapsed"
      >
        <el-menu-item index="plot">
          <el-icon><Histogram /></el-icon>
          <span>UMAP/t-SNE绘图</span>
        </el-menu-item>
        <el-menu-item index="data">
          <el-icon><DataAnalysis /></el-icon>
          <span>数据概览</span>
        </el-menu-item>
        <el-menu-item index="help">
          <el-icon><QuestionFilled /></el-icon>
          <span>使用帮助</span>
        </el-menu-item>
      </el-menu>
    </div>
  </aside>
</template>

<script setup>
import { Histogram, DataAnalysis, QuestionFilled } from '@element-plus/icons-vue'

defineProps({
  collapsed: {
    type: Boolean,
    default: false
  },
  activeMenu: {
    type: String,
    default: 'plot'
  }
})
</script>

<style scoped>
.app-sidebar {
  width: 240px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  transition: width 0.3s;
  overflow: hidden;
  flex-shrink: 0;
}

.sidebar-content {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.sidebar-menu {
  flex: 1;
  border-right: none;
}

.sidebar-menu :deep(.el-menu-item:hover) {
  background: #f5f7fa;
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background: #ecf5ff;
  color: #409eff;
}
</style>
