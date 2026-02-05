"""
绘图服务 - UMAP/t-SNE 可视化 API
端口: 8002

注意：此服务通过调用 base-service API 获取数据，不直接存储会话状态
"""

import base64
from pathlib import Path
from typing import Optional, Dict, List

import anndata as ad
import scanpy as sc
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# 添加 shared 目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.config import UPLOAD_DIR
from shared.models import PlotParams, PlotResponse

# 确保预览目录存在
preview_dir = UPLOAD_DIR / "previews"
preview_dir.mkdir(parents=True, exist_ok=True)

# 预设调色板颜色映射 (与前端保持一致)
PALETTE_COLORS: Dict[str, List[str]] = {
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


def get_palette_colors(palette_name: str, n_colors: int = 10) -> List[str]:
    """获取调色板颜色列表"""
    if palette_name in PALETTE_COLORS:
        colors = PALETTE_COLORS[palette_name]
        return colors[:n_colors]
    else:
        # 默认使用 tab10 颜色
        return PALETTE_COLORS.get('Tableau10', ['#1f77b4'] * n_colors)[:n_colors]


def apply_categorical_palette(adata, color_column: str, palette: str):
    """应用分类调色板到 AnnData 对象"""
    if color_column not in adata.obs.columns:
        return

    categories = adata.obs[color_column].cat.categories
    n_categories = len(categories)
    palette_colors = get_palette_colors(palette, n_categories)

    # 确保调色板颜色数量足够
    while len(palette_colors) < n_categories:
        palette_colors.extend(palette_colors)

    # 创建颜色映射
    color_map = dict(zip(categories, palette_colors[:n_categories]))

    # 设置 AnnData 的.uns中的颜色映射
    adata.uns[f'{color_column}_colors'] = [color_map.get(cat, '#333333') for cat in categories]

# Base Service 地址
BASE_SERVICE_URL = "http://localhost:8001"

# ============ FastAPI 应用 ============

app = FastAPI(
    title="KinesinStudio Plot Service",
    description="UMAP/t-SNE 绘图服务",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP 客户端
http_client = httpx.AsyncClient(timeout=120.0)


@app.on_event("shutdown")
async def shutdown_client():
    """关闭时释放 HTTP 客户端"""
    await http_client.aclose()


# ============ 辅助函数 ============

async def get_session_info(session_id: str) -> dict:
    """从 base-service 获取会话信息"""
    try:
        response = await http_client.get(f"{BASE_SERVICE_URL}/api/data/{session_id}")
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="会话不存在")
        if response.status_code == 400:
            raise HTTPException(status_code=400, detail=response.json().get("detail", "尚未上传数据"))
        return response.json()
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"无法连接到基础服务: {str(e)}")


async def update_session_access(session_id: str):
    """更新会话访问时间"""
    try:
        await http_client.get(f"{BASE_SERVICE_URL}/api/data/{session_id}")
    except Exception:
        pass


# ============ API 端点 ============

@app.get("/")
async def root():
    """服务健康检查"""
    return {"status": "ok", "service": "plot", "message": "绘图服务运行中"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "plot"}


