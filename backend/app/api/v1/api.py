"""
API v1路由汇总
"""
from fastapi import APIRouter

# 基础与核心功能（必须）
from .endpoints import auth, files, file_collections, workspace, audit, conversation, stats, chat, settings

api_router = APIRouter()

# 包含各个功能模块的路由（核心）
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(files.router, prefix="/files", tags=["文件管理"])
api_router.include_router(file_collections.router, prefix="/file-collections", tags=["文件集管理"])
api_router.include_router(workspace.router, prefix="/workspace", tags=["工作空间管理"])
api_router.include_router(audit.router, prefix="/audit", tags=["审计分析"])
api_router.include_router(conversation.router, prefix="/conversation", tags=["对话管理"])

# 可选模块（依赖较重，按可用性动态加载）
try:
    from .endpoints import agents  # noqa: F401
    api_router.include_router(agents.router, prefix="/agents", tags=["智能代理"])
except Exception:
    # 忽略智能代理模块加载失败，保证核心功能可用
    pass

# 新增的API模块
api_router.include_router(stats.router, prefix="/stats", tags=["统计数据"])
api_router.include_router(chat.router, prefix="/chat", tags=["聊天会话"])
api_router.include_router(settings.router, prefix="/settings", tags=["系统设置"])