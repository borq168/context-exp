"""
统计数据相关API端点
"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.file import File
from app.models.audit import AuditRule, AuditTask, AuditResult
from app.models.conversation import Conversation, Message

router = APIRouter()


@router.get("/dashboard", summary="获取首页统计数据")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取首页仪表板统计数据"""
    try:
        # 统计用户的文件数量
        total_files = db.query(File).filter(File.owner_id == current_user.id).count()
        
        # 统计审计配置数量（使用审计规则作为配置）
        total_configs = db.query(AuditRule).filter(AuditRule.creator_id == current_user.id).count()
        
        # 统计审计结果数量
        total_results = db.query(AuditResult).join(AuditTask).filter(
            AuditTask.creator_id == current_user.id
        ).count()
        
        # 统计今日上传文件数量
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_uploads = db.query(File).filter(
            File.owner_id == current_user.id,
            File.created_at >= today_start
        ).count()
        
        # 获取最近活动（最近的文件上传、审计任务、对话等）
        recent_activity = []
        
        # 最近的文件上传
        recent_files = db.query(File).filter(
            File.owner_id == current_user.id
        ).order_by(File.created_at.desc()).limit(3).all()
        
        for file in recent_files:
            recent_activity.append({
                "id": f"file_{file.id}",
                "type": "file_upload",
                "description": f"上传文件: {file.original_name}",
                "timestamp": file.created_at.isoformat()
            })
        
        # 最近的审计任务
        recent_tasks = db.query(AuditTask).filter(
            AuditTask.creator_id == current_user.id
        ).order_by(AuditTask.created_at.desc()).limit(2).all()
        
        for task in recent_tasks:
            recent_activity.append({
                "id": f"task_{task.id}",
                "type": "audit_task",
                "description": f"审计任务: {task.name}",
                "timestamp": task.created_at.isoformat()
            })
        
        # 最近的对话
        recent_conversations = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).order_by(Conversation.updated_at.desc()).limit(2).all()
        
        for conv in recent_conversations:
            recent_activity.append({
                "id": f"conversation_{conv.id}",
                "type": "conversation",
                "description": f"对话: {conv.title}",
                "timestamp": conv.updated_at.isoformat()
            })
        
        # 按时间排序活动
        recent_activity.sort(key=lambda x: x['timestamp'], reverse=True)
        recent_activity = recent_activity[:5]  # 只保留最近5条
        
        logger.info(f"用户 {current_user.username} 获取仪表板统计数据")
        
        return {
            "totalFiles": total_files,
            "totalConfigs": total_configs,
            "totalResults": total_results,
            "todayUploads": today_uploads,
            "recentActivity": recent_activity
        }
        
    except Exception as e:
        logger.error(f"获取仪表板统计数据失败: {e}")
        # 返回默认值，避免前端报错
        return {
            "totalFiles": 0,
            "totalConfigs": 0,
            "totalResults": 0,
            "todayUploads": 0,
            "recentActivity": []
        }