@app.post("/api/plot/{session_id}", response_model=PlotResponse)
async def create_plot(session_id: str, params: PlotParams):
    """生成 UMAP/t-SNE 图"""
    # 从 base-service 获取会话信息
    session_info = await get_session_info(session_id)

    # 从 base-service 获取文件路径
    sessions_response = await http_client.get(f"{BASE_SERVICE_URL}/api/sessions")
    sessions_data = sessions_response.json() if sessions_response.status_code == 200 else {"sessions": []}

    file_path = None
    for s in sessions_data.get("sessions", []):
        if s.get("session_id") == session_id:
            # 获取上传目录中的文件
            upload_dir = UPLOAD_DIR
            for f in upload_dir.glob(f"{session_id}_*"):
                if f.suffix in ['.h5ad', '.hdf5']:
                    file_path = f
                    break
            break

    if not file_path or not file_path.exists():
        raise HTTPException(status_code=400, detail="数据文件不存在")

    # 加载 AnnData
    try:
        adata = ad.read_h5ad(file_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"无法读取数据文件: {str(e)}")

    # 更新访问时间
    await update_session_access(session_id)

    # 确定 basis
    basis = params.basis.lower()

    # 检查降维结果是否存在，如果不存在则自动计算
    if f"X_{basis}" not in adata.obsm:
        print(f"数据中不存在 X_{basis}，正在计算 {basis}...")
        if basis == "umap":
            sc.tl.umap(adata)
        elif basis == "tsne":
            sc.tl.tsne(adata)
        else:
            raise HTTPException(status_code=400, detail=f"不支持的降维方法: {basis}")

    # 生成预览图
    preview_path = preview_dir / f"{session_id}_preview.png"
    download_path = preview_dir / f"{session_id}_plot.pdf"

    try:
        # 设置图形大小和 DPI
        fig_width = params.width
        fig_height = params.height

        # 创建图形
        fig = plt.figure(figsize=(fig_width, fig_height), dpi=params.dpi)

        # 准备绘图参数
        plot_params = {
            'basis': basis,
            'size': params.size,
            'alpha': params.alpha,
            'frameon': params.frameon,
            'show': False,
            'save': False
        }

        # 设置连续变量调色板
        if params.cmap:
            plot_params['cmap'] = params.cmap

        # 应用分类变量调色板到 AnnData
        if params.palette and params.color:
            for color_col in params.color:
                apply_categorical_palette(adata, color_col, params.palette)

        # 绘制分类变量图
        if params.color:
            plot_params['color'] = params.color
            sc.pl.scatter(adata, **plot_params, ax=fig.add_subplot(111))

        # 绘制连续变量图
        if params.continuous_color:
            for cont_color in params.continuous_color:
                cont_fig = plt.figure(figsize=(fig_width, fig_height), dpi=params.dpi)
                cont_params = plot_params.copy()
                cont_params['color'] = cont_color
                sc.pl.scatter(adata, **cont_params, ax=cont_fig.add_subplot(111))
                cont_preview_path = preview_dir / f"{session_id}_preview_{cont_color}.png"
                cont_download_path = preview_dir / f"{session_id}_plot_{cont_color}.pdf"
                cont_fig.savefig(cont_preview_path, dpi=params.dpi, bbox_inches='tight')
                cont_fig.savefig(cont_download_path, dpi=300, bbox_inches='tight')
                plt.close(cont_fig)

        # 保存预览图和下载图
        fig.savefig(preview_path, dpi=params.dpi, bbox_inches='tight')
        fig.savefig(download_path, dpi=300, bbox_inches='tight')
        plt.close(fig)

        # 读取预览图并转换为 Base64
        with open(preview_path, 'rb') as f:
            preview_base64 = base64.b64encode(f.read()).decode('utf-8')

        # 清理预览文件
        try:
            preview_path.unlink()
        except Exception:
            pass

        return PlotResponse(
            success=True,
            message="图形生成成功",
            session_id=session_id,
            preview_url=f"data:image/png;base64,{preview_base64}",
            download_url=f"/api/download/{session_id}/pdf"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"图形生成失败: {str(e)}")


@app.get("/api/download/{session_id}/{file_type}")
async def download_file(session_id: str, file_type: str):
    """下载生成的文件"""
    # 检查会话是否存在
    try:
        await http_client.get(f"{BASE_SERVICE_URL}/api/data/{session_id}")
    except HTTPException:
        raise HTTPException(status_code=404, detail="会话不存在")

    if file_type == "preview":
        file_path = preview_dir / f"{session_id}_preview.png"
        media_type = "image/png"
        filename = "plot_preview.png"
    elif file_type == "pdf":
        file_path = preview_dir / f"{session_id}_plot.pdf"
        media_type = "application/pdf"
        filename = "plot.pdf"
    else:
        raise HTTPException(status_code=400, detail="无效的文件类型")

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        filename=filename
    )


# ============ 启动入口 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
