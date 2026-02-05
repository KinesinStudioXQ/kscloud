<template>
  <div class="preview-area">
    <div class="preview-content">
      <div v-if="previewImage" class="preview-image-container">
        <img :src="previewImage" class="preview-image" alt="预览图" />
      </div>
      <div v-else class="preview-placeholder">
        <el-icon size="64" color="#c0c4cc">
          <PictureFilled />
        </el-icon>
        <p>上传数据后点击"生成预览图"开始绘图</p>
      </div>

      <!-- 下载按钮 - 预览区右下角 -->
      <div class="download-btns">
        <el-button
          type="success"
          size="small"
          :disabled="!previewImage"
          @click="$emit('download-pdf')"
        >
          <el-icon><Download /></el-icon>
          PDF
        </el-button>
        <el-button
          type="warning"
          size="small"
          :disabled="!previewImage"
          @click="$emit('download-png')"
        >
          <el-icon><Download /></el-icon>
          PNG
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { PictureFilled, Download } from '@element-plus/icons-vue'

defineProps({
  previewImage: {
    type: String,
    default: ''
  }
})

defineEmits(['download-pdf', 'download-png'])
</script>

<style scoped>
.preview-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
  overflow: hidden;
}

.preview-content {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  overflow: hidden;
  position: relative;
}

.preview-image-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-image {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

/* 下载按钮 */
.download-btns {
  position: absolute;
  bottom: 12px;
  right: 12px;
  display: flex;
  gap: 8px;
  z-index: 10;
}

.download-btns :deep(.el-button) {
  padding: 6px 12px;
}

.preview-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: #909399;
}

.preview-placeholder p {
  font-size: 14px;
  text-align: center;
  margin: 0;
}
</style>
