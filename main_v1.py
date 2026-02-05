"""
单细胞转录组UMAP/TSNE在线绘图后端服务
基于FastAPI + Scanpy + AnnData
"""

import os
import uuid
import time
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field

import scanpy as sc
import anndata as ad
import matplotlib.pyplot as plt
from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi import Request
from pydantic import BaseModel
import aiofiles
from starlette.formparsers import MultiPartParser
import inspect

# ============ 配置 ============
UPLOAD_DIR = Path("./uploads")
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SESSION_TIMEOUT_MINUTES = 30

# 确保上传目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ============ 数据模型 ============

@dataclass
class Session:
    """会话数据类"""
    session_id: str
    file_path: Optional[Path] = None
    adata: Optional[ad.AnnData] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_accessed: datetime = field(default_factory=datetime.now)

    def is_expired(self) -> bool:
        """检查会话是否过期"""
        return datetime.now() - self.last_accessed > timedelta(minutes=SESSION_TIMEOUT_MINUTES)

    def update_access(self):
        """更新最后访问时间"""
        self.last_accessed = datetime.now()

# 会话存储
sessions: Dict[str, Session] = {}

# 调色板预设
CATEGORICAL_PALETTES = [
    "tab20", "tab20b", "tab20c", "paired", "pastel1", "pastel2",
    "Set1", "Set2", "Set3", "Dark2", "Accent", "Tableau10"
]

CONTINUOUS_PALETTES = [
    "viridis", "plasma", "inferno", "magma", "cividis",
    "Greys", "Reds", "Blues", "Greens", "Oranges", "Purples",
    "YlOrRd", "YlGnBu", "BuPu", "GnBu", "PuRd", "RdPu",
    "Oranges", "YlGn", "PuBu", "BuGn", "PuBuGn", "RdBu"
]

# 预设分类调色板颜色
CUSTOM_CATEGORICAL_COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
    "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
    "#ff9896", "#aec7e8", "#ffbb78", "#98df8a", "#c5b0d5",
    "#c49c94", "#f7b6d2", "#c7c7c7", "#dbdb8d", "#9edae5"
]


# ============ Pydantic Models ============

class PlotParams(BaseModel):
    """绘图参数模型"""
    # 基础参数
    basis: str = "umap"  # umap 或 tsne
    color: Optional[List[str]] = None  # 分类变量列名
    # 连续变量列名，用于continuous_color参数
    continuous_color: Optional[List[str]] = None

    # 样式参数
    size: Optional[float] = None  # 点大小
    alpha: float = 1.0  # 透明度
    palette: Optional[str] = None  # 分类变量调色板
    cmap: Optional[str] = None  # 连续变量调色板

    # 图形参数
    width: float = 8.0
    height: float = 6.0
    dpi: int = 150

    # 框架样式
    frameon: bool = True
    show: bool = False
    save: bool = True


class PlotResponse(BaseModel):
    """绘图响应模型"""
    success: bool
    message: str
    preview_url: Optional[str] = None
    download_url: Optional[str] = None


# ============ FastAPI 应用 ============

app = FastAPI(
    title="KinesinStudio - 单细胞转录组UMAP/TSNE绘图",
    description="基于Scanpy的在线UMAP/TSNE可视化工具",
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

# ============ 辅助函数 ============

def cleanup_expired_sessions():
    """清理过期会话"""
    preview_dir = UPLOAD_DIR / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)

    expired_ids = [sid for sid, session in sessions.items() if session.is_expired()]
    for sid in expired_ids:
        session = sessions.pop(sid)

        # 清理h5ad文件
        if session.file_path and session.file_path.exists():
            try:
                session.file_path.unlink()
            except Exception:
                pass

        # 清理previews目录下的临时文件
        for f in preview_dir.glob(f"{sid}_*"):
            try:
                f.unlink()
            except Exception:
                pass

        if session.adata is not None:
            del session.adata


async def cleanup_task():
    """定期清理任务的异步包装"""
    while True:
        await asyncio.sleep(60)  # 每分钟检查一次
        cleanup_expired_sessions()


# ============ API 端点 ============

@app.on_event("startup")
async def startup_event():
    """启动时启动后台清理任务"""
    asyncio.create_task(cleanup_task())


@app.get("/")
async def root():
    """服务健康检查"""
    return {"status": "ok", "message": "KinesinStudio API服务运行中"}


@app.get("/api/palettes/categorical")
async def get_categorical_palettes():
    """获取分类调色板列表"""
    return {
        "palettes": CATEGORICAL_PALETTES,
        "custom_colors": CUSTOM_CATEGORICAL_COLORS
    }


@app.get("/api/palettes/continuous")
async def get_continuous_palettes():
    """获取连续调色板列表"""
    return {"palettes": CONTINUOUS_PALETTES}


@app.post("/api/session")
async def create_session():
    """创建新会话"""
    session_id = str(uuid.uuid4())
    sessions[session_id] = Session(session_id=session_id)
    return {"session_id": session_id}


