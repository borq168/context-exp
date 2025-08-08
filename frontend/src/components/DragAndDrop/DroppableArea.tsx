import React, { useState, useEffect } from 'react';
import { Card, Typography, Badge, Collapse, List, Space, Tooltip, Button, Spin } from 'antd';
import { 
  FolderOutlined, 
  DownOutlined, 
  RightOutlined,
  FileTextOutlined,
  FilePdfOutlined,
  FileImageOutlined,
  FileOutlined,
  EyeOutlined,
  DownloadOutlined
} from '@ant-design/icons';
import type { FileCollection, FileInfo } from '@/types';
import { fileCollectionApi } from '@/services/api';
import './DroppableArea.less';

const { Text } = Typography;

interface DroppableAreaProps {
  collection: FileCollection;
  onDrop: (fileIds: number[], collectionId: number) => void;
  isActive?: boolean;
  isDragReady?: boolean; // 全局拖拽准备状态
  className?: string;
  onClick?: (collection: FileCollection) => void; // 点击事件
  expandable?: boolean; // 是否支持展开文件列表
  maxPreviewFiles?: number; // 最大预览文件数
}

export const DroppableArea: React.FC<DroppableAreaProps> = ({
  collection,
  onDrop,
  isActive = false,
  isDragReady = false,
  className = '',
  onClick,
  expandable = false,
  maxPreviewFiles = 5,
}) => {
  console.log('DroppableArea rendered', { 
    collectionId: collection.id, 
    collectionName: collection.name,
    fileCount: collection.file_count,
    expandable 
  });
  
  const [isDragOver, setIsDragOver] = useState(false);
  const [dragCount, setDragCount] = useState(0);
  const [isExpanded, setIsExpanded] = useState(false);
  const [files, setFiles] = useState<FileInfo[]>([]);
  const [filesLoading, setFilesLoading] = useState(false);

  // 获取文件图标
  const getFileIcon = (filename: string) => {
    const ext = filename.toLowerCase().split('.').pop();
    switch (ext) {
      case 'pdf':
        return <FilePdfOutlined style={{ color: '#ff4d4f', fontSize: 14 }} />;
      case 'png':
      case 'jpg':
      case 'jpeg':
      case 'gif':
      case 'bmp':
      case 'webp':
        return <FileImageOutlined style={{ color: '#52c41a', fontSize: 14 }} />;
      case 'txt':
      case 'md':
      case 'doc':
      case 'docx':
        return <FileTextOutlined style={{ color: '#1890ff', fontSize: 14 }} />;
      default:
        return <FileOutlined style={{ color: '#8c8c8c', fontSize: 14 }} />;
    }
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  // 获取文件列表
  const fetchFiles = async () => {
    if (!expandable || !collection.id) {
      console.log('Skipping fetchFiles', { expandable, collectionId: collection.id });
      return;
    }
    
    console.log('Fetching files for collection', collection.id);
    setFilesLoading(true);
    try {
      const response = await fileCollectionApi.getCollectionFiles(collection.id);
      console.log('Files fetched:', response);
      setFiles(response.slice(0, maxPreviewFiles)); // 只显示前几个文件
    } catch (error) {
      console.error('获取文件列表失败:', error);
    } finally {
      setFilesLoading(false);
    }
  };

  // 展开时获取文件列表
  useEffect(() => {
    console.log('useEffect triggered', { isExpanded, filesLength: files.length });
    if (isExpanded && files.length === 0) {
      fetchFiles();
    }
  }, [isExpanded]);

  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragCount(prev => prev + 1);
    if (dragCount === 0) {
      setIsDragOver(true);
      // 添加视觉反馈动画
      e.currentTarget.classList.add('drop-indicator-animated');
    }
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragCount(prev => prev - 1);
    if (dragCount === 1) {
      setIsDragOver(false);
      // 移除动画类
      e.currentTarget.classList.remove('drop-indicator-animated');
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    
    setIsDragOver(false);
    setDragCount(0);
    
    // 移除动画类并添加成功反馈
    e.currentTarget.classList.remove('drop-indicator-animated');
    e.currentTarget.classList.add('success-pulse');
    
    setTimeout(() => {
      e.currentTarget.classList.remove('success-pulse');
    }, 1500);

    try {
      const dragData = e.dataTransfer.getData('application/json');
      if (dragData) {
        const { fileIds } = JSON.parse(dragData);
        if (Array.isArray(fileIds) && fileIds.length > 0) {
          onDrop(fileIds, collection.id);
        }
      }
    } catch (error) {
      console.error('拖拽数据解析失败:', error);
    }
  };

  // 处理展开/收起
  const handleToggleExpand = (e: React.MouseEvent) => {
    console.log('Toggle expand clicked', { collectionId: collection.id, isExpanded });
    e.stopPropagation(); // 阻止事件冒泡到卡片点击
    if (!expandable || isDragOver || isDragReady) return;
    
    setIsExpanded(!isExpanded);
  };

  // 处理卡片点击
  const handleCardClick = (e: React.MouseEvent) => {
    console.log('Card clicked', { 
      collectionId: collection.id, 
      expandable, 
      hasOnClick: !!onClick,
      isDragOver, 
      isDragReady 
    });
    
    // 如果正在拖拽状态，不触发点击事件
    if (isDragOver || isDragReady) {
      console.log('Blocking click due to drag state');
      return;
    }
    
    // 如果支持展开且没有onClick，则展开/收起
    if (expandable && !onClick) {
      console.log('Toggling expand via card click');
      setIsExpanded(!isExpanded);
      return;
    }
    
    if (onClick) {
      console.log('Calling onClick handler');
      onClick(collection);
    }
  };

  // 文件预览
  const handleFilePreview = (file: FileInfo, e: React.MouseEvent) => {
    e.stopPropagation();
    const ext = file.file_name.toLowerCase().split('.').pop();
    if (['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'].includes(ext || '')) {
      window.open(`/api/v1/files/${file.id}/download`, '_blank');
    }
  };

  // 文件下载
  const handleFileDownload = (file: FileInfo, e: React.MouseEvent) => {
    e.stopPropagation();
    const link = document.createElement('a');
    link.href = `/api/v1/files/${file.id}/download`;
    link.download = file.original_name;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const cardClassName = `droppable-area ${className} ${
    isDragOver ? 'drag-over' : ''
  } ${isActive ? 'active' : ''} ${isDragReady ? 'drag-ready' : ''}`;

  return (
    <Card
      className={cardClassName}
      size="small"
      hoverable
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
      onClick={handleCardClick}
      style={{ cursor: onClick ? 'pointer' : 'default' }}
    >
      <div className="droppable-content">
        <div className="collection-header">
          <div className="collection-icon">
            <FolderOutlined style={{ fontSize: 20, color: '#faad14' }} />
          </div>
          <div className="collection-info">
            <Text strong className="collection-name">
              {collection.name}
            </Text>
            <Text type="secondary" className="collection-count">
              <Badge 
                count={collection.file_count} 
                style={{ backgroundColor: '#108ee9' }}
                showZero
              />
              个文件
            </Text>
            {collection.description && (
              <Text type="secondary" className="collection-desc" ellipsis>
                {collection.description}
              </Text>
            )}
          </div>
          {expandable && collection.file_count > 0 && (
            <div className="expand-button" onClick={handleToggleExpand}>
              {isExpanded ? (
                <DownOutlined style={{ fontSize: 12, color: '#8c8c8c' }} />
              ) : (
                <RightOutlined style={{ fontSize: 12, color: '#8c8c8c' }} />
              )}
            </div>
          )}
        </div>

        {/* 文件列表展开区域 */}
        {expandable && isExpanded && collection.file_count > 0 && (
          <div className="files-preview" onClick={e => e.stopPropagation()}>
            <Spin spinning={filesLoading} size="small">
              <List
                size="small"
                className="preview-file-list"
                dataSource={files}
                renderItem={(file) => (
                  <List.Item className="preview-file-item">
                    <div className="file-item-content">
                      <Space size={8} className="file-info">
                        {getFileIcon(file.file_name)}
                        <Text 
                          ellipsis 
                          style={{ maxWidth: '140px', fontSize: '12px' }}
                          title={file.original_name}
                        >
                          {file.original_name}
                        </Text>
                        <Text type="secondary" style={{ fontSize: '11px' }}>
                          {formatFileSize(file.file_size)}
                        </Text>
                      </Space>
                      <Space size={4} className="file-actions">
                        <Tooltip title="预览">
                          <Button 
                            type="text" 
                            size="small"
                            icon={<EyeOutlined style={{ fontSize: 12 }} />}
                            onClick={(e) => handleFilePreview(file, e)}
                          />
                        </Tooltip>
                        <Tooltip title="下载">
                          <Button 
                            type="text" 
                            size="small"
                            icon={<DownloadOutlined style={{ fontSize: 12 }} />}
                            onClick={(e) => handleFileDownload(file, e)}
                          />
                        </Tooltip>
                      </Space>
                    </div>
                  </List.Item>
                )}
              />
              {collection.file_count > maxPreviewFiles && (
                <div className="more-files-hint">
                  <Text type="secondary" style={{ fontSize: '11px' }}>
                    还有 {collection.file_count - maxPreviewFiles} 个文件...
                  </Text>
                  {onClick && (
                    <Button 
                      type="link" 
                      size="small" 
                      style={{ fontSize: '11px', padding: '0 4px' }}
                      onClick={(e) => {
                        e.stopPropagation();
                        onClick(collection);
                      }}
                    >
                      查看全部
                    </Button>
                  )}
                </div>
              )}
            </Spin>
          </div>
        )}
      </div>
      {isDragOver && (
        <div className="drop-indicator fade-in">
          <div className="drop-icon bounce-loading">📁</div>
          <Text>释放以添加文件到此集合</Text>
        </div>
      )}
    </Card>
  );
};

export default DroppableArea;