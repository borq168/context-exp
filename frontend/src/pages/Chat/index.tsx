import React, { useEffect, useState, useRef } from 'react';
import { 
  Layout, 
  Input, 
  Button, 
  List, 
  Avatar, 
  Card, 
  Space,
  message,
  Empty,
  Spin,
} from 'antd';
import {
  SendOutlined,
  RobotOutlined,
  UserOutlined,
  MessageOutlined,
  PlusOutlined,
} from '@ant-design/icons';
import { useAppStore } from '@/stores';
import { chatApi } from '@/services/api';
import type { ChatSession, ChatMessage } from '@/types';
import './index.less';

const { Sider, Content } = Layout;
const { TextArea } = Input;

export default function Chat() {
  const { setPageTitle, setBreadcrumbs } = useAppStore();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSession, setCurrentSession] = useState<ChatSession | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    setPageTitle('智能对话');
    setBreadcrumbs([{ title: '智能对话' }]);
    loadSessions();
  }, [setPageTitle, setBreadcrumbs]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // 加载会话列表
  const loadSessions = async () => {
    try {
      setLoading(true);
      const response = await chatApi.getSessions({ page: 1, pageSize: 50 });
      setSessions(response.data.items);
      
      // 如果有会话，默认选择第一个
      if (response.data.items.length > 0 && !currentSession) {
        selectSession(response.data.items[0]);
      }
    } catch (error) {
      console.error('Failed to load sessions:', error);
    } finally {
      setLoading(false);
    }
  };

  // 选择会话
  const selectSession = async (session: ChatSession) => {
    setCurrentSession(session);
    setMessages(session.messages || []);
    
    // 如果消息为空，尝试从API加载
    if (!session.messages || session.messages.length === 0) {
      try {
        const response = await chatApi.getMessages(session.id);
        setMessages(response.data.items);
      } catch (error) {
        console.error('Failed to load messages:', error);
      }
    }
  };

  // 创建新会话
  const createNewSession = async () => {
    try {
      const title = `对话 ${new Date().toLocaleString()}`;
      const response = await chatApi.createSession(title);
      const newSession = response.data;
      
      setSessions(prev => [newSession, ...prev]);
      selectSession(newSession);
      message.success('创建新对话成功');
    } catch (error) {
      message.error('创建新对话失败');
    }
  };

  // 发送消息
  const sendMessage = async () => {
    if (!inputMessage.trim() || !currentSession || sending) {
      return;
    }

    const userMessage = inputMessage.trim();
    setInputMessage('');
    setSending(true);

    // 添加用户消息到界面
    const tempUserMessage: ChatMessage = {
      id: Date.now().toString(),
      type: 'user',
      content: userMessage,
      timestamp: new Date().toISOString(),
    };
    
    setMessages(prev => [...prev, tempUserMessage]);

    try {
      // 发送消息到API
      const response = await chatApi.sendMessage(currentSession.id, userMessage);
      const assistantMessage = response.data;
      
      // 添加助手回复
      setMessages(prev => [...prev, assistantMessage]);
      
      // 更新会话列表中的最新消息
      setSessions(prev => 
        prev.map(session => 
          session.id === currentSession.id
            ? { ...session, updatedAt: new Date().toISOString() }
            : session
        )
      );
    } catch (error) {
      message.error('发送消息失败');
      
      // 添加错误提示消息
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: '抱歉，我暂时无法回复您的消息，请稍后再试。',
        timestamp: new Date().toISOString(),
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setSending(false);
    }
  };

  // 处理按键事件
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // 渲染消息
  const renderMessage = (message: ChatMessage) => {
    const isUser = message.type === 'user';
    
    return (
      <div
        key={message.id}
        className={`message-item ${isUser ? 'user-message' : 'assistant-message'}`}
      >
        <Avatar
          icon={isUser ? <UserOutlined /> : <RobotOutlined />}
          size="small"
          style={{
            backgroundColor: isUser ? '#1890ff' : '#52c41a',
          }}
        />
        
        <div className="message-content">
          <div className="message-bubble">
            <div className="message-text">{message.content}</div>
            <div className="message-time">
              {new Date(message.timestamp).toLocaleTimeString()}
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="chat-page">
      <Layout className="chat-layout">
        {/* 会话侧边栏 */}
        <Sider
          width={280}
          theme="light"
          collapsible
          collapsed={collapsed}
          onCollapse={setCollapsed}
          className="chat-sider"
        >
          <div className="session-header">
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={createNewSession}
              block
            >
              {collapsed ? '' : '新建对话'}
            </Button>
          </div>
          
          <div className="session-list">
            <List
              loading={loading}
              dataSource={sessions}
              renderItem={(session) => (
                <List.Item
                  className={`session-item ${
                    currentSession?.id === session.id ? 'active' : ''
                  }`}
                  onClick={() => selectSession(session)}
                >
                  <List.Item.Meta
                    avatar={<MessageOutlined />}
                    title={
                      <div className="session-title">
                        {collapsed ? session.title.slice(0, 2) : session.title}
                      </div>
                    }
                    description={
                      !collapsed && (
                        <div className="session-time">
                          {new Date(session.updatedAt).toLocaleDateString()}
                        </div>
                      )
                    }
                  />
                </List.Item>
              )}
            />
          </div>
        </Sider>
        
        {/* 聊天主区域 */}
        <Content className="chat-content">
          {currentSession ? (
            <>
              {/* 消息区域 */}
              <div className="messages-container">
                {messages.length === 0 ? (
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description="开始与AI助手对话吧"
                  />
                ) : (
                  <>
                    {messages.map(renderMessage)}
                    {sending && (
                      <div className="message-item assistant-message">
                        <Avatar
                          icon={<RobotOutlined />}
                          size="small"
                          style={{ backgroundColor: '#52c41a' }}
                        />
                        <div className="message-content">
                          <div className="message-bubble">
                            <Spin size="small" />
                            <span style={{ marginLeft: 8 }}>AI正在思考中...</span>
                          </div>
                        </div>
                      </div>
                    )}
                  </>
                )}
                <div ref={messagesEndRef} />
              </div>
              
              {/* 输入区域 */}
              <div className="input-container">
                <div className="input-wrapper">
                  <TextArea
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={handleKeyPress}
                    placeholder="输入您的问题，按 Enter 发送，Shift+Enter 换行"
                    rows={3}
                    maxLength={1000}
                    showCount
                    disabled={sending}
                  />
                  
                  <Button
                    type="primary"
                    icon={<SendOutlined />}
                    onClick={sendMessage}
                    loading={sending}
                    disabled={!inputMessage.trim()}
                    className="send-button"
                  >
                    发送
                  </Button>
                </div>
              </div>
            </>
          ) : (
            <div className="no-session">
              <Empty
                description="请选择或创建一个对话"
                image={Empty.PRESENTED_IMAGE_SIMPLE}
              >
                <Button type="primary" onClick={createNewSession}>
                  创建新对话
                </Button>
              </Empty>
            </div>
          )}
        </Content>
      </Layout>
    </div>
  );
}