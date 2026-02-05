<template>
  <div class="plot-controls">
    <!-- 文件上传区域 -->
    <div class="control-section">
      <div class="section-header">
        <el-icon><Upload /></el-icon>
        <span>数据文件上传</span>
      </div>
      <el-upload
        class="file-upload"
        drag
        :auto-upload="false"
        :limit="1"
        :max-size="104857600"
        :on-change="handleFileChange"
        :on-remove="handleFileRemove"
        accept=".h5ad,.hdf5"
        :disabled="!sessionId || uploading"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="upload-text">
          <span>将h5ad文件拖放到此处，或</span>
          <em>点击上传</em>
        </div>
        <template #tip>
          <div class="upload-tip">
支持 .h5ad 格式，最大 100MB
            <span v-if="fileInfo" class="file-info">
              已选择: {{ fileInfo.name }} ({{ formatFileSize(fileInfo.size) }})
            </span>
          </div>
        </template>
      </el-upload>
      <el-progress
        v-if="uploading"
        :percentage="uploadProgress"
        :stroke-width="6"
        class="upload-progress"
      />
    </div>

    <!-- 数据信息 -->
    <div v-if="dataInfo" class="control-section">
      <div class="section-header">
        <el-icon><DataAnalysis /></el-icon>
        <span>数据信息</span>
      </div>
      <el-descriptions :column="1" size="small" border>
        <el-descriptions-item label="细胞数">{{ dataInfo.shape[0] }}</el-descriptions-item>
        <el-descriptions-item label="基因数">{{ dataInfo.shape[1] }}</el-descriptions-item>
        <el-descriptions-item label="可用的降维">
          <el-tag
            v-for="basis in dataInfo.available_basis"
            :key="basis"
            size="small"
            type="info"
            class="basis-tag"
          >
            {{ basis.toUpperCase() }}
          </el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </div>

    <!-- 绘图参数 -->
    <div class="control-section">
      <div class="section-header">
        <el-icon><Setting /></el-icon>
        <span>绘图参数</span>
      </div>

      <el-form label-position="top" size="small">
        <!-- 降维方法选择 -->
        <el-form-item label="降维方法">
          <el-select v-model="params.basis" placeholder="选择降维方法" style="width: 100%">
            <el-option label="UMAP" value="umap" />
            <el-option label="t-SNE" value="tsne" />
          </el-select>
        </el-form-item>

        <!-- 分类变量选择 -->
        <el-form-item label="分类变量 (颜色分组)">
          <el-select
            v-model="params.color"
            multiple
            placeholder="选择分类变量"
            style="width: 100%"
            :disabled="!dataInfo"
          >
            <el-option
              v-for="col in dataInfo?.obs_columns || []"
              :key="col"
              :label="col"
              :value="col"
            />
          </el-select>
        </el-form-item>

        <!-- 连续变量选择 -->
        <el-form-item label="连续变量 (颜色深浅)">
          <el-select
            v-model="params.continuousColor"
            multiple
            placeholder="选择连续变量"
            style="width: 100%"
            :disabled="!dataInfo"
          >
            <el-option
              v-for="col in dataInfo?.obs_columns || []"
              :key="col"
              :label="col"
              :value="col"
            />
          </el-select>
        </el-form-item>

        <!-- 点大小 -->
        <el-form-item label="点大小">
          <el-slider
            v-model="params.size"
            :min="1"
            :max="20"
            :step="1"
            show-input
          />
        </el-form-item>

        <!-- 透明度 -->
        <el-form-item label="透明度">
          <el-slider
            v-model="params.alpha"
            :min="0.1"
            :max="1"
            :step="0.05"
            show-input
          />
        </el-form-item>

        <!-- 图形尺寸 -->
        <el-form-item label="图形尺寸">
          <div class="size-inputs">
            <el-input-number
              v-model="params.width"
              :min="2"
              :max="20"
              :step="0.5"
              size="small"
              controls-position="right"
            >
              <template #prefix>宽</template>
            </el-input-number>
            <el-input-number
              v-model="params.height"
              :min="2"
              :max="20"
              :step="0.5"
              size="small"
              controls-position="right"
            >
              <template #prefix>高</template>
            </el-input-number>
          </div>
        </el-form-item>

        <!-- 框架显示 -->
        <el-form-item>
          <el-checkbox v-model="params.frameon">显示框架</el-checkbox>
        </el-form-item>
      </el-form>
    </div>

    <!-- 调色板选择 -->
    <div class="control-section">
      <div class="section-header">
        <el-icon><Brush /></el-icon>
        <span>调色板设置</span>
      </div>
      <ColorPalette v-model="colorPalette" />
    </div>

    <!-- 生成预览图按钮 - 悬浮在底部 -->
    <div class="action-section">
      <el-button
        type="primary"
        :loading="plotting"
        @click="handlePreview"
        :disabled="!canPlot"
        class="action-btn"
      >
        <el-icon><View /></el-icon>
        生成预览图
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload, UploadFilled, DataAnalysis, Setting, Brush, View, Download, Picture } from '@element-plus/icons-vue'
import { createSession, uploadFile, getDataInfo, createPlot } from '@/api'
import ColorPalette from './ColorPalette.vue'