@router.get("/usage", summary="获取使用统计数据")
async def get_usage_stats(
    start_date: str = Query(..., description="开始日期 (YYYY-MM-DD)"),
    end_date: str = Query(..., description="结束日期 (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取指定时间范围内的使用统计数据"""
    try:
        # 解析日期
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)  # 包含结束日期
        
        # 按日统计文件上传量
        daily_uploads = db.query(
            func.date(File.created_at).label('date'),
            func.count(File.id).label('count')
        ).filter(
            File.owner_id == current_user.id,
            File.created_at >= start_dt,
            File.created_at < end_dt
        ).group_by(func.date(File.created_at)).all()
        
        # 按日统计审计任务数量
        daily_audits = db.query(
            func.date(AuditTask.created_at).label('date'),
            func.count(AuditTask.id).label('count')
        ).filter(
            AuditTask.creator_id == current_user.id,
            AuditTask.created_at >= start_dt,
            AuditTask.created_at < end_dt
        ).group_by(func.date(AuditTask.created_at)).all()
        
        # 按日统计对话数量
        daily_conversations = db.query(
            func.date(Conversation.created_at).label('date'),
            func.count(Conversation.id).label('count')
        ).filter(
            Conversation.user_id == current_user.id,
            Conversation.created_at >= start_dt,
            Conversation.created_at < end_dt
        ).group_by(func.date(Conversation.created_at)).all()
        
        # 文件类型统计
        file_types = db.query(
            File.file_type,
            func.count(File.id).label('count'),
            func.sum(File.file_size).label('total_size')
        ).filter(
            File.owner_id == current_user.id,
            File.created_at >= start_dt,
            File.created_at < end_dt
        ).group_by(File.file_type).all()
        
        # 存储使用情况
        total_storage = db.query(
            func.sum(File.file_size)
        ).filter(
            File.owner_id == current_user.id
        ).scalar() or 0
        
        logger.info(f"用户 {current_user.username} 获取使用统计数据: {start_date} - {end_date}")
        
        return {
            "period": {
                "start_date": start_date,
                "end_date": end_date
            },
            "daily_stats": {
                "uploads": [{"date": str(item.date), "count": item.count} for item in daily_uploads],
                "audits": [{"date": str(item.date), "count": item.count} for item in daily_audits],
                "conversations": [{"date": str(item.date), "count": item.count} for item in daily_conversations]
            },
            "file_types": [
                {
                    "type": item.file_type.value if hasattr(item.file_type, 'value') else str(item.file_type),
                    "count": item.count,
                    "total_size": item.total_size or 0
                }
                for item in file_types
            ],
            "storage": {
                "total_used": total_storage,
                "total_limit": 10 * 1024 * 1024 * 1024,  # 10GB 示例限制
                "usage_percentage": min(100, (total_storage / (10 * 1024 * 1024 * 1024)) * 100)
            }
        }
        
    except ValueError as e:
        logger.error(f"日期格式错误: {e}")
        return {"error": "日期格式错误，请使用 YYYY-MM-DD 格式"}
    except Exception as e:
        logger.error(f"获取使用统计数据失败: {e}")
        return {
            "period": {"start_date": start_date, "end_date": end_date},
            "daily_stats": {"uploads": [], "audits": [], "conversations": []},
            "file_types": [],
            "storage": {"total_used": 0, "total_limit": 0, "usage_percentage": 0}
        }


@router.get("/summary", summary="获取统计摘要")
async def get_stats_summary(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的整体统计摘要"""
    try:
        # 基础统计
        total_files = db.query(File).filter(File.owner_id == current_user.id).count()
        total_conversations = db.query(Conversation).filter(Conversation.user_id == current_user.id).count()
        total_messages = db.query(Message).join(Conversation).filter(
            Conversation.user_id == current_user.id
        ).count()
        
        # 最活跃的文件类型
        most_used_file_type = db.query(
            File.file_type,
            func.count(File.id).label('count')
        ).filter(
            File.owner_id == current_user.id
        ).group_by(File.file_type).order_by(func.count(File.id).desc()).first()
        
        # 注册时长（天数）
        days_since_registration = (datetime.now() - current_user.created_at).days
        
        return {
            "user_profile": {
                "username": current_user.username,
                "registration_date": current_user.created_at.isoformat(),
                "days_since_registration": days_since_registration
            },
            "totals": {
                "files": total_files,
                "conversations": total_conversations,
                "messages": total_messages
            },
            "insights": {
                "most_used_file_type": most_used_file_type.file_type.value if most_used_file_type else None,
                "avg_files_per_day": round(total_files / max(days_since_registration, 1), 2)
            }
        }
        
    except Exception as e:
        logger.error(f"获取统计摘要失败: {e}")
        return {
            "user_profile": {"username": current_user.username, "days_since_registration": 0},
            "totals": {"files": 0, "conversations": 0, "messages": 0},
            "insights": {"most_used_file_type": None, "avg_files_per_day": 0}
        }