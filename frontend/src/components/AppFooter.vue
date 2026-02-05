<template>
  <footer class="app-footer">
    <span>© 2024 KinesinStudio - 单细胞转录组UMAP/t-SNE可视化平台</span>
    <span class="footer-links">
      <el-button type="info" link>关于我们</el-button>
      <el-divider direction="vertical" />
      <el-button type="info" link>联系我们</el-button>
      <el-divider direction="vertical" />
      <el-button type="info" link>使用条款</el-button>
    </span>
  </footer>
</template>

<script setup>
</script>

<style scoped>
.app-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 40px;
  padding: 0 20px;
  background: #f5f7fa;
  border-top: 1px solid #e4e7ed;
  font-size: 12px;
  color: #909399;
  flex-shrink: 0;
}

.footer-links {
  display: flex;
  align-items: center;
}

.footer-links :deep(.el-button) {
  font-size: 12px;
}
</style>
