"""
对话管理相关API端点
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.api.v1.endpoints.auth import get_current_active_user
from app.models.user import User
from app.models.conversation import Conversation, Message, MessageRole, ConversationStatus
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, ConversationUpdate,
    MessageCreate, MessageResponse, ChatRequest, ChatResponse
)

router = APIRouter()


@router.post("/", response_model=ConversationResponse, summary="创建对话")
async def create_conversation(
    conversation_data: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的对话"""
    new_conversation = Conversation(
        title=conversation_data.title,
        user_id=current_user.id,
        context_id=conversation_data.context_id,
        status=ConversationStatus.ACTIVE,
        metadata=conversation_data.metadata
    )
    
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    
    logger.info(f"用户 {current_user.username} 创建对话: {new_conversation.title}")
    
    return new_conversation


@router.get("/", response_model=List[ConversationResponse], summary="获取对话列表")
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    status: Optional[ConversationStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的对话列表"""
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    
    if status:
        query = query.filter(Conversation.status == status)
    
    conversations = query.order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    return conversations


@router.get("/{conversation_id}", response_model=ConversationResponse, summary="获取对话详情")
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取对话详情"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    return conversation


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse], summary="获取对话消息")
async def get_conversation_messages(
    conversation_id: int,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取对话的所有消息"""
    # 验证对话是否存在且属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
    
    return messages


@router.post("/{conversation_id}/messages", response_model=MessageResponse, summary="发送消息")
async def create_message(
    conversation_id: int,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """在对话中发送消息"""
    # 验证对话是否存在且属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 创建新消息
    new_message = Message(
        content=message_data.content,
        role=message_data.role,
        conversation_id=conversation_id,
        metadata=message_data.metadata,
        agent_type=message_data.agent_type,
        tool_calls=message_data.tool_calls
    )
    
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    
    return new_message


@router.post("/chat", response_model=ChatResponse, summary="智能对话")
async def chat(
    chat_data: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """智能对话接口"""
    # 获取或创建对话
    if chat_data.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == chat_data.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在"
            )
    else:
        # 创建新对话
        conversation = Conversation(
            title=chat_data.message[:50] + "..." if len(chat_data.message) > 50 else chat_data.message,
            user_id=current_user.id,
            context_id=chat_data.context_id,
            status=ConversationStatus.ACTIVE
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        content=chat_data.message,
        role=MessageRole.USER,
        conversation_id=conversation.id,
        metadata={"context_id": chat_data.context_id} if chat_data.context_id else None
    )
    db.add(user_message)
    db.commit()
    
    # TODO: 调用Agent处理消息并生成回复
    # 这里应该集成LangChain Agent
    assistant_response = "这是一个示例回复。真实实现中会调用Agent进行处理。"
    
    # 保存助手回复  
    assistant_message = Message(
        content=assistant_response,
        role=MessageRole.ASSISTANT,
        conversation_id=conversation.id,
        agent_type="planner_agent"
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    return ChatResponse(
        conversation_id=conversation.id,
        message_id=assistant_message.id,
        response=assistant_response,
        agent_type="planner_agent"
    )


@router.put("/{conversation_id}", response_model=ConversationResponse, summary="更新对话")
async def update_conversation(
    conversation_id: int,
    conversation_data: ConversationUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新对话信息"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    # 更新字段
    update_data = conversation_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(conversation, field, value)
    
    db.commit()
    db.refresh(conversation)
    
    return conversation


@router.delete("/{conversation_id}", summary="删除对话")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除对话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    db.delete(conversation)
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除对话: {conversation.title}")
    
    return {"message": "对话删除成功"}