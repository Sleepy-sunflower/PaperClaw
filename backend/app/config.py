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


@dataclass(frozen=True, repr=False)
class ChatSettings:
    """只在服务端使用的对话网关配置。"""

    base_url: str
    api_key: str
    model: str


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


def load_chat_settings() -> ChatSettings | None:
    """读取本次问答所需的对话配置，缺失时由问答接口处理。"""
    base_url = os.environ.get("LLM_BASE_URL", "").strip()
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    model = os.environ.get("LLM_MODEL", "").strip()
    if not (base_url and api_key and model):
        return None
    return ChatSettings(base_url, api_key, model)