@app.post("/api/upload/{session_id}")
async def upload_file(session_id: str, file: UploadFile = File(...)):
    """上传h5ad文件"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions[session_id]

    # 检查文件类型
    if not file.filename.endswith(('.h5ad', '.hdf5')):
        raise HTTPException(status_code=400, detail="仅支持.h5ad格式文件")

    # 检查文件大小
    file_size = 0
    content = await file.read()
    file_size = len(content)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过{MAX_FILE_SIZE // (1024*1024)}MB限制")

    # 保存文件
    file_path = UPLOAD_DIR / f"{session_id}_{file.filename}"
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)

    # 更新会话
    session.file_path = file_path
    session.update_access()

    # 读取AnnData对象以验证文件有效性
    try:
        adata = ad.read_h5ad(file_path)
        session.adata = adata
        obs_keys = list(adata.obs.columns) if adata.obs is not None else []
        var_keys = list(adata.var.columns) if adata.var is not None else []
        return {
            "success": True,
            "message": "文件上传成功",
            "filename": file.filename,
            "obs_columns": obs_keys,
            "var_columns": var_keys,
            "shape": list(adata.shape)
        }
    except Exception as e:
        # 删除无效文件
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=400, detail=f"无效的h5ad文件: {str(e)}")


@app.get("/api/data/{session_id}")
async def get_data_info(session_id: str):
    """获取已上传数据的信息"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions[session_id]
    session.update_access()

    if session.adata is None:
        raise HTTPException(status_code=400, detail="尚未上传数据")

    adata = session.adata
    obs_keys = list(adata.obs.columns) if adata.obs is not None else []
    var_keys = list(adata.var.columns) if adata.var is not None else []

    # 检查可用的降维方法
    available_basis = []
    for key in ['X_umap', 'X_tsne', 'X_pca']:
        if key in adata.obsm:
            dim_type = key[2:].lower()
            available_basis.append(dim_type)

    return {
        "shape": list(adata.shape),
        "obs_columns": obs_keys,
        "var_columns": var_keys,
        "available_basis": available_basis if available_basis else ["umap", "tsne"]
    }


@app.post("/api/plot/{session_id}")
async def create_plot(session_id: str, params: PlotParams):
    """生成UMAP/TSNE图"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions[session_id]
    session.update_access()

    if session.adata is None:
        raise HTTPException(status_code=400, detail="尚未上传数据")

    adata = session.adata

    # 确定basis
    basis = params.basis.lower()
    if f"X_{basis}" not in adata.obsm:
        raise HTTPException(status_code=400, detail=f"数据中不存在{basis}降维结果，请先计算{basis}")

    # 生成预览图
    preview_dir = UPLOAD_DIR / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    preview_path = preview_dir / f"{session_id}_preview.png"
    download_path = preview_dir / f"{session_id}_plot.pdf"

    try:
        # 设置图形大小和DPI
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

        # 设置分类变量调色板
        if params.palette:
            try:
                sc.set_figure_params(palette=params.palette)
            except Exception:
                pass  # 旧版本可能不支持调色板参数

        # 设置连续变量调色板
        if params.cmap:
            plot_params['cmap'] = params.cmap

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

        # 保存预览图（用于返回Base64）和下载图
        fig.savefig(preview_path, dpi=params.dpi, bbox_inches='tight')
        fig.savefig(download_path, dpi=300, bbox_inches='tight')
        plt.close(fig)

        # 读取预览图并转换为Base64
        import base64
        with open(preview_path, 'rb') as f:
            preview_base64 = base64.b64encode(f.read()).decode('utf-8')

        # 清理预览文件
        try:
            preview_path.unlink()
        except Exception:
            pass

        return {
            "success": True,
            "message": "图形生成成功",
            "session_id": session_id,
            "preview_image": f"data:image/png;base64,{preview_base64}",
            "download_url": f"/api/download/{session_id}/pdf"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"图形生成失败: {str(e)}")


@app.get("/api/download/{session_id}/{file_type}")
async def download_file(session_id: str, file_type: str):
    """下载生成的文件"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions[session_id]
    session.update_access()

    preview_dir = UPLOAD_DIR / "previews"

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


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """删除会话和关联文件"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions.pop(session_id)

    if session.file_path and session.file_path.exists():
        try:
            session.file_path.unlink()
        except Exception:
            pass

    return {"success": True, "message": "会话已删除"}


@app.get("/api/sessions")
async def list_sessions():
    """列出所有活跃会话（调试用）"""
    cleanup_expired_sessions()
    return {
        "active_sessions": len(sessions),
        "sessions": [
            {
                "session_id": sid,
                "created_at": s.created_at.isoformat(),
                "last_accessed": s.last_accessed.isoformat(),
                "file_exists": s.file_path.exists() if s.file_path else False
            }
            for sid, s in sessions.items()
        ]
    }


# ============ 启动入口 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
