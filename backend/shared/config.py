"""
共享配置模块
"""

from pathlib import Path
from typing import Dict, Any

# 基础配置
BASE_PORT = 8001
PLOT_PORT = 8002

# 获取 backend 根目录（向上找两层）
BACKEND_ROOT = Path(__file__).resolve().parent.parent

# 文件存储配置 - 使用 backend 根目录下的 uploads
UPLOAD_DIR = BACKEND_ROOT / "uploads"
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
SESSION_TIMEOUT_MINUTES = 30

# 确保上传目录存在
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 会话存储（用于服务间共享）
# 在实际生产环境中应使用 Redis
_sessions_storage: Dict[str, Any] = {}


def get_sessions() -> Dict[str, Any]:
    """获取会话存储引用"""
    return _sessions_storage


def cleanup_sessions(sessions: Dict):
    """清理过期会话"""
    from datetime import datetime, timedelta

    expired_ids = [sid for sid, session in sessions.items()
                   if datetime.now() - session.last_accessed > timedelta(minutes=SESSION_TIMEOUT_MINUTES)]

    for sid in expired_ids:
        session = sessions.pop(sid)
        # 清理 h5ad 文件
        if session.file_path and session.file_path.exists():
            try:
                session.file_path.unlink()
            except Exception:
                pass

        # 清理预览文件
        preview_dir = UPLOAD_DIR / "previews"
        for f in preview_dir.glob(f"{sid}_*"):
            try:
                f.unlink()
            except Exception:
                pass
