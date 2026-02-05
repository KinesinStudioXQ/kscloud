<template>
  <div class="app-container">
    <!-- 页眉 -->
    <AppHeader />

    <!-- 主内容区 -->
    <div class="app-main">
      <!-- 侧边栏 -->
      <AppSidebar
        :collapsed="sidebarCollapsed"
        :active-menu="activeMenu"
      />

      <!-- 核心区域：左右并列布局 -->
      <div class="app-content">
        <!-- 图片预览区 -->
        <PreviewArea
          :preview-image="previewImage"
          @download-pdf="handleDownloadPdf"
          @download-png="handleDownloadPng"
        />

        <!-- 绘图交互区 -->
        <div class="controls-area">
          <PlotControls
            :preview-image="previewImage"
            @update:preview-image="updatePreviewImage"
            @plot-complete="handlePlotComplete"
          />
        </div>

        <!-- 侧边栏折叠按钮 -->
        <div
          class="sidebar-toggle-btn"
          @click="toggleSidebar"
          :title="sidebarCollapsed ? '展开侧边栏' : '收起侧边栏'"
        >
          <el-icon>
            <Expand v-if="sidebarCollapsed" />
            <Fold v-else />
          </el-icon>
        </div>
      </div>
    </div>

    <!-- 页脚 -->
    <AppFooter />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Fold, Expand } from '@element-plus/icons-vue'
import AppHeader from '@/components/AppHeader.vue'
import AppSidebar from '@/components/AppSidebar.vue'
import PreviewArea from '@/components/PreviewArea.vue'
import AppFooter from '@/components/AppFooter.vue'
import PlotControls from '@/components/PlotControls.vue'

// 响应式数据
const sidebarCollapsed = ref(false)
const activeMenu = ref('plot')
const previewImage = ref('')
const sessionId = ref('')

// 切换侧边栏
const toggleSidebar = () => {
  sidebarCollapsed.value = !sidebarCollapsed.value
}

// 更新预览图
const updatePreviewImage = (url) => {
  previewImage.value = url
}

// 更新会话ID（用于下载）
const handlePlotComplete = (res) => {
  // 存储会话ID用于下载
  sessionId.value = res.session_id || ''
}

// 下载PDF
const handleDownloadPdf = () => {
  if (!sessionId.value) return
  window.open(`http://localhost:8002/api/download/${sessionId.value}/pdf`, '_blank')
}

// 下载PNG
const handleDownloadPng = () => {
  if (!sessionId.value || !previewImage.value) return
  const link = document.createElement('a')
  link.href = previewImage.value
  link.download = 'plot.png'
  link.click()
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
}

.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

/* 主内容区 */
.app-main {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* 核心内容区 */
.app-content {
  flex: 1;
  display: flex;
  overflow: hidden;
  position: relative;
}

/* 绘图交互区 */
.controls-area {
  width: 380px;
  min-width: 320px;
  max-width: 500px;
  overflow: hidden;
  border-left: 1px solid #e4e7ed;
  flex-shrink: 0;
}

/* 侧边栏折叠按钮 - 正方形，贴着绘图区域左侧边框 */
.sidebar-toggle-btn {
  position: absolute;
  top: 20px;
  left: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-left: none;
  border-radius: 0 4px 4px 0;
  cursor: pointer;
  z-index: 10;
  transition: all 0.3s;
  color: #606266;
  box-shadow: 2px 0 4px rgba(0, 0, 0, 0.1);
}

.sidebar-toggle-btn:hover {
  background: #f5f7fa;
  color: #409eff;
}
</style>
