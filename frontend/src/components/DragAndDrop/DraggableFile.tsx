import React, { useState } from 'react';
import { List, Checkbox, Space, Button, Tag, Typography } from 'antd';
import { 
  FileTextOutlined,
  EyeOutlined,
  DownloadOutlined,
  DeleteOutlined
} from '@ant-design/icons';
import type { FileInfo } from '@/types';
import './DraggableFile.less';

const { Text } = Typography;

interface DraggableFileProps {
  file: FileInfo;
  selected: boolean;
  selectedFiles?: number[]; // 所有选中的文件ID列表
  onSelect: (fileId: number, selected: boolean, event?: React.MouseEvent) => void;
  onPreview?: (file: FileInfo) => void;
  onDownload?: (file: FileInfo) => void;
  onDelete?: (file: FileInfo) => void;
  onContextMenu?: (file: FileInfo, event: React.MouseEvent) => void;
  actions?: React.ReactNode[];
}

export const DraggableFile: React.FC<DraggableFileProps> = ({
  file,
  selected,
  selectedFiles = [],
  onSelect,
  onPreview,
  onDownload,
  onDelete,
  onContextMenu,
  actions,
}) => {
  const [isDragging, setIsDragging] = useState(false);

  const handleDragStart = (e: React.DragEvent) => {
    setIsDragging(true);
    
    // 添加拖拽开始动画
    e.currentTarget.classList.add('drag-starting');
    
    // 确定要拖拽的文件ID列表
    let draggedFileIds: number[];
    let dragImageText: string;
    
    if (selected && selectedFiles.length > 1) {
      // 如果当前文件已选中且有多个选中文件，拖拽所有选中文件
      draggedFileIds = selectedFiles;
      dragImageText = `📁 ${selectedFiles.length} 个文件`;
    } else {
      // 否则只拖拽当前文件
      draggedFileIds = [file.id];
      dragImageText = `📁 ${file.original_name}`;
    }
    
    // 设置拖拽数据
    const dragData = {
      fileIds: draggedFileIds,
      fileId: file.id // 保持向后兼容
    };
    
    e.dataTransfer.setData('application/json', JSON.stringify(dragData));
    e.dataTransfer.effectAllowed = 'copy';
    
    // 设置拖拽图片（可选）
    const dragImage = document.createElement('div');
    dragImage.textContent = dragImageText;
    dragImage.style.position = 'absolute';
    dragImage.style.top = '-9999px';
    dragImage.style.background = '#fff';
    dragImage.style.padding = '4px 8px';
    dragImage.style.border = '1px solid #d9d9d9';
    dragImage.style.borderRadius = '4px';
    document.body.appendChild(dragImage);
    e.dataTransfer.setDragImage(dragImage, 0, 0);
    
    // 清理拖拽图片
    setTimeout(() => {
      document.body.removeChild(dragImage);
    }, 0);
  };

  const handleDragEnd = (e: React.DragEvent) => {
    setIsDragging(false);
    
    // 移除拖拽动画类
    e.currentTarget.classList.remove('drag-starting');
    e.currentTarget.classList.add('drag-ending');
    
    // 延迟移除结束动画类
    setTimeout(() => {
      e.currentTarget.classList.remove('drag-ending');
    }, 200);
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getStatusTag = (status: boolean) => {
    return status ? (
      <Tag color="green">已完成</Tag>
    ) : (
      <Tag color="orange">处理中</Tag>
    );
  };

  const defaultActions = [
    onPreview && (
      <Button
        key="view"
        type="link"
        icon={<EyeOutlined />}
        size="small"
        onClick={(e) => {
          e.stopPropagation();
          onPreview(file);
        }}
      >
        预览
      </Button>
    ),
    onDownload && (
      <Button
        key="download"
        type="link"
        icon={<DownloadOutlined />}
        size="small"
        onClick={(e) => {
          e.stopPropagation();
          onDownload(file);
        }}
      >
        下载
      </Button>
    ),
    onDelete && (
      <Button
        key="delete"
        type="link"
        danger
        icon={<DeleteOutlined />}
        size="small"
        onClick={(e) => {
          e.stopPropagation();
          onDelete(file);
        }}
      >
        删除
      </Button>
    ),
  ].filter(Boolean);

  const fileActions = actions || defaultActions;

  return (
    <List.Item
      className={`draggable-file ${selected ? 'selected' : ''} ${isDragging ? 'dragging' : ''}`}
      draggable
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
      actions={fileActions}
      onClick={(e) => onSelect(file.id, !selected, e)}
    onContextMenu={(e) => {
      e.preventDefault();
      onContextMenu?.(file, e);
    }}
    >
      <List.Item.Meta
        avatar={
          <Space>
            <Checkbox
              checked={selected}
              onChange={(e) => {
                e.stopPropagation();
                onSelect(file.id, e.target.checked);
              }}
            />
            <FileTextOutlined 
              style={{ 
                fontSize: 24, 
                color: selected ? '#1890ff' : '#8c8c8c',
                transition: 'color 0.2s ease' 
              }} 
            />
          </Space>
        }
        title={
          <Space>
            <Text 
              strong={selected}
              className={`file-name ${selected ? 'selected' : ''}`}
            >
              {file.original_name}
            </Text>
            {getStatusTag(file.is_processed)}
          </Space>
        }
        description={
          <Space split="|" className="file-meta">
            <Text type="secondary">大小: {formatFileSize(file.file_size)}</Text>
            <Text type="secondary">类型: {file.mime_type}</Text>
            <Text type="secondary">
              上传时间: {new Date(file.created_at).toLocaleString()}
            </Text>
          </Space>
        }
      />
      {isDragging && (
        <div className="drag-overlay">
          <FileTextOutlined />
          <Text>
            {selected && selectedFiles.length > 1 
              ? `拖拽 ${selectedFiles.length} 个文件到文件集` 
              : '拖拽到文件集'
            }
          </Text>
        </div>
      )}
    </List.Item>
  );
};

export default DraggableFile;