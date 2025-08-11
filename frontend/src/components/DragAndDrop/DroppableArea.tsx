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
}

export const DroppableArea: React.FC<DroppableAreaProps> = ({
  collection,
  onDrop,
  isActive = false,
  isDragReady = false,
  className = '',
  onClick,
}) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const [dragCount, setDragCount] = useState(0);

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

  // 处理卡片点击
  const handleCardClick = (e: React.MouseEvent) => {
    // 如果正在拖拽状态，不触发点击事件
    if (isDragOver || isDragReady) {
      return;
    }
    
    // 调用点击回调，让父组件处理文件集选择
    if (onClick) {
      onClick(collection);
    }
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