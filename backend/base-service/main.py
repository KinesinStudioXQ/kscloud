"""
基础服务 - 用户、会话和数据管理 API
端口: 8001
"""

import uuid
import asyncio
from pathlib import Path

import anndata as ad
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import aiofiles

# 添加 shared 目录到路径
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.config import (
    UPLOAD_DIR, MAX_FILE_SIZE, SESSION_TIMEOUT_MINUTES,
    get_sessions, cleanup_sessions
)
from shared.models import Session

# ============ FastAPI 应用 ============

app = FastAPI(
    title="KinesinStudio Base Service",
    description="用户、会话和数据管理服务",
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
    """清理过期会话和 orphaned 文件"""
    sessions = get_sessions()
    preview_dir = UPLOAD_DIR / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)

    # 1. 清理内存中过期的会话
    expired_ids = [sid for sid, session in sessions.items()
                   if session.is_expired(SESSION_TIMEOUT_MINUTES)]

    for sid in expired_ids:
        session = sessions.pop(sid)
        _cleanup_session_files(session, preview_dir)

    # 2. 清理 orphaned 文件（磁盘上有但内存中没有的文件）
    cleanup_orphaned_files(sessions, preview_dir)


def _cleanup_session_files(session, preview_dir):
    """清理单个会话的文件"""
    # 清理 h5ad 文件
    if session.file_path and session.file_path.exists():
        try:
            session.file_path.unlink()
            print(f"[清理] 删除文件: {session.file_path.name}")
        except Exception as e:
            print(f"[清理] 删除文件失败: {e}")

    # 清理预览文件
    for f in preview_dir.glob(f"{session.session_id}_*"):
        try:
            f.unlink()
            print(f"[清理] 删除预览: {f.name}")
        except Exception:
            pass

    # 释放内存
    if session.adata is not None:
        try:
            del session.adata
        except Exception:
            pass


def cleanup_orphaned_files(sessions, preview_dir, cleanup_orphaned=True):
    """清理 orphaned 文件（没有对应会话的文件）

    Args:
        sessions: 当前活跃的会话字典
        preview_dir: 预览文件目录
        cleanup_orphaned: 是否清理 orphaned 文件（启动时设为 False 避免误删）
    """
    import time

    # 获取内存中所有会话的 session_id
    active_session_ids = set(sessions.keys())

    # 清理 orphaned h5ad 文件
    if UPLOAD_DIR.exists():
        for f in UPLOAD_DIR.glob("*.h5ad"):
            # 文件名格式: {session_id}_{filename}
            parts = f.stem.split("_")
            if len(parts) >= 1:
                file_session_id = parts[0]

                # 如果在活跃会话中，跳过
                if file_session_id in active_session_ids:
                    continue

                # 如果不清理 orphaned，跳过（启动时）
                if not cleanup_orphaned:
                    # 但检查文件是否真的很旧（比如超过 24 小时）
                    file_age_hours = (time.time() - f.stat().st_mtime) / 3600
                    if file_age_hours < 24:  # 24 小时内的文件不清理
                        continue

                try:
                    f.unlink()
                    print(f"[清理] 删除 orphaned 文件: {f.name}")
                except Exception as e:
                    print(f"[清理] 删除 orphaned 文件失败: {e}")

    # 清理 orphaned 预览文件
    if preview_dir.exists():
        for f in preview_dir.glob("*"):
            # 提取 session_id (文件名格式: {session_id}_xxx.ext)
            parts = f.stem.split("_")
            if len(parts) >= 1:
                file_session_id = parts[0]

                # 如果在活跃会话中，跳过
                if file_session_id in active_session_ids:
                    continue

                # 如果不清理 orphaned，跳过（启动时）
                if not cleanup_orphaned:
                    file_age_hours = (time.time() - f.stat().st_mtime) / 3600
                    if file_age_hours < 24:
                        continue

                try:
                    f.unlink()
                    print(f"[清理] 删除 orphaned 预览: {f.name}")
                except Exception:
                    pass


async def cleanup_task():
    """定期清理任务的异步包装"""
    while True:
        await asyncio.sleep(60)
        cleanup_expired_sessions()


# ============ API 端点 ============

@app.on_event("startup")
async def startup_event():
    """启动时启动后台任务"""
    print("[启动] 后台清理任务已启动（每 60 秒执行一次）")
    asyncio.create_task(cleanup_task())


@app.get("/")
async def root():
    """服务健康检查"""
    return {"status": "ok", "service": "base", "message": "基础服务运行中"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "base"}


# ============ 会话管理 API ============

@app.post("/api/session")
async def create_session():
    """创建新会话"""
    session_id = str(uuid.uuid4())
    sessions = get_sessions()
    sessions[session_id] = Session(session_id=session_id)
    return {"session_id": session_id}


@app.get("/api/sessions")
async def list_sessions():
    """列出所有活跃会话（调试用）"""
    sessions = get_sessions()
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


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """删除会话和关联文件"""
    sessions = get_sessions()
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions.pop(session_id)

    if session.file_path and session.file_path.exists():
        try:
            session.file_path.unlink()
        except Exception:
            pass

    # 清理预览文件
    preview_dir = UPLOAD_DIR / "previews"
    for f in preview_dir.glob(f"{session_id}_*"):
        try:
            f.unlink()
        except Exception:
            pass

    return {"success": True, "message": "会话已删除"}


# ============ 数据上传 API ============

@app.post("/api/upload/{session_id}")
async def upload_file(session_id: str, file: UploadFile = File(...)):
    """上传 h5ad 文件"""
    sessions = get_sessions()
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="会话不存在")

    session = sessions[session_id]

    # 检查文件类型
    if not file.filename.endswith(('.h5ad', '.hdf5')):
        raise HTTPException(status_code=400, detail="仅支持 .h5ad 格式文件")

    # 检查文件大小
    content = await file.read()
    file_size = len(content)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"文件大小超过 {MAX_FILE_SIZE // (1024*1024)} MB 限制")

    # 保存文件
    file_path = UPLOAD_DIR / f"{session_id}_{file.filename}"
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)

    # 更新会话
    session.file_path = file_path
    session.update_access()

    # 读取 AnnData 对象以验证文件有效性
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
        raise HTTPException(status_code=400, detail=f"无效的 h5ad 文件: {str(e)}")


@app.get("/api/data/{session_id}")
async def get_data_info(session_id: str):
    """获取已上传数据的信息"""
    sessions = get_sessions()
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


# ============ 启动入口 ============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
