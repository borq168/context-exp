import React, { useState } from 'react';
import { Menu, Modal } from 'antd';
import type { MenuProps } from 'antd';
import { 
  FolderAddOutlined,
  DownloadOutlined,
  DeleteOutlined,
  EyeOutlined,
  CopyOutlined,
  InfoCircleOutlined
} from '@ant-design/icons';
import type { FileInfo } from '@/types';

interface FileContextMenuProps {
  files: FileInfo[];
  visible: boolean;
  position: { x: number; y: number };
  onClose: () => void;
  onAddToCollection?: (fileIds: number[]) => void;
  onDownload?: (files: FileInfo[]) => void;
  onDelete?: (files: FileInfo[]) => void;
  onPreview?: (file: FileInfo) => void;
  onCopyPath?: (files: FileInfo[]) => void;
  onShowInfo?: (files: FileInfo[]) => void;
}

export const FileContextMenu: React.FC<FileContextMenuProps> = ({
  files,
  visible,
  position,
  onClose,
  onAddToCollection,
  onDownload,
  onDelete,
  onPreview,
  onCopyPath,
  onShowInfo,
}) => {
  const [menuVisible, setMenuVisible] = useState(visible);
  
  React.useEffect(() => {
    setMenuVisible(visible);
  }, [visible]);

  const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
    const fileIds = files.map(f => f.id);
    
    switch (key) {
      case 'addToCollection':
        onAddToCollection?.(fileIds);
        break;
      case 'download':
        onDownload?.(files);
        break;
      case 'preview':
        if (files.length === 1) {
          onPreview?.(files[0]);
        }
        break;
      case 'copyPath':
        onCopyPath?.(files);
        break;
      case 'info':
        onShowInfo?.(files);
        break;
      case 'delete':
        Modal.confirm({
          title: `确定要删除这${files.length === 1 ? '个' : files.length + '个'}文件吗？`,
          content: files.length === 1 
            ? `文件：${files[0].original_name}`
            : `将删除 ${files.length} 个文件，此操作不可恢复。`,
          okText: '删除',
          okType: 'danger',
          cancelText: '取消',
          onOk: () => {
            onDelete?.(files);
          },
        });
        break;
    }
    
    onClose();
  };

  const menuItems: MenuProps['items'] = [
    ...(onAddToCollection ? [{
      key: 'addToCollection',
      icon: <FolderAddOutlined />,
      label: `添加到文件集`,
    }] : []),
    
    ...(onDownload ? [{
      key: 'download',
      icon: <DownloadOutlined />,
      label: files.length === 1 ? '下载文件' : `批量下载 (${files.length})`,
    }] : []),
    
    ...(onPreview && files.length === 1 ? [{
      key: 'preview',
      icon: <EyeOutlined />,
      label: '预览文件',
    }] : []),
    
    { type: 'divider' },
    
    ...(onCopyPath ? [{
      key: 'copyPath',
      icon: <CopyOutlined />,
      label: files.length === 1 ? '复制文件路径' : '复制文件路径',
    }] : []),
    
    ...(onShowInfo ? [{
      key: 'info',
      icon: <InfoCircleOutlined />,
      label: files.length === 1 ? '文件信息' : '批量信息',
    }] : []),
    
    { type: 'divider' },
    
    ...(onDelete ? [{
      key: 'delete',
      icon: <DeleteOutlined />,
      label: files.length === 1 ? '删除文件' : `批量删除 (${files.length})`,
      danger: true,
    }] : []),
  ].filter(Boolean) as MenuProps['items'];

  if (!visible) return null;

  return (
    <div
      className="file-context-menu-overlay"
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 9999,
        background: 'transparent',
      }}
      onClick={onClose}
      onContextMenu={(e) => e.preventDefault()}
    >
      <div
        style={{
          position: 'absolute',
          left: position.x,
          top: position.y,
          background: 'white',
          boxShadow: '0 8px 24px rgba(0, 0, 0, 0.12)',
          borderRadius: '8px',
          border: '1px solid rgba(0, 0, 0, 0.08)',
          overflow: 'hidden',
          minWidth: 180,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <Menu
          mode="vertical"
          items={menuItems}
          onClick={handleMenuClick}
          style={{
            border: 'none',
            boxShadow: 'none',
          }}
        />
      </div>
    </div>
  );
};

export default FileContextMenu;