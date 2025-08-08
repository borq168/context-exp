import React from 'react';
import { 
  Typography, 
  Space, 
  Tag, 
  Descriptions, 
  Button, 
  Image,
  Divider,
  Empty,
  Progress,
  Card
} from 'antd';
import {
  FileTextOutlined,
  DownloadOutlined,
  EyeOutlined,
  EditOutlined,
  DeleteOutlined,
  CloseOutlined,
  FileImageOutlined,
  VideoCameraOutlined,
  SoundOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  InfoCircleOutlined
} from '@ant-design/icons';
import type { FileInfo } from '@/types';

const { Text, Title, Paragraph } = Typography;

interface FileDetailsPanelProps {
  file: FileInfo | null;
  onClose: () => void;
}

export const FileDetailsPanel: React.FC<FileDetailsPanelProps> = ({
  file,
  onClose,
}) => {
  if (!file) {
    return (
      <div className="file-details-empty">
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="选择文件查看详情"
        />
      </div>
    );
  }

  // 获取文件类型和图标
  const getFileTypeInfo = (fileName: string, mimeType: string) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    
    if (mimeType?.startsWith('image/')) {
      return { 
        icon: FileImageOutlined, 
        color: '#52c41a', 
        type: '图片文件',
        category: 'image'
      };
    } else if (mimeType?.startsWith('video/')) {
      return { 
        icon: VideoCameraOutlined, 
        color: '#722ed1', 
        type: '视频文件',
        category: 'video'
      };
    } else if (mimeType?.startsWith('audio/')) {
      return { 
        icon: SoundOutlined, 
        color: '#fa8c16', 
        type: '音频文件',
        category: 'audio'
      };
    } else if (ext === 'pdf') {
      return { 
        icon: FilePdfOutlined, 
        color: '#f5222d', 
        type: 'PDF文档',
        category: 'document'
      };
    } else if (['doc', 'docx'].includes(ext || '')) {
      return { 
        icon: FileWordOutlined, 
        color: '#1890ff', 
        type: 'Word文档',
        category: 'document'
      };
    } else {
      return { 
        icon: FileTextOutlined, 
        color: '#8c8c8c', 
        type: '文档',
        category: 'other'
      };
    }
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // 格式化日期
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const typeInfo = getFileTypeInfo(file.original_name, file.mime_type);
  const IconComponent = typeInfo.icon;

  return (
    <div className="file-details-panel">
      {/* 头部操作栏 */}
      <div className="panel-header">
        <div className="header-title">
          <Space>
            <InfoCircleOutlined />
            <Text strong>文件详情</Text>
          </Space>
        </div>
        <Button
          type="text"
          size="small"
          icon={<CloseOutlined />}
          onClick={onClose}
        />
      </div>

      <Divider style={{ margin: '12px 0' }} />

      <div className="panel-content">
        {/* 文件预览区域 */}
        <div className="file-preview-section">
          {typeInfo.category === 'image' ? (
            <div className="image-preview">
              <Image
                src={`/api/v1/files/${file.id}/download`}
                alt={file.original_name}
                style={{ 
                  maxWidth: '100%', 
                  maxHeight: '200px',
                  borderRadius: '8px'
                }}
                fallback="/placeholder-image.png"
              />
            </div>
          ) : (
            <div className="file-icon-preview">
              <Card className="file-type-card" styles={{ body: { padding: '24px', textAlign: 'center' } }}>
                <IconComponent style={{ fontSize: 48, color: typeInfo.color, marginBottom: 8 }} />
                <Text type="secondary" style={{ display: 'block', fontSize: 12 }}>
                  {typeInfo.type}
                </Text>
              </Card>
            </div>
          )}
        </div>

        {/* 基本信息 */}
        <div className="file-basic-info">
          <Title level={5} ellipsis={{ tooltip: file.original_name }}>
            {file.original_name}
          </Title>
          
          <Space wrap>
            <Tag color={typeInfo.color}>{typeInfo.type}</Tag>
            {file.is_processed ? (
              <Tag color="green">已处理</Tag>
            ) : (
              <Tag color="processing">
                <Progress
                  type="circle"
                  size={12}
                  percent={75}
                  strokeWidth={12}
                  format={() => ''}
                />
                处理中
              </Tag>
            )}
          </Space>
        </div>

        {/* 详细信息 */}
        <Descriptions 
          column={1} 
          size="small" 
          className="file-descriptions"
          labelStyle={{ width: '80px', fontSize: '12px' }}
          contentStyle={{ fontSize: '12px' }}
        >
          <Descriptions.Item label="文件大小">
            {formatFileSize(file.file_size)}
          </Descriptions.Item>
          <Descriptions.Item label="MIME类型">
            <Text code style={{ fontSize: '11px' }}>{file.mime_type}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="上传时间">
            {formatDate(file.created_at)}
          </Descriptions.Item>
          {file.updated_at && (
            <Descriptions.Item label="更新时间">
              {formatDate(file.updated_at)}
            </Descriptions.Item>
          )}
          <Descriptions.Item label="文件ID">
            <Text code style={{ fontSize: '11px' }}>{file.id}</Text>
          </Descriptions.Item>
        </Descriptions>

        {/* 处理信息 */}
        {!file.is_processed && (
          <Card size="small" className="processing-info">
            <div style={{ textAlign: 'center' }}>
              <Progress 
                percent={75} 
                size="small" 
                status="active"
                showInfo={false}
              />
              <Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 8 }}>
                文件正在处理中...
              </Text>
            </div>
          </Card>
        )}

        {/* 操作按钮 */}
        <div className="file-actions">
          <Space direction="vertical" style={{ width: '100%' }} size="small">
            <Button
              type="primary"
              icon={<EyeOutlined />}
              block
              size="small"
            >
              预览文件
            </Button>
            
            <Button
              icon={<DownloadOutlined />}
              block
              size="small"
            >
              下载文件
            </Button>
            
            <Button
              icon={<EditOutlined />}
              block
              size="small"
            >
              重命名
            </Button>
            
            <Divider style={{ margin: '8px 0' }} />
            
            <Button
              danger
              icon={<DeleteOutlined />}
              block
              size="small"
            >
              删除文件
            </Button>
          </Space>
        </div>

        {/* 额外信息 */}
        <div className="extra-info">
          <Card size="small" title="文件统计" className="stats-card">
            <Space direction="vertical" size="small" style={{ width: '100%' }}>
              <div className="stat-item">
                <Text type="secondary" style={{ fontSize: 12 }}>访问次数</Text>
                <Text style={{ float: 'right', fontSize: 12 }}>-</Text>
              </div>
              <div className="stat-item">
                <Text type="secondary" style={{ fontSize: 12 }}>下载次数</Text>
                <Text style={{ float: 'right', fontSize: 12 }}>-</Text>
              </div>
              <div className="stat-item">
                <Text type="secondary" style={{ fontSize: 12 }}>所属文件集</Text>
                <Text style={{ float: 'right', fontSize: 12 }}>-</Text>
              </div>
            </Space>
          </Card>
        </div>
      </div>
    </div>
  );
};