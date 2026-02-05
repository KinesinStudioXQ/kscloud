<template>
  <div class="color-palette">
    <el-collapse v-model="activeNames">
      <!-- 模块1: 预设分类调色板 -->
      <el-collapse-item title="分类变量调色板" name="categorical">
        <div class="palette-section">
          <div class="section-header">
            <span class="section-title">预设调色板</span>
            <el-select
              v-model="selectedCategoricalPalette"
              placeholder="选择分类调色板"
              size="small"
              clearable
              @change="handleCategoricalChange"
            >
              <el-option
                v-for="palette in categoricalPalettes"
                :key="palette.value"
                :label="palette.label"
                :value="palette.value"
              />
            </el-select>
          </div>
          <div v-if="selectedCategoricalPalette" class="palette-preview">
            <div
              v-for="(color, index) in getCategoricalPreviewColors(selectedCategoricalPalette)"
              :key="index"
              class="color-swatch"
              :style="{ backgroundColor: color }"
              :title="color"
              @click="copyColorToClipboard(color)"
            />
          </div>
        </div>
      </el-collapse-item>

      <!-- 模块2: 自定义调色板 -->
      <el-collapse-item title="使用自定义颜色" name="custom">
        <template #title>
          <span>使用自定义颜色</span>
          <el-checkbox
            v-model="useCustomColors"
            class="custom-checkbox"
            @click.stop
          />
        </template>
        <div class="palette-section">
          <!-- 取色器 -->
          <div class="color-picker-row">
            <el-color-picker
              v-model="tempColor"
              :show-alpha="false"
              size="default"
              @change="handleColorPickerChange"
              style="width: 100%"
            />
          </div>

          <!-- 16进制颜色代码输入框 -->
          <div class="color-input-row">
            <el-input
              v-model="colorInput"
              type="textarea"
              :rows="3"
              placeholder="#RRGGBB, #FF5733, #33FF57 (逗号分隔)"
              @input="handleColorInput"
              class="color-input"
            />
          </div>

          <!-- 色块展示区 -->
          <div v-if="parsedColors.length > 0" class="color-swatch-row">
            <div
              v-for="(color, index) in parsedColors"
              :key="index"
              class="swatch-item"
              :style="{ backgroundColor: color }"
              :title="color"
              @click="removeParsedColor(index)"
            />
          </div>
        </div>
      </el-collapse-item>

      <!-- 模块3: 预设连续调色板 -->
      <el-collapse-item title="连续变量调色板" name="continuous">
        <div class="palette-section">
          <div class="section-header">
            <span class="section-title">预设连续调色板</span>
            <el-select
              v-model="selectedContinuousPalette"
              placeholder="选择连续调色板"
              size="small"
              clearable
              @change="handleContinuousChange"
            >
              <el-option
                v-for="palette in continuousPalettes"
                :key="palette.value"
                :label="palette.label"
                :value="palette.value"
              />
            </el-select>
          </div>
          <div v-if="selectedContinuousPalette" class="continuous-preview">
            <div
              class="continuous-gradient"
              :style="getContinuousGradientStyle(selectedContinuousPalette)"
            />
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

// Props
const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({
      type: 'categorical', // 'categorical' | 'custom' | 'continuous'
      value: null
    })
  }
})

// Emits
const emit = defineEmits(['update:modelValue'])

// 响应式数据
const activeNames = ref(['categorical', 'custom', 'continuous'])
const selectedCategoricalPalette = ref(null)
const selectedContinuousPalette = ref(null)
const colorInput = ref('')
const tempColor = ref('#228B22')
const parsedColors = ref([])
const useCustomColors = ref(false)

// 预设分类调色板列表
const categoricalPalettes = [
  { label: 'Tableau10', value: 'Tableau10' },
  { label: 'Tab20', value: 'tab20' },
  { label: 'Tab20b', value: 'tab20b' },
  { label: 'Tab20c', value: 'tab20c' },
  { label: 'Paired', value: 'paired' },
  { label: 'Pastel1', value: 'pastel1' },
  { label: 'Pastel2', value: 'pastel2' },
  { label: 'Set1', value: 'Set1' },
  { label: 'Set2', value: 'Set2' },
  { label: 'Set3', value: 'Set3' },
  { label: 'Dark2', value: 'Dark2' },
  { label: 'Accent', value: 'Accent' }
]