// Props
const props = defineProps({
  previewImage: {
    type: String,
    default: ''
  }
})

// Emits
const emit = defineEmits(['update:previewImage', 'plotComplete'])

// 响应式数据
const sessionId = ref('')
const uploading = ref(false)
const uploadProgress = ref(0)
const fileInfo = ref(null)
const dataInfo = ref(null)
const plotting = ref(false)

// 绘图参数
const params = reactive({
  basis: 'umap',
  color: [],
  continuousColor: [],
  size: 5,
  alpha: 0.8,
  width: 8,
  height: 6,
  frameon: true
})

// 调色板
const colorPalette = ref({ type: 'categorical', value: null })

// 计算属性
const canPlot = computed(() => {
  return sessionId.value && dataInfo.value && (
    params.color.length > 0 || params.continuousColor.length > 0
  )
})

// 初始化会话
const initSession = async () => {
  // 尝试从localStorage恢复会话
  const savedSessionId = localStorage.getItem('kinesin_session_id')
  if (savedSessionId) {
    // 验证会话是否还存在（调用getDataInfo验证）
    const isValid = await checkSession(savedSessionId)
    if (isValid) {
      sessionId.value = savedSessionId
      return
    } else {
      localStorage.removeItem('kinesin_session_id')
    }
  }

  // 创建新会话
  try {
    const res = await createSession()
    sessionId.value = res.session_id
    localStorage.setItem('kinesin_session_id', res.session_id)
  } catch (error) {
    ElMessage.error('创建会话失败')
    console.error(error)
  }
}

// 验证会话是否存在
const checkSession = async (sid) => {
  try {
    await getDataInfo(sid)
    return true
  } catch {
    return false
  }
}

// 处理文件选择
const handleFileChange = async (file) => {
  if (!sessionId.value) {
    await initSession()
  }

  fileInfo.value = file.raw
  await uploadFileData(file.raw)
}

// 处理文件移除
const handleFileRemove = () => {
  fileInfo.value = null
}

// 上传文件
const uploadFileData = async (file) => {
  uploading.value = true
  uploadProgress.value = 0

  try {
    const res = await uploadFile(sessionId.value, file, (e) => {
      uploadProgress.value = Math.round((e.loaded / e.total) * 100)
    })

    dataInfo.value = {
      shape: res.shape,
      obs_columns: res.obs_columns,
      var_columns: res.var_columns,
      available_basis: res.available_basis || ['umap', 'tsne']
    }

    ElMessage.success('文件上传成功')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '文件上传失败')
    fileInfo.value = null
  } finally {
    uploading.value = false
  }
}

// 生成预览图
const handlePreview = async () => {
  if (!canPlot.value) return

  plotting.value = true

  try {
    const plotParams = {
      basis: params.basis,
      color: params.color,
      continuousColor: params.continuousColor,
      size: params.size,
      alpha: params.alpha,
      palette: colorPalette.value.type === 'categorical' ? colorPalette.value.value : null,
      cmap: colorPalette.value.type === 'continuous' ? colorPalette.value.value : null,
      width: params.width,
      height: params.height,
      dpi: 300,
      frameon: params.frameon
    }

    const res = await createPlot(sessionId.value, plotParams)

    if (res.success) {
      // 直接使用后端返回的Base64图片数据
      emit('update:previewImage', res.preview_url)
      emit('plotComplete', res)
      ElMessage.success('图形生成成功')
    } else {
      ElMessage.error(res.message || '图形生成失败')
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '图形生成失败')
  } finally {
    plotting.value = false
  }
}

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// 初始化
initSession()
</script>

<style lang="scss" scoped>
.plot-controls {
  height: 100%;
  overflow-y: auto;
  padding: 16px;
  background: #f5f7fa;
}

.control-section {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ebeef5;
}

.file-upload {
  width: 100%;

  :deep(.el-upload-dragger) {
    padding: 24px;
    border-radius: 8px;
  }
}

.upload-icon {
  font-size: 48px;
  color: #c0c4cc;
  margin-bottom: 12px;
}

.upload-text {
  font-size: 14px;
  color: #606266;

  em {
    color: #409eff;
    font-style: normal;
  }
}

.upload-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}

.file-info {
  display: block;
  margin-top: 4px;
  color: #67c23a;
}

.upload-progress {
  margin-top: 12px;
}

.basis-tag {
  margin-right: 4px;
  text-transform: uppercase;
}

.size-inputs {
  display: flex;
  gap: 12px;
}

.action-section {
  position: sticky;
  bottom: 0;
  padding: 12px 16px;
  background: transparent;
  z-index: 10;
}

.action-btn {
  width: 66.67%;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  animation: breathe 2s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.85;
    transform: scale(1.02);
  }
}

:deep(.el-form-item__label) {
  font-size: 13px;
  font-weight: 500;
}
</style>
