import React, { useMemo, useRef } from 'react';
import { 
  List, 
  Typography, 
  Space, 
  Button, 
  Tag, 
  Checkbox, 
  Dropdown, 
  Tooltip,
  Progress,
  Avatar
} from 'antd';
import type { MenuProps } from 'antd';
import {
  FileTextOutlined,
  EyeOutlined,
  DownloadOutlined,
  DeleteOutlined,
  MoreOutlined,
  FileImageOutlined,
  VideoCameraOutlined,
  SoundOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  FileExcelOutlined,
  FilePptOutlined,
  FileZipOutlined
} from '@ant-design/icons';
import type { FileInfo } from '@/types';
import { fileApi } from '@/services/api';
import { message } from 'antd';

const { Text } = Typography;

interface FileListViewProps {
  files: FileInfo[];
  loading: boolean;
  selectedFiles: number[];
  onFileSelect: (fileId: number, selected: boolean, event?: React.MouseEvent) => void;
  onFileDetails: (file: FileInfo) => void;
  onSync: () => void;
  onContextMenu?: (file: FileInfo, event: React.MouseEvent) => void;
}

export const FileListView: React.FC<FileListViewProps> = ({
  files,
  loading,
  selectedFiles,
  onFileSelect,
  onFileDetails,
  onSync,
  onContextMenu,
}) => {
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  // 获取文件类型图标
  const getFileIcon = (fileName: string, mimeType: string) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    const iconProps = { style: { fontSize: 24, color: '#8c8c8c' } };
    
    if (mimeType?.startsWith('image/')) {
      return <FileImageOutlined {...iconProps} style={{ ...iconProps.style, color: '#52c41a' }} />;
    } else if (mimeType?.startsWith('video/')) {
      return <VideoCameraOutlined {...iconProps} style={{ ...iconProps.style, color: '#722ed1' }} />;
    } else if (mimeType?.startsWith('audio/')) {
      return <SoundOutlined {...iconProps} style={{ ...iconProps.style, color: '#fa8c16' }} />;
    } else if (ext === 'pdf') {
      return <FilePdfOutlined {...iconProps} style={{ ...iconProps.style, color: '#f5222d' }} />;
    } else if (['doc', 'docx'].includes(ext || '')) {
      return <FileWordOutlined {...iconProps} style={{ ...iconProps.style, color: '#1890ff' }} />;
    } else if (['xls', 'xlsx'].includes(ext || '')) {
      return <FileExcelOutlined {...iconProps} style={{ ...iconProps.style, color: '#52c41a' }} />;
    } else if (['ppt', 'pptx'].includes(ext || '')) {
      return <FilePptOutlined {...iconProps} style={{ ...iconProps.style, color: '#fa541c' }} />;
    } else if (['zip', 'rar', '7z'].includes(ext || '')) {
      return <FileZipOutlined {...iconProps} style={{ ...iconProps.style, color: '#fa8c16' }} />;
    } else {
      return <FileTextOutlined {...iconProps} />;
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

  // 获取状态标签
  const getStatusTag = (file: FileInfo) => {
    if (file.is_processed) {
      return <Tag color="green" size="small">已处理</Tag>;
    } else {
      return <Tag color="processing" size="small">处理中</Tag>;
    }
  };

  // 处理文件操作
  const handleFileAction = async (action: string, file: FileInfo, event?: React.MouseEvent) => {
    event?.stopPropagation();
    
    switch (action) {
      case 'preview':
        onFileDetails(file);
        break;
      case 'download':
        try {
          const response = await fileApi.downloadFile(file.id);
          // 创建下载链接
          const url = window.URL.createObjectURL(new Blob([response.data]));
          const link = document.createElement('a');
          link.href = url;
          link.download = file.original_name;
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
          window.URL.revokeObjectURL(url);
          message.success('下载成功');
        } catch (error) {
          message.error('下载失败');
        }
        break;
      case 'delete':
        try {
          await fileApi.deleteFile(file.id);
          message.success('删除成功');
          onSync();
        } catch (error) {
          message.error('删除失败');
        }
        break;
      case 'rename':
        message.info('重命名功能即将上线');
        break;
      case 'copy':
        navigator.clipboard.writeText(file.original_name);
        message.success('文件名已复制到剪贴板');
        break;
    }
  };

  // 文件操作菜单
  const getActionMenu = (file: FileInfo): MenuProps => ({
    items: [
      {
        key: 'preview',
        icon: <EyeOutlined />,
        label: '预览详情',
        onClick: (e) => handleFileAction('preview', file, e.domEvent),
      },
      {
        key: 'download',
        icon: <DownloadOutlined />,
        label: '下载文件',
        onClick: (e) => handleFileAction('download', file, e.domEvent),
      },
      {
        type: 'divider',
      },
      {
        key: 'rename',
        label: '重命名',
        onClick: (e) => handleFileAction('rename', file, e.domEvent),
      },
      {
        key: 'copy',
        label: '复制名称',
        onClick: (e) => handleFileAction('copy', file, e.domEvent),
      },
      {
        type: 'divider',
      },
      {
        key: 'delete',
        icon: <DeleteOutlined />,
        label: '删除文件',
        danger: true,
        onClick: (e) => handleFileAction('delete', file, e.domEvent),
      },
    ],
  });

  // 计算选中状态
  const isSelected = (fileId: number) => selectedFiles.includes(fileId);
  const indeterminate = selectedFiles.length > 0 && selectedFiles.length < files.length;
  const checkAll = selectedFiles.length === files.length && files.length > 0;

  // 全选处理
  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      files.forEach(file => {
        if (!isSelected(file.id)) {
          onFileSelect(file.id, true);
        }
      });
    } else {
      selectedFiles.forEach(fileId => {
        onFileSelect(fileId, false);
      });
    }
  };

  return (
    <div className="file-list-view">
      {/* 滚动容器包含头部与列表，便于吸顶生效 */}
      <div className="files-scroll" ref={scrollContainerRef}>
        {/* 列表头部 */}
        {files.length > 0 && (
          <div className="list-header">
            <div className="select-all">
              <Checkbox
                indeterminate={indeterminate}
                checked={checkAll}
                onChange={(e) => handleSelectAll(e.target.checked)}
              >
                <Text type="secondary">
                  {selectedFiles.length > 0 
                    ? `已选择 ${selectedFiles.length} / ${files.length} 个文件`
                    : `共 ${files.length} 个文件`
                  }
                </Text>
              </Checkbox>
            </div>
          </div>
        )}

        {/* 文件列表 */}
        <List
          className="files-list"
          loading={loading}
          dataSource={files}
          locale={{ emptyText: '暂无文件' }}
          renderItem={(file) => {
          const selected = isSelected(file.id);
          
          return (
            <List.Item
              className={`file-list-item ${selected ? 'selected' : ''}`}
              draggable
              onContextMenu={(e) => {
                if (onContextMenu) {
                  e.preventDefault();
                  onContextMenu(file, e);
                }
              }}
              onDragStart={(e) => {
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
                
                // 设置拖拽图片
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
              }}
              onClick={(e) => onFileSelect(file.id, !selected, e)}
              actions={[
                <Tooltip key="preview" title="预览详情">
                  <Button
                    type="text"
                    size="small"
                    icon={<EyeOutlined />}
                    onClick={(e) => handleFileAction('preview', file, e)}
                  />
                </Tooltip>,
                <Tooltip key="download" title="下载文件">
                  <Button
                    type="text"
                    size="small"
                    icon={<DownloadOutlined />}
                    onClick={(e) => handleFileAction('download', file, e)}
                  />
                </Tooltip>,
                <Dropdown
                  key="more"
                  menu={getActionMenu(file)}
                  trigger={['click']}
                  placement="bottomRight"
                >
                  <Button
                    type="text"
                    size="small"
                    icon={<MoreOutlined />}
                    onClick={(e) => e.stopPropagation()}
                  />
                </Dropdown>,
              ]}
            >
              <List.Item.Meta
                avatar={
                  <div className="file-avatar">
                    <Checkbox
                      checked={selected}
                      onClick={(e) => e.stopPropagation()}
                      onChange={(e) => onFileSelect(file.id, e.target.checked)}
                    />
                    <div className="file-icon">
                      {getFileIcon(file.original_name, file.mime_type)}
                    </div>
                  </div>
                }
                title={
                  <div className="file-title">
                    <Text 
                      strong={selected}
                      className="file-name"
                      ellipsis={{ tooltip: file.original_name }}
                    >
                      {file.original_name}
                    </Text>
                    <Space size={4}>
                      {getStatusTag(file)}
                      {!file.is_processed && (
                        <Progress
                          type="circle"
                          size={16}
                          percent={75}
                          strokeWidth={8}
                          format={() => ''}
                        />
                      )}
                    </Space>
                  </div>
                }
                description={
                  <div className="file-meta">
                    <Space split={<span>•</span>} size={8}>
                      <Text type="secondary">{formatFileSize(file.file_size)}</Text>
                      <Text type="secondary">{file.mime_type}</Text>
                      <Text type="secondary">
                        {new Date(file.created_at).toLocaleDateString()}
                      </Text>
                    </Space>
                  </div>
                }
              />
            </List.Item>
          );
        }}
          pagination={{
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) => 
              `${range[0]}-${range[1]} 共 ${total} 个文件`,
            pageSizeOptions: ['10', '20', '50', '100'],
            defaultPageSize: 20,
            onChange: () => {
              // 分页变化时滚动到顶部
              if (scrollContainerRef.current) {
                scrollContainerRef.current.scrollTo({ top: 0, behavior: 'smooth' });
              }
            }
          }}
        />
      </div>
    </div>
  );
};