// 预设连续调色板列表
const continuousPalettes = [
  { label: 'Viridis', value: 'viridis' },
  { label: 'Plasma', value: 'plasma' },
  { label: 'Inferno', value: 'inferno' },
  { label: 'Magma', value: 'magma' },
  { label: 'Cividis', value: 'cividis' },
  { label: 'Greys', value: 'Greys' },
  { label: 'Reds', value: 'Reds' },
  { label: 'Blues', value: 'Blues' },
  { label: 'Greens', value: 'Greens' },
  { label: 'Purples', value: 'Purples' },
  { label: 'Oranges', value: 'Oranges' },
  { label: 'YlOrRd', value: 'YlOrRd' },
  { label: 'YlGnBu', value: 'YlGnBu' },
  { label: 'BuPu', value: 'BuPu' },
  { label: 'GnBu', value: 'GnBu' },
  { label: 'PuRd', value: 'PuRd' },
  { label: 'RdPu', value: 'RdPu' },
  { label: 'YlGn', value: 'YlGn' },
  { label: 'PuBu', value: 'PuBu' },
  { label: 'BuGn', value: 'BuGn' },
  { label: 'PuBuGn', value: 'PuBuGn' }
]

// 预定义分类调色板颜色映射
const paletteColorMap = {
  'tab20': ['#1f77b4', '#aec7e8', '#ff7f0e', '#ffbb78', '#2ca02c',
            '#98df8a', '#d62728', '#ff9896', '#9467bd', '#c5b0d5',
            '#8c564b', '#c49c94', '#e377c2', '#f7b6d2', '#7f7f7f',
            '#c7c7c7', '#bcbd22', '#dbdb8d', '#17becf', '#9edae5'],
  'tab20b': ['#393b79', '#5254a3', '#637939', '#8ca252', '#8c6d31',
             '#843c39', '#7b4173', '#a55194', '#de9ed6', '#3182bd',
             '#6baed6', '#fd8d3c', '#fdae6b', '#31a354', '#74c476',
             '#a1d99b', '#756bb1', '#9e9ac8', '#bcbddc', '#e0e0e0'],
  'tab20c': ['#2c7bb6', '#abd9e9', '#d7191c', '#fdae61', '#ffffbf',
             '#fee090', '#f46d43', '#e66101', '#5e3c99', '#b2abd2',
             '#2c7bb6', '#abd9e9', '#d7191c', '#fdae61', '#ffffbf',
             '#fee090', '#f46d43', '#e66101', '#5e3c99', '#b2abd2'],
  'paired': ['#a6cee3', '#1f78b4', '#b2df8a', '#33a02c', '#fb9a99',
             '#e31a1c', '#fdbf6f', '#ff7f00', '#cab2d6', '#6a3d9a',
             '#ffff99', '#b15928', '#a6cee3', '#1f78b4', '#b2df8a',
             '#33a02c', '#fb9a99', '#e31a1c', '#fdbf6f', '#ff7f00'],
  'pastel1': ['#fbb4ae', '#b3cde3', '#ccebc5', '#decbe4', '#fed9a6',
              '#ffffcc', '#e5d8bd', '#fddaec', '#f2f2f2'],
  'pastel2': ['#b3e2cd', '#fdcdac', '#cbd5e8', '#f4cae4', '#e6f5c9',
              '#fff2ae', '#f1e2cc', '#cccccc'],
  'Set1': ['#e41a1c', '#377eb8', '#4daf4a', '#984ea3', '#ff7f00',
           '#ffff33', '#a65628', '#f781bf', '#999999'],
  'Set2': ['#66c2a5', '#fc8d62', '#8da0cb', '#e78ac3', '#a6d854',
           '#ffd92f', '#e5c494', '#b3b3b3'],
  'Set3': ['#8dd3c7', '#ffffb6', '#bebada', '#fb8072', '#80b1d3',
           '#fdb462', '#b3de69', '#fccde5', '#d9d9d9', '#bc80bd',
           '#ccebc5', '#ffed6f'],
  'Dark2': ['#1b9e77', '#d95f02', '#7570b3', '#e7298a', '#66a61e',
            '#e6ab02', '#a6761d', '#666666'],
  'Accent': ['#7fc97f', '#beaed4', '#fdc086', '#ffff99', '#386cb0',
             '#f0027f', '#bf5b17', '#666666'],
  'Tableau10': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
}

