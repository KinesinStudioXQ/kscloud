# KinesinStudio 技术文档

## 项目概述

KinesinStudio 是一个基于 Web 的单细胞转录组 UMAP/t-SNE 可视化平台。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 + Vite |
| UI 组件库 | Element Plus |
| 状态管理 | Pinia |
| 后端框架 | FastAPI (Python) |
| 科学计算 | Scanpy + AnnData |
| 可视化 | Matplotlib |

## 项目结构

```
kscloud1/
├── docs/                      # 文档
├── frontend/                  # Vue 3 前端
│   ├── src/
│   │   ├── api/              # API 接口封装
│   │   ├── components/       # Vue 组件
│   │   │   ├── AppHeader.vue      # 页眉组件
│   │   │   ├── AppSidebar.vue     # 侧边栏组件
│   │   │   ├── PreviewArea.vue    # 图片预览区组件
│   │   │   ├── AppFooter.vue      # 页脚组件
│   │   │   ├── PlotControls.vue   # 绘图控制面板
│   │   │   └── ColorPalette.vue   # 调色板选择器
│   │   ├── stores/           # Pinia 状态管理
│   │   ├── views/            # 页面视图
│   │   ├── App.vue           # 根组件
│   │   └── main.js           # 入口文件
│   └── vite.config.js
├── backend/                   # Python 后端
│   ├── shared/               # 共享模块
│   │   ├── config.py         # 共享配置
│   │   └── models.py         # 共享数据模型
│   ├── base-service/         # 基础服务 (端口 8001)
│   │   ├── main.py           # 主应用
│   │   └── requirements.txt  # 依赖
│   ├── plot-service/         # 绘图服务 (端口 8002)
│   │   ├── main.py           # 主应用
│   │   └── requirements.txt  # 依赖
│   └── start.bat             # 启动脚本
└── uploads/                   # 上传文件存储
    └── previews/             # 生成的图表文件
```

## 前端架构

### Vue 组件

```
App.vue (根组件)
├── AppHeader.vue             # 页眉 (Logo + 登录)
├── AppSidebar.vue            # 侧边栏 (导航菜单)
├── PreviewArea.vue           # 图片预览区 (显示 + 下载)
└── PlotControls.vue          # 绘图控制面板
    ├── ColorPalette.vue      # 调色板设置
    └── 文件上传区域          # h5ad 文件上传
```

### 组件职责

| 组件 | 职责 |
|------|------|
| AppHeader | 显示 Logo、登录/注册按钮 |
| AppSidebar | 导航菜单 (UMAP/t-SNE绘图、数据概览、使用帮助) |
| PreviewArea | 显示生成的图片、提供 PDF/PNG 下载 |
| PlotControls | 文件上传、参数设置、生成预览图 |
| ColorPalette | 分类/连续调色板选择 |

### 状态管理 (Pinia)

`stores/app.js` 管理全局状态：
- `sessionId`: 当前会话 ID
- `dataInfo`: 已上传数据的信息
- `previewImage`: 预览图 Base64 数据

## 后端架构

### 服务拆分

```
                    ┌─────────────────────────────────┐
                    │           前端 (Vue 3)           │
                    └───────────────┬─────────────────┘
                                    │
          ┌─────────────────────────┼─────────────────────────┐
          │                         │                         │
          ▼                         ▼                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Base Service   │     │  Plot Service   │     │    Uploads/     │
│   (端口 8001)    │     │   (端口 8002)    │     │   (共享存储)     │
└────────┬────────┘     └────────┬────────┘     └─────────────────┘
         │                       │
         │  会话/数据管理         │  绘图计算
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌─────────────────┐
│   会话存储       │     │   Scanpy        │
│   (内存 dict)   │     │   Matplotlib    │
└─────────────────┘     └─────────────────┘
```

### Base Service (端口 8001)

负责：会话管理、文件上传、数据信息查询

| 方法 | 端点 | 功能 |
|------|------|------|
| GET | `/` | 服务健康检查 |
| GET | `/health` | 健康检查 |
| POST | `/api/session` | 创建新会话 |
| GET | `/api/sessions` | 列出所有活跃会话 |
| DELETE | `/api/session/{id}` | 删除会话 |
| POST | `/api/upload/{id}` | 上传 h5ad 文件 |
| GET | `/api/data/{id}` | 获取数据信息 |

### Plot Service (端口 8002)

负责：UMAP/t-SNE 绘图、文件下载

