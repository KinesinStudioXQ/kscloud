import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  // 状态
  const sessionId = ref('')
  const dataInfo = ref(null)
  const previewImage = ref('')
  const isLoading = ref(false)

  // 计算属性
  const hasData = computed(() => !!dataInfo.value)
  const hasPlot = computed(() => !!previewImage.value)
  const availableBasis = computed(() => dataInfo.value?.available_basis || ['umap', 'tsne'])
  const obsColumns = computed(() => dataInfo.value?.obs_columns || [])

  // 方法
  function setSessionId(id) {
    sessionId.value = id
  }

  function setDataInfo(info) {
    dataInfo.value = info
  }

  function setPreviewImage(url) {
    previewImage.value = url
  }

  function setLoading(loading) {
    isLoading.value = loading
  }

  function clearAll() {
    sessionId.value = ''
    dataInfo.value = null
    previewImage.value = ''
  }

  return {
    sessionId,
    dataInfo,
    previewImage,
    isLoading,
    hasData,
    hasPlot,
    availableBasis,
    obsColumns,
    setSessionId,
    setDataInfo,
    setPreviewImage,
    setLoading,
    clearAll
  }
})