// 获取分类调色板预览颜色
const getCategoricalPreviewColors = (palette) => {
  if (paletteColorMap[palette]) {
    return paletteColorMap[palette]
  }
  // 生成默认预览颜色
  const colors = []
  for (let i = 0; i < 10; i++) {
    const hue = (i * 36) % 360
    colors.push(`hsl(${hue}, 70%, 50%)`)
  }
  return colors
}

// 获取连续调色板渐变样式
const getContinuousGradientStyle = (palette) => {
  const gradients = {
    viridis: "linear-gradient(to right, #440154, #482878, #3e4a89, #31688e, #26828e, #1f9e89, #35b779, #6ece58, #b5de2b, #fde725)",
    plasma: "linear-gradient(to right, #0d0887, #46039f, #7201a8, #9c179e, #bd3786, #d8576b, #ed7953, #fb9f3a, #fdca26, #f0f921)",
    inferno: "linear-gradient(to right, #000004, #1b0c41, #3b0f70, #5c189b, #7d1066, #9e1635, #bb2144, #d63031, #fca329, #f0f921)",
    magma: "linear-gradient(to right, #000004, #180c2e, #2f115e, #471277, #5c1285, #7a1179, #981b63, #b7254b, #d23736, #ed4d6e, #f67196, #ff96c0, #ffbfe3, #fff0f3)",
    cividis: "linear-gradient(to right, #002051, #414487, #2a768f, #1f9d8a, #6cce5a, #b6de2b, #fee825)",
    Greys: "linear-gradient(to right, #f7f7f7, #cccccc, #000000)",
    Reds: "linear-gradient(to right, #fff5f0, #fee0d2, #fcbba1, #fc9272, #fb6a4a, #ef3b2c, #cb181d, #a50f15, #67000d)",
    Blues: "linear-gradient(to right, #f7fbff, #deebf7, #c6dbef, #9ecae1, #6baed6, #4292c6, #2171b5, #08519c, #08306b)",
    Greens: "linear-gradient(to right, #f7fcf5, #e5f5e0, #c7e9c0, #a1d99b, #74c476, #41ab5d, #238b45, #006d2c, #00441b)",
    Purples: "linear-gradient(to right, #fcfbfd, #efedf5, #dadaeb, #bcbddc, #9e9ac8, #807dba, #6a51a3, #54278f, #3f007d)",
    Oranges: "linear-gradient(to right, #fff5eb, #fee6ce, #fdd0a2, #fdae6b, #fd8d3c, #f37021, #e6550d, #a63603, #7f2704)",
    YlOrRd: "linear-gradient(to right, #ffffcc, #ffeda0, #fed976, #feb24c, #fd8d3c, #fc4e2a, #e31a1c, #bd0026, #800026)",
    YlGnBu: "linear-gradient(to right, #ffffd9, #edf8e9, #c7e9b4, #7fcdbb, #41b6c4, #2c7fb8, #253494)",
    BuPu: "linear-gradient(to right, #f7fcf0, #e0f3f8, #ccebc5, #a1dab4, #41b6c4, #2c7fb8, #225ea8, #1d91c0, #c7e9b4, #081d58)",
    GnBu: "linear-gradient(to right, #f0f9e8, #ccebc5, #a1dab4, #41b6c4, #2c7fb8, #225ea8, #253494)",
    PuRd: "linear-gradient(to right, #f1eef6, #d0d1e6, #a6bddb, #74a9cf, #3690c0, #0570b0, #034e7b)",
    RdPu: "linear-gradient(to right, #fff7f3, #fde0dd, #fcc5c0, #fa9fb5, #f768a1, #dd3497, #ae017e, #7a0177, #49006a)",
    YlGn: "linear-gradient(to right, #ffffe5, #f7fcb9, #addd8e, #41ab5d, #238443, #006837)",
    PuBu: "linear-gradient(to right, #fff7fb, #ece7f2, #d0d1e6, #a6bddb, #74a9cf, #3690c0, #0570b0, #034e7b)",
    BuGn: "linear-gradient(to right, #f7fcf5, #e5f5e0, #c7e9c0, #a1d99b, #74c476, #41ab5d, #238b45, #006d2c)",
    PuBuGn: "linear-gradient(to right, #fff7fb, #ece7f2, #d0d1e6, #a6bddb, #74a9cf, #3690c0, #0570b0, #034e7b)"
  }
  return { background: gradients[palette] || "linear-gradient(to right, #000, #fff)" }
}