| 方法 | 端点 | 功能 |
|------|------|------|
| GET | `/` | 服务健康检查 |
| GET | `/health` | 健康检查 |
| POST | `/api/plot/{id}` | 生成可视化图 |
| GET | `/api/download/{id}/{type}` | 下载 PNG/PDF |

## 数据流

### 1. 上传文件并生成预览图

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  选择文件    │────▶│  创建会话    │────▶│  上传文件    │
│              │     │ (session_id)│     │ (h5ad)      │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                                              ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  显示预览图  │◀────│  返回图片   │◀────│  生成图片    │
│              │     │ (Base64)    │     │ (Matplotlib)│
└─────────────┘     └─────────────┘     └─────────────┘
```

### 2. 详细流程

```
1. 前端调用 createSession() → POST http://localhost:8001/api/session
   └─ 获取 session_id

2. 前端调用 uploadFile(session_id, file) → POST http://localhost:8001/api/upload/{session_id}
   └─ 保存文件到 backend/uploads/{session_id}_{filename}.h5ad
   └─ 返回数据信息 (shape, obs_columns, available_basis)

3. 用户选择绘图参数后，前端调用 createPlot(session_id, params)
   → POST http://localhost:8002/api/plot/{session_id}

4. Plot Service 流程：
   a. 调用 Base Service /api/data/{session_id} 验证会话
   b. 从 backend/uploads/ 读取 h5ad 文件
   c. 如果没有预计算的降维结果，自动计算 UMAP/t-SNE
   d. 使用 Matplotlib 生成图片
   e. 返回 Base64 编码的预览图

5. 前端显示预览图，用户可下载 PNG/PDF
   - PNG: 直接使用预览图 Base64 数据
   - PDF: 调用 http://localhost:8002/api/download/{session_id}/pdf
```

## API 响应格式

### 成功响应

```json
{
  "success": true,
  "message": "图形生成成功",
  "session_id": "xxx-xxx-xxx",
  "preview_url": "data:image/png;base64,...",
  "download_url": "/api/download/xxx-xxx-xxx/pdf"
}
```

### 错误响应

```json
{
  "detail": "会话不存在"
}
```

## 启动方式

### Windows

```bash
# 双击运行
backend/start.bat

# 或分别启动
# 终端 1
cd backend/base-service
python main.py

# 终端 2
cd backend/plot-service
python main.py
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

## 依赖安装

```bash
# Base Service
cd backend/base-service
pip install -r requirements.txt

# Plot Service
cd backend/plot-service
pip install -r requirements.txt
```

## 环境要求

- Python 3.9+
- Node.js 18+
- 内存 4GB+ (Scanpy 需要较多内存)

## 注意事项

1. **文件存储**: 两个服务共享 `backend/uploads/` 目录
2. **会话存储**: 当前使用内存字典，服务重启后会话丢失
3. **会话超时**: 30分钟无操作自动清理
4. **跨域**: 开发环境允许所有来源访问
5. **调色板**: 调色板配置在前端完成，不依赖后端 API

## 前端调色板

调色板配置完全在前端完成，不调用后端 API：

- **分类调色板**: Tableau10, Tab20, Tab20b, Tab20c, Paired, Pastel1/2, Set1/2/3, Dark2, Accent
- **连续调色板**: Viridis, Plasma, Inferno, Magma, Cividis, 以及各种单色渐变 (Greys, Reds, Blues 等)
- **自定义调色板**: 用户可自定义 10 种颜色

调色板值在绘图请求时传递给 Plot Service。

## 文件清理机制

### 存储目录结构

```
backend/uploads/
├── {session_id}_xxx.h5ad          # 用户上传的数据文件
└── previews/
    ├── {session_id}_plot.pdf      # 生成的 PDF 文件
    └── {session_id}_preview_*.png # 生成的预览图
```

### 清理机制

Base Service 负责自动清理过期文件：

| 触发时机 | 清理内容 |
|---------|---------|
| 服务启动时 | 清理所有 orphaned 文件（磁盘有但内存无的文件） |
| 每分钟 | 清理超时会话的文件（30分钟无操作） |

### orphaned 文件

以下情况会产生 orphaned 文件：
- 服务重启后，内存会话丢失但文件还在
- 客户端异常关闭未正常删除会话

清理机制会自动检测并删除这些文件。

### 清理日志

清理过程中会在控制台输出日志：
```
[启动] 执行初始清理...
[清理] 删除文件: xxx.h5ad
[清理] 删除 orphaned 文件: xxx.h5ad
[清理] 删除预览: xxx_plot.pdf
```
