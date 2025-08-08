"""
聊天会话相关API端点 - 兼容前端调用路径
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger
from pydantic import BaseModel

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.conversation import Conversation, Message, MessageRole, ConversationStatus
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, ConversationUpdate,
    MessageCreate, MessageResponse, ChatRequest, ChatResponse
)

router = APIRouter()


# 兼容前端期望的数据结构
class ChatSessionResponse(BaseModel):
    id: int
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0
    last_message: Optional[str] = None

    class Config:
        from_attributes = True


class ChatMessageResponse(BaseModel):
    id: int
    content: str
    role: str
    created_at: str
    agent_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    title: str
    metadata: Optional[Dict[str, Any]] = None


@router.get("/sessions", response_model=List[ChatSessionResponse], summary="获取聊天会话列表")
async def get_chat_sessions(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的聊天会话列表"""
    try:
        # 查询用户的对话列表
        conversations = db.query(Conversation).filter(
            Conversation.user_id == current_user.id
        ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
        
        sessions = []
        for conv in conversations:
            # 获取消息数量
            message_count = db.query(Message).filter(Message.conversation_id == conv.id).count()
            
            # 获取最后一条消息
            last_message_obj = db.query(Message).filter(
                Message.conversation_id == conv.id
            ).order_by(Message.created_at.desc()).first()
            
            last_message = last_message_obj.content[:100] + "..." if last_message_obj and len(last_message_obj.content) > 100 else last_message_obj.content if last_message_obj else None
            
            sessions.append(ChatSessionResponse(
                id=conv.id,
                title=conv.title,
                created_at=conv.created_at.isoformat(),
                updated_at=conv.updated_at.isoformat(),
                message_count=message_count,
                last_message=last_message
            ))
        
        logger.info(f"用户 {current_user.username} 获取聊天会话列表，数量: {len(sessions)}")
        return sessions
        
    except Exception as e:
        logger.error(f"获取聊天会话列表失败: {e}")
        return []


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse, summary="获取聊天会话详情")
async def get_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取指定聊天会话的详情"""
    conversation = db.query(Conversation).filter(
        Conversation.id == session_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    # 获取消息数量和最后一条消息
    message_count = db.query(Message).filter(Message.conversation_id == session_id).count()
    last_message_obj = db.query(Message).filter(
        Message.conversation_id == session_id
    ).order_by(Message.created_at.desc()).first()
    
    last_message = last_message_obj.content if last_message_obj else None
    
    return ChatSessionResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at.isoformat(),
        updated_at=conversation.updated_at.isoformat(),
        message_count=message_count,
        last_message=last_message
    )


@router.post("/sessions", response_model=ChatSessionResponse, summary="创建聊天会话")
async def create_chat_session(
    session_data: ChatSessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的聊天会话"""
    new_conversation = Conversation(
        title=session_data.title,
        user_id=current_user.id,
        status=ConversationStatus.ACTIVE,
        metadata=session_data.metadata
    )
    
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    
    logger.info(f"用户 {current_user.username} 创建聊天会话: {new_conversation.title}")
    
    return ChatSessionResponse(
        id=new_conversation.id,
        title=new_conversation.title,
        created_at=new_conversation.created_at.isoformat(),
        updated_at=new_conversation.updated_at.isoformat(),
        message_count=0,
        last_message=None
    )


@router.delete("/sessions/{session_id}", summary="删除聊天会话")
async def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除指定的聊天会话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == session_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    # 删除相关的消息（由于外键关系，可能需要先删除消息）
    db.query(Message).filter(Message.conversation_id == session_id).delete()
    
    # 删除会话
    db.delete(conversation)
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除聊天会话: {conversation.title}")
    
    return {"message": "会话删除成功"}


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageResponse], summary="获取会话消息")
async def get_session_messages(
    session_id: int,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取指定会话的消息列表"""
    # 验证会话是否存在且属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == session_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == session_id
    ).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
    
    return [
        ChatMessageResponse(
            id=msg.id,
            content=msg.content,
            role=msg.role.value if hasattr(msg.role, 'value') else str(msg.role),
            created_at=msg.created_at.isoformat(),
            agent_type=msg.agent_type,
            metadata=msg.metadata
        )
        for msg in messages
    ]


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageResponse, summary="发送消息")
async def send_message(
    session_id: int,
    message_data: Dict[str, Any],  # 接受灵活的消息数据格式
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """在指定会话中发送消息"""
    # 验证会话是否存在且属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == session_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    # 从请求数据中提取消息内容
    content = message_data.get("content", "")
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="消息内容不能为空"
        )
    
    # 创建用户消息
    user_message = Message(
        content=content,
        role=MessageRole.USER,
        conversation_id=session_id,
        metadata=message_data.get("metadata")
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    # 更新会话的最后更新时间
    from datetime import datetime
    conversation.updated_at = datetime.utcnow()
    db.commit()
    
    # TODO: 这里可以集成实际的AI回复逻辑
    # 暂时返回一个简单的确认回复
    assistant_response = "我已收到您的消息，正在处理中..."
    
    assistant_message = Message(
        content=assistant_response,
        role=MessageRole.ASSISTANT,
        conversation_id=session_id,
        agent_type="chat_assistant"
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    logger.info(f"用户 {current_user.username} 在会话 {session_id} 中发送消息")
    
    return ChatMessageResponse(
        id=assistant_message.id,
        content=assistant_message.content,
        role=assistant_message.role.value if hasattr(assistant_message.role, 'value') else str(assistant_message.role),
        created_at=assistant_message.created_at.isoformat(),
        agent_type=assistant_message.agent_type,
        metadata=assistant_message.metadata
    )


# 兼容性接口：支持直接聊天（不需要创建会话）
@router.post("/", summary="直接聊天接口")
async def direct_chat(
    message_data: Dict[str, Any],
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """直接聊天接口，自动创建或使用现有会话"""
    message = message_data.get("message", "")
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="消息内容不能为空"
        )
    
    # 查找或创建默认会话
    default_session = db.query(Conversation).filter(
        Conversation.user_id == current_user.id,
        Conversation.title == "默认会话"
    ).first()
    
    if not default_session:
        default_session = Conversation(
            title="默认会话",
            user_id=current_user.id,
            status=ConversationStatus.ACTIVE
        )
        db.add(default_session)
        db.commit()
        db.refresh(default_session)
    
    # 使用现有的发送消息逻辑
    return await send_message(default_session.id, message_data, current_user, db)