// 处理分类调色板选择
const handleCategoricalChange = (value) => {
  if (value) {
    selectedContinuousPalette.value = null
    useCustomColors.value = false
    emitColorValue()
  }
}

// 验证颜色代码格式
const isValidColor = (color) => {
  return /^#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$/.test(color)
}

// 解析颜色输入
const parseColors = () => {
  const input = colorInput.value.trim()
  if (!input) {
    parsedColors.value = []
    return []
  }

  const colors = input.split(',')
    .map(c => c.trim())
    .filter(c => c.length > 0)
    .map(c => {
      if (!c.startsWith('#')) {
        c = '#' + c
      }
      return c.toUpperCase()
    })
    .filter(c => isValidColor(c))

  parsedColors.value = colors
  return colors
}

// 处理取色器变化 - 将颜色添加到输入框
const handleColorPickerChange = (color) => {
  if (color && isValidColor(color)) {
    const normalizedColor = color.toUpperCase()
    if (colorInput.value.trim()) {
      colorInput.value = `${colorInput.value}, ${normalizedColor}`
    } else {
      colorInput.value = normalizedColor
    }
    parseColors()
    emitColorValue()
  }
  // 重置取色器值
  tempColor.value = '#228B22'
}

// 处理输入框输入 - 实时解析
const handleColorInput = () => {
  parseColors()
  emitColorValue()
}

// 移除解析后的颜色
const removeParsedColor = (index) => {
  const colors = colorInput.value.split(',').map(c => c.trim())
  colors.splice(index, 1)
  colorInput.value = colors.filter(c => c.length > 0).join(', ')
  parseColors()
  emitColorValue()
}

// 统一的 emit 函数
const emitColorValue = () => {
  if (useCustomColors.value && parsedColors.value.length > 0) {
    emit('update:modelValue', {
      type: 'custom',
      value: [...parsedColors.value]
    })
  } else if (selectedCategoricalPalette.value) {
    emit('update:modelValue', {
      type: 'categorical',
      value: selectedCategoricalPalette.value
    })
  } else if (selectedContinuousPalette.value) {
    emit('update:modelValue', {
      type: 'continuous',
      value: selectedContinuousPalette.value
    })
  }
}

// 复制颜色到剪贴板
const copyColorToClipboard = async (color) => {
  try {
    await navigator.clipboard.writeText(color)
    ElMessage.success(`已复制: ${color}`)
  } catch (err) {
    ElMessage.error('复制失败')
  }
}

// 处理连续调色板选择
const handleContinuousChange = (value) => {
  if (value) {
    selectedCategoricalPalette.value = null
    useCustomColors.value = false
    emitColorValue()
  }
}
</script>

<style lang="scss" scoped>
.color-palette {
  .palette-section {
    padding: 12px 0;
  }

  .section-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 12px;
  }

  .section-title {
    font-size: 13px;
    color: #606266;
    min-width: 100px;
  }

  .palette-preview {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-top: 8px;
  }

  .color-swatch {
    width: 24px;
    height: 24px;
    border-radius: 4px;
    cursor: pointer;
    border: 1px solid #e4e7ed;
    transition: transform 0.2s;

    &:hover {
      transform: scale(1.1);
    }
  }

  .color-picker-row {
    margin-bottom: 12px;
    display: flex;

    .el-color-picker {
      flex: 1;
      display: flex;

      .el-color-picker__trigger {
        flex: 1;
        height: 36px;
      }
    }
  }

  .color-input-row {
    margin-bottom: 12px;
  }

  .color-input {
    width: 100%;

    :deep(.el-textarea__inner) {
      font-family: monospace;
      font-size: 12px;
      resize: vertical;
      min-height: 36px !important;
    }
  }

  .color-swatch-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .swatch-item {
    width: 24px;
    height: 24px;
    border-radius: 4px;
    cursor: pointer;
    border: 1px solid #e4e7ed;
    transition: transform 0.2s;

    &:hover {
      transform: scale(1.1);
    }
  }

  .continuous-preview {
    margin-top: 12px;
  }

  .continuous-gradient {
    height: 32px;
    border-radius: 4px;
    border: 1px solid #e4e7ed;
  }
}

:deep(.el-collapse-item__header) {
  font-size: 14px;
  font-weight: 500;
}

:deep(.el-collapse-item__content) {
  padding: 0 16px;
}

.custom-checkbox {
  margin-left: 8px;
  vertical-align: middle;
}
</style>
