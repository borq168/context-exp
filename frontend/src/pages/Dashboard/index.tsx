import React, { useEffect, useState, useCallback, useRef } from 'react';
import { Row, Col, Card, Statistic, List, Button, Avatar, Timeline } from 'antd';
import {
  FileTextOutlined,
  SettingOutlined,
  CheckCircleOutlined,
  UploadOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useAppStore } from '@/stores';
import { statsApi } from '@/services/api';
import './index.less';

// 缓存配置
const CACHE_DURATION = 30000; // 30秒缓存

interface DashboardStats {
  totalFiles: number;
  totalConfigs: number;
  totalResults: number;
  todayUploads: number;
  recentActivity: Array<{
    id: string;
    type: string;
    description: string;
    timestamp: string;
  }>;
}

export default function Dashboard() {
  const navigate = useNavigate();
  const { setPageTitle, setBreadcrumbs } = useAppStore();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  
  // 缓存相关状态
  const cacheRef = useRef<{ data: DashboardStats | null; timestamp: number }>({ 
    data: null, 
    timestamp: 0 
  });
  const loadingRef = useRef(false); // 防止重复请求

  useEffect(() => {
    setPageTitle('首页');
    setBreadcrumbs([]);
    loadDashboardStats();
  }, [setPageTitle, setBreadcrumbs]);

  const loadDashboardStats = useCallback(async (forceRefresh = false) => {
    const now = Date.now();
    
    // 检查缓存是否有效
    if (!forceRefresh && 
        cacheRef.current.data && 
        (now - cacheRef.current.timestamp < CACHE_DURATION)) {
      console.log('使用缓存数据');
      setStats(cacheRef.current.data);
      setLoading(false);
      return;
    }
    
    // 防止重复请求
    if (loadingRef.current) {
      console.log('正在加载中，跳过重复请求');
      return;
    }
    
    try {
      loadingRef.current = true;
      setLoading(true);
      console.log('从服务器获取仪表板数据');
      
      const response = await statsApi.getDashboardStats();
      const data = response.data;
      
      // 更新缓存
      cacheRef.current = {
        data,
        timestamp: now
      };
      
      setStats(data);
    } catch (error) {
      console.error('Failed to load dashboard stats:', error);
    } finally {
      setLoading(false);
      loadingRef.current = false;
    }
  }, []);

  const quickActions = [
    {
      title: '上传文件',
      description: '上传需要审计的文档',
      icon: <UploadOutlined />,
      action: () => navigate('/files'),
      color: '#1890ff',
    },
    {
      title: '创建配置',
      description: '新建审计配置规则',
      icon: <SettingOutlined />,
      action: () => navigate('/audit/config'),
      color: '#52c41a',
    },
    {
      title: '查看结果',
      description: '查看审计分析结果',
      icon: <CheckCircleOutlined />,
      action: () => navigate('/audit/results'),
      color: '#faad14',
    },
    {
      title: '智能对话',
      description: '与AI助手交流',
      icon: <FileTextOutlined />,
      action: () => navigate('/chat'),
      color: '#722ed1',
    },
  ];

  return (
    <div className="dashboard">
      {/* 统计卡片 */}
      <Row gutter={[16, 16]} className="stats-cards">
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="文件总数"
              value={stats?.totalFiles || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="配置数量"
              value={stats?.totalConfigs || 0}
              prefix={<SettingOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="分析结果"
              value={stats?.totalResults || 0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="今日上传"
              value={stats?.todayUploads || 0}
              prefix={<UploadOutlined />}
              suffix={
                <ArrowUpOutlined style={{ color: '#52c41a', fontSize: '12px' }} />
              }
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        {/* 快速操作 */}
        <Col xs={24} lg={12}>
          <Card title="快速操作" className="quick-actions-card">
            <Row gutter={[12, 12]}>
              {quickActions.map((action, index) => (
                <Col xs={12} key={index}>
                  <Card
                    hoverable
                    className="quick-action-item"
                    onClick={action.action}
                    style={{ borderColor: action.color }}
                  >
                    <div className="action-icon" style={{ color: action.color }}>
                      {action.icon}
                    </div>
                    <div className="action-content">
                      <h4>{action.title}</h4>
                      <p>{action.description}</p>
                    </div>
                  </Card>
                </Col>
              ))}
            </Row>
          </Card>
        </Col>

        {/* 最近活动 */}
        <Col xs={24} lg={12}>
          <Card 
            title="最近活动" 
            extra={
              <Button type="link" onClick={() => navigate('/reports')}>
                查看更多
              </Button>
            }
          >
            <Timeline
              items={stats?.recentActivity?.map(activity => ({
                children: (
                  <div>
                    <div className="activity-description">
                      {activity.description}
                    </div>
                    <div className="activity-time">
                      {new Date(activity.timestamp).toLocaleString()}
                    </div>
                  </div>
                ),
              })) || []}
            />
          </Card>
        </Col>
      </Row>

      {/* 系统状态 */}
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24}>
          <Card title="系统状态">
            <Row gutter={[16, 16]}>
              <Col xs={24} sm={8}>
                <div className="status-item">
                  <div className="status-indicator status-good"></div>
                  <span>文件上传服务</span>
                  <span className="status-text">正常</span>
                </div>
              </Col>
              
              <Col xs={24} sm={8}>
                <div className="status-item">
                  <div className="status-indicator status-good"></div>
                  <span>AI分析引擎</span>
                  <span className="status-text">正常</span>
                </div>
              </Col>
              
              <Col xs={24} sm={8}>
                <div className="status-item">
                  <div className="status-indicator status-good"></div>
                  <span>数据库连接</span>
                  <span className="status-text">正常</span>
                </div>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  );
}