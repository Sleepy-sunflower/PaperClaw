"""读取启动所需的环境变量。"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

EMBEDDING_DIMENSION = 2048


@dataclass(frozen=True)
class Settings:
    """应用启动后持有的配置。"""

    database_url: str


def load_settings() -> Settings:
    """读取配置。缺少数据库连接时在接受请求前退出。"""
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url.strip():
        print("missing required setting: DATABASE_URL", file=sys.stderr)
        raise SystemExit(1)
    return Settings(database_url=database_url)


def load_embedding_settings() -> tuple[str, str, str] | None:
    """读取入库和向量检索共用的嵌入配置。"""
    base_url = os.environ.get("EMBEDDING_BASE_URL", "").strip()
    api_key = os.environ.get("EMBEDDING_API_KEY", "").strip()
    model = os.environ.get("EMBEDDING_MODEL", "").strip()
    dim = os.environ.get("EMBEDDING_DIM", "").strip()
    if not base_url or not api_key or not model:
        return None
    try:
        if int(dim) != EMBEDDING_DIMENSION:
            return None
    except ValueError:
        return None
    return base_url, api_key, model
