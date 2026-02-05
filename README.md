# KinesinStudio - 单细胞转录组UMAP/t-SNE可视化平台

基于 Vue3 + Element Plus + FastAPI + Scanpy 的在线单细胞转录组UMAP/t-SNE可视化工具。

## 功能特性

- **文件上传**: 支持.h5ad格式文件上传，最大20MB
- **UMAP/t-SNE可视化**: 基于Scanpy.pl.scatter的在线绘图
- **交互式参数调整**: 点大小、透明度、图形尺寸等
- **调色板选择**: 预设分类/连续调色板 + 自定义颜色
- **多种导出格式**: 预览PNG(150dpi) + 下载PDF(300dpi)
- **会话管理**: 30分钟无操作自动清理

## 项目结构

```
kscloud1/
├── backend/
│   ├── main.py           # FastAPI主应用
│   └── requirements.txt  # Python依赖
├── frontend/
│   ├── src/
│   │   ├── api/          # API接口
│   │   ├── components/   # Vue组件
│   │   │   ├── ColorPalette.vue    # 调色板组件
│   │   │   └── PlotControls.vue    # 绘图控制组件
│   │   ├── stores/       # Pinia状态管理
│   │   ├── views/        # 视图
│   │   ├── router/       # 路由配置
│   │   ├── App.vue       # 主应用组件
│   │   └── main.js       # 入口文件
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
└── README.md
```

## 快速开始

### 1. 启动后端服务

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

后端服务运行在 http://localhost:8000

### 2. 启动前端开发服务器

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务运行在 http://localhost:3000

## API接口

### 会话管理
- `POST /api/session` - 创建新会话
- `DELETE /api/session/{session_id}` - 删除会话

### 文件上传
- `POST /api/upload/{session_id}` - 上传h5ad文件

### 数据查询
- `GET /api/data/{session_id}` - 获取数据信息

### 绘图
- `POST /api/plot/{session_id}` - 生成UMAP/t-SNE图
- `GET /api/download/{session_id}/preview` - 下载预览图
- `GET /api/download/{session_id}/pdf` - 下载PDF

### 调色板
- `GET /api/palettes/categorical` - 获取分类调色板
- `GET /api/palettes/continuous` - 获取连续调色板

## 依赖说明

### 后端依赖
- FastAPI - Web框架
- Uvicorn - ASGI服务器
- Scanpy - 单细胞分析库
- AnnData - 数据结构
- Matplotlib - 绑图

### 前端依赖
- Vue 3 - 框架
- Element Plus - UI组件库
- Pinia - 状态管理
- Axios - HTTP客户端
- splitpanes - 可分割面板
