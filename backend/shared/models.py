"""
共享数据模型
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, field

from pydantic import BaseModel


@dataclass
class Session:
    """会话数据类"""
    session_id: str
    file_path: Optional[Path] = None
    adata: Optional = None  # AnnData 对象，Plot Service 使用
    created_at: datetime = field(default_factory=datetime.now)
    last_accessed: datetime = field(default_factory=datetime.now)

    def is_expired(self, timeout_minutes: int = 30) -> bool:
        """检查会话是否过期"""
        return datetime.now() - self.last_accessed > timedelta(minutes=timeout_minutes)

    def update_access(self):
        """更新最后访问时间"""
        self.last_accessed = datetime.now()


# ============ Pydantic Models ============

class PlotParams(BaseModel):
    """绘图参数模型"""
    # 基础参数
    basis: str = "umap"  # umap 或 tsne
    color: Optional[List[str]] = None  # 分类变量列名
    continuous_color: Optional[List[str]] = None  # 连续变量列名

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


class PlotResponse(BaseModel):
    """绘图响应模型"""
    success: bool
    message: str
    session_id: Optional[str] = None
    preview_url: Optional[str] = None
    download_url: Optional[str] = None

