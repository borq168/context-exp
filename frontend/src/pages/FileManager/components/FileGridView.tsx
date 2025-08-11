import React, { useState } from 'react';
import { 
  Card, 
  Typography, 
  Space, 
  Button, 
  Tag, 
  Checkbox, 
  Dropdown, 
  Tooltip,
  Image,
  Progress,
  Empty,
  Row,
  Col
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
  FileZipOutlined,
  PlayCircleOutlined
} from '@ant-design/icons';
import type { FileInfo } from '@/types';
import { fileApi } from '@/services/api';
import { message } from 'antd';

const { Text, Title } = Typography;

interface FileGridViewProps {
  files: FileInfo[];
  loading: boolean;
  selectedFiles: number[];
  onFileSelect: (fileId: number, selected: boolean, event?: React.MouseEvent) => void;
  onFileDetails: (file: FileInfo) => void;
  onSync: () => void;
  onContextMenu?: (file: FileInfo, event: React.MouseEvent) => void;
}

export const FileGridView: React.FC<FileGridViewProps> = ({
  files,
  loading,
  selectedFiles,
  onFileSelect,
  onFileDetails,
  onSync,
  onContextMenu,
}) => {
  const [imagePreviewVisible, setImagePreviewVisible] = useState(false);
  const [previewImage, setPreviewImage] = useState('');

  // 获取文件类型和颜色
  const getFileTypeInfo = (fileName: string, mimeType: string) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    
    if (mimeType?.startsWith('image/')) {
      return { 
        icon: FileImageOutlined, 
        color: '#52c41a', 
        type: '图片',
        canPreview: true
      };
    } else if (mimeType?.startsWith('video/')) {
      return { 
        icon: VideoCameraOutlined, 
        color: '#722ed1', 
        type: '视频',
        canPreview: true
      };
    } else if (mimeType?.startsWith('audio/')) {
      return { 
        icon: SoundOutlined, 
        color: '#fa8c16', 
        type: '音频',
        canPreview: false
      };
    } else if (ext === 'pdf') {
      return { 
        icon: FilePdfOutlined, 
        color: '#f5222d', 
        type: 'PDF',
        canPreview: true
      };
    } else if (['doc', 'docx'].includes(ext || '')) {
      return { 
        icon: FileWordOutlined, 
        color: '#1890ff', 
        type: 'Word',
        canPreview: false
      };
    } else if (['xls', 'xlsx'].includes(ext || '')) {
      return { 
        icon: FileExcelOutlined, 
        color: '#52c41a', 
        type: 'Excel',
        canPreview: false
      };
    } else if (['ppt', 'pptx'].includes(ext || '')) {
      return { 
        icon: FilePptOutlined, 
        color: '#fa541c', 
        type: 'PowerPoint',
        canPreview: false
      };
    } else if (['zip', 'rar', '7z'].includes(ext || '')) {
      return { 
        icon: FileZipOutlined, 
        color: '#fa8c16', 
        type: '压缩包',
        canPreview: false
      };
    } else {
      return { 
        icon: FileTextOutlined, 
        color: '#8c8c8c', 
        type: '文档',
        canPreview: false
      };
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

  // 处理文件操作
  const handleFileAction = async (action: string, file: FileInfo, event?: React.MouseEvent) => {
    event?.stopPropagation();
    
    switch (action) {
      case 'preview':
        const fileTypeInfo = getFileTypeInfo(file.original_name, file.mime_type);
        if (fileTypeInfo.canPreview && file.mime_type.startsWith('image/')) {
          // 图片预览
          setPreviewImage(`/api/v1/files/${file.id}/download`);
          setImagePreviewVisible(true);
        } else {
          // 详情面板
          onFileDetails(file);
        }
        break;
      case 'download':
        try {
          const response = await fileApi.downloadFile(file.id);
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
      case 'details':
        onFileDetails(file);
        break;
    }
  };

  // 文件操作菜单
  const getActionMenu = (file: FileInfo): MenuProps => ({
    items: [
      {
        key: 'preview',
        icon: <EyeOutlined />,
        label: '预览',
        onClick: (e) => handleFileAction('preview', file, e.domEvent),
      },
      {
        key: 'details',
        icon: <FileTextOutlined />,
        label: '详情',
        onClick: (e) => handleFileAction('details', file, e.domEvent),
      },
      {
        key: 'download',
        icon: <DownloadOutlined />,
        label: '下载',
        onClick: (e) => handleFileAction('download', file, e.domEvent),
      },
      {
        type: 'divider',
      },
      {
        key: 'delete',
        icon: <DeleteOutlined />,
        label: '删除',
        danger: true,
        onClick: (e) => handleFileAction('delete', file, e.domEvent),
      },
    ],
  });

  // 渲染文件缩略图/图标
  const renderFilePreview = (file: FileInfo) => {
    const typeInfo = getFileTypeInfo(file.original_name, file.mime_type);
    const IconComponent = typeInfo.icon;
    
    if (file.mime_type.startsWith('image/')) {
      return (
        <div className="file-thumbnail image-thumbnail">
          <Image
            src={`/api/v1/files/${file.id}/download`}
            alt={file.original_name}
            width="100%"
            height={120}
            style={{ objectFit: 'cover', borderRadius: '6px 6px 0 0' }}
            fallback="/placeholder-image.png"
            preview={false}
          />
          <div className="thumbnail-overlay">
            <Button
              type="primary"
              shape="circle"
              icon={<EyeOutlined />}
              size="small"
              onClick={(e) => handleFileAction('preview', file, e)}
            />
          </div>
        </div>
      );
    } else if (file.mime_type.startsWith('video/')) {
      return (
        <div className="file-thumbnail video-thumbnail">
          <div className="video-placeholder">
            <IconComponent style={{ fontSize: 48, color: typeInfo.color }} />
            <PlayCircleOutlined className="play-icon" />
          </div>
        </div>
      );
    } else {
      return (
        <div className="file-thumbnail icon-thumbnail">
          <div className="file-icon-large">
            <IconComponent style={{ fontSize: 48, color: typeInfo.color }} />
          </div>
          <div className="file-type-badge">
            <Text type="secondary" style={{ fontSize: 12 }}>
              {typeInfo.type}
            </Text>
          </div>
        </div>
      );
    }
  };

  // 计算选中状态
  const isSelected = (fileId: number) => selectedFiles.includes(fileId);

  if (files.length === 0 && !loading) {
    return (
      <div className="file-grid-empty">
        <Empty
          description="暂无文件"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        />
      </div>
    );
  }

  return (
    <div className="file-grid-view">
      <Row gutter={[16, 16]} className="file-grid">
        {files.map((file) => {
          const selected = isSelected(file.id);
          const typeInfo = getFileTypeInfo(file.original_name, file.mime_type);
          
          return (
            <Col key={file.id} xs={12} sm={8} md={6} lg={4} xl={4} xxl={3}
              onContextMenu={(e) => {
                if (onContextMenu) {
                  e.preventDefault();
                  onContextMenu(file, e);
                }
              }}
            >
              <Card
                className={`file-card ${selected ? 'selected' : ''}`}
                hoverable
                styles={{ body: { padding: 0 } }}
                draggable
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
                  <Tooltip key="preview" title="预览">
                    <Button
                      type="text"
                      size="small"
                      icon={<EyeOutlined />}
                      onClick={(e) => handleFileAction('preview', file, e)}
                    />
                  </Tooltip>,
                  <Tooltip key="download" title="下载">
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
                {/* 选择框 */}
                <div className="card-checkbox">
                  <Checkbox
                    checked={selected}
                    onClick={(e) => e.stopPropagation()}
                    onChange={(e) => onFileSelect(file.id, e.target.checked)}
                  />
                </div>

                {/* 文件预览 */}
                {renderFilePreview(file)}

                {/* 文件信息 */}
                <div className="file-info">
                  <div className="file-name">
                    <Text strong ellipsis={{ tooltip: file.original_name }}>
                      {file.original_name}
                    </Text>
                  </div>
                  
                  <div className="file-meta">
                    <Space size={4}>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        {formatFileSize(file.file_size)}
                      </Text>
                      {file.is_processed ? (
                        <Tag color="green" size="small">已处理</Tag>
                      ) : (
                        <Tag color="processing" size="small">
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
                  
                  <div className="file-date">
                    <Text type="secondary" style={{ fontSize: 11 }}>
                      {new Date(file.created_at).toLocaleDateString()}
                    </Text>
                  </div>
                </div>
              </Card>
            </Col>
          );
        })}
      </Row>

      {/* 图片预览 */}
      <Image
        style={{ display: 'none' }}
        src={previewImage}
        preview={{
          visible: imagePreviewVisible,
          onVisibleChange: setImagePreviewVisible,
        }}
      />
    </div>
  );
};