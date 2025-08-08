import React, { useState, useEffect } from 'react';
import { 
  Modal, 
  Table, 
  Card, 
  Button, 
  Space, 
  Tooltip, 
  Typography, 
  Divider,
  Empty,
  message,
  Dropdown,
  Input,
  Tag,
  Row,
  Col,
  Image
} from 'antd';
import { 
  FolderOpenOutlined,
  AppstoreOutlined,
  UnorderedListOutlined,
  DownloadOutlined,
  DeleteOutlined,
  EyeOutlined,
  SearchOutlined,
  FileTextOutlined,
  FilePdfOutlined,
  FileImageOutlined,
  FileOutlined,
  MoreOutlined
} from '@ant-design/icons';
import type { MenuProps } from 'antd';
import { fileCollectionApi } from '@/services/api';
import type { FileCollection, FileInfo } from '@/types';
import './index.less';

const { Text, Title } = Typography;
const { Search } = Input;

interface FileCollectionDetailProps {
  visible: boolean;
  collection: FileCollection | null;
  onClose: () => void;
  onRefresh?: () => void;
}

type ViewMode = 'list' | 'grid';

export const FileCollectionDetail: React.FC<FileCollectionDetailProps> = ({
  visible,
  collection,
  onClose,
  onRefresh,
}) => {
  const [files, setFiles] = useState<FileInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>('list');
  const [searchValue, setSearchValue] = useState('');
  const [filteredFiles, setFilteredFiles] = useState<FileInfo[]>([]);
  const [previewVisible, setPreviewVisible] = useState(false);
  const [previewFile, setPreviewFile] = useState<FileInfo | null>(null);

  // 获取文件列表
  const fetchFiles = async () => {
    if (!collection?.id) return;
    
    setLoading(true);
    try {
      const response = await fileCollectionApi.getCollectionFiles(collection.id);
      setFiles(response);
    } catch (error) {
      message.error('获取文件列表失败');
      console.error('Failed to fetch files:', error);
    } finally {
      setLoading(false);
    }
  };

  // 初始化和刷新数据
  useEffect(() => {
    if (visible && collection?.id) {
      fetchFiles();
    }
  }, [visible, collection?.id]);

  // 文件搜索过滤
  useEffect(() => {
    if (!searchValue.trim()) {
      setFilteredFiles(files);
    } else {
      const filtered = files.filter(file =>
        file.file_name.toLowerCase().includes(searchValue.toLowerCase()) ||
        file.original_name.toLowerCase().includes(searchValue.toLowerCase())
      );
      setFilteredFiles(filtered);
    }
  }, [files, searchValue]);

  // 获取文件图标
  const getFileIcon = (filename: string) => {
    const ext = filename.toLowerCase().split('.').pop();
    switch (ext) {
      case 'pdf':
        return <FilePdfOutlined style={{ color: '#ff4d4f', fontSize: 16 }} />;
      case 'png':
      case 'jpg':
      case 'jpeg':
      case 'gif':
      case 'bmp':
      case 'webp':
        return <FileImageOutlined style={{ color: '#52c41a', fontSize: 16 }} />;
      case 'txt':
      case 'md':
      case 'doc':
      case 'docx':
        return <FileTextOutlined style={{ color: '#1890ff', fontSize: 16 }} />;
      default:
        return <FileOutlined style={{ color: '#8c8c8c', fontSize: 16 }} />;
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
    return new Date(dateString).toLocaleString('zh-CN');
  };

  // 预览文件
  const handlePreview = (file: FileInfo) => {
    const ext = file.file_name.toLowerCase().split('.').pop();
    if (['png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'].includes(ext || '')) {
      setPreviewFile(file);
      setPreviewVisible(true);
    } else {
      message.info('该文件类型暂不支持预览');
    }
  };

  // 下载文件
  const handleDownload = (file: FileInfo) => {
    const link = document.createElement('a');
    link.href = `/api/v1/files/${file.id}/download`;
    link.download = file.original_name;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // 从文件集中移除文件
  const handleRemoveFile = async (file: FileInfo) => {
    if (!collection?.id) return;
    
    try {
      await fileCollectionApi.removeFiles(collection.id, [file.id]);
      message.success('文件已从文件集中移除');
      fetchFiles();
      onRefresh?.();
    } catch (error) {
      message.error('移除文件失败');
      console.error('Failed to remove file:', error);
    }
  };

  // 文件操作菜单
  const getFileMenuItems = (file: FileInfo): MenuProps['items'] => [
    {
      key: 'preview',
      label: '预览',
      icon: <EyeOutlined />,
      onClick: () => handlePreview(file),
    },
    {
      key: 'download',
      label: '下载',
      icon: <DownloadOutlined />,
      onClick: () => handleDownload(file),
    },
    {
      type: 'divider',
    },
    {
      key: 'remove',
      label: '从文件集中移除',
      icon: <DeleteOutlined />,
      danger: true,
      onClick: () => handleRemoveFile(file),
    },
  ];

  // 表格列配置
  const columns = [
    {
      title: '文件名',
      dataIndex: 'original_name',
      key: 'filename',
      ellipsis: true,
      render: (text: string, record: FileInfo) => (
        <Space>
          {getFileIcon(record.file_name)}
          <Text strong>{text}</Text>
        </Space>
      ),
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'size',
      width: 100,
      render: (size: number) => formatFileSize(size),
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (date: string) => formatDate(date),
    },
    {
      title: '操作',
      key: 'actions',
      width: 80,
      render: (_: any, record: FileInfo) => (
        <Dropdown menu={{ items: getFileMenuItems(record) }} trigger={['click']}>
          <Button type="text" icon={<MoreOutlined />} size="small" />
        </Dropdown>
      ),
    },
  ];

  // 网格视图渲染
  const renderGridView = () => (
    <Row gutter={[16, 16]}>
      {filteredFiles.map((file) => (
        <Col key={file.id} xs={24} sm={12} md={8} lg={6}>
          <Card
            size="small"
            hoverable
            className="file-card"
            actions={[
              <Tooltip title="预览">
                <EyeOutlined onClick={() => handlePreview(file)} />
              </Tooltip>,
              <Tooltip title="下载">
                <DownloadOutlined onClick={() => handleDownload(file)} />
              </Tooltip>,
              <Dropdown menu={{ items: getFileMenuItems(file) }} trigger={['click']}>
                <MoreOutlined />
              </Dropdown>,
            ]}
          >
            <Card.Meta
              avatar={getFileIcon(file.file_name)}
              title={
                <Text ellipsis title={file.original_name}>
                  {file.original_name}
                </Text>
              }
              description={
                <Space direction="vertical" size={4}>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {formatFileSize(file.file_size)}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {formatDate(file.created_at)}
                  </Text>
                </Space>
              }
            />
          </Card>
        </Col>
      ))}
    </Row>
  );

  return (
    <>
      <Modal
        title={
          <Space>
            <FolderOpenOutlined />
            <div>
              <Title level={4} style={{ margin: 0 }}>
                {collection?.name}
              </Title>
              {collection?.description && (
                <Text type="secondary" style={{ fontSize: 14 }}>
                  {collection.description}
                </Text>
              )}
            </div>
          </Space>
        }
        open={visible}
        onCancel={onClose}
        footer={null}
        width={800}
        className="file-collection-detail"
      >
        {/* 工具栏 */}
        <div className="detail-toolbar">
          <Row justify="space-between" align="middle">
            <Col flex="auto">
              <Search
                placeholder="搜索文件..."
                value={searchValue}
                onChange={(e) => setSearchValue(e.target.value)}
                style={{ width: 300 }}
                allowClear
              />
            </Col>
            <Col>
              <Space>
                <Tag color="blue">{filteredFiles.length} 个文件</Tag>
                <Button.Group>
                  <Button
                    type={viewMode === 'list' ? 'primary' : 'default'}
                    icon={<UnorderedListOutlined />}
                    onClick={() => setViewMode('list')}
                  />
                  <Button
                    type={viewMode === 'grid' ? 'primary' : 'default'}
                    icon={<AppstoreOutlined />}
                    onClick={() => setViewMode('grid')}
                  />
                </Button.Group>
              </Space>
            </Col>
          </Row>
        </div>

        <Divider style={{ margin: '16px 0' }} />

        {/* 文件列表 */}
        <div className="files-container" style={{ minHeight: 300, maxHeight: 500, overflowY: 'auto' }}>
          {filteredFiles.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={searchValue ? '没有找到匹配的文件' : '文件集为空'}
            />
          ) : viewMode === 'list' ? (
            <Table
              columns={columns}
              dataSource={filteredFiles}
              rowKey="id"
              loading={loading}
              pagination={{
                pageSize: 10,
                showSizeChanger: false,
                showTotal: (total) => `共 ${total} 个文件`,
              }}
              size="small"
            />
          ) : (
            renderGridView()
          )}
        </div>
      </Modal>

      {/* 图片预览 */}
      <Image.PreviewGroup
        preview={{
          visible: previewVisible,
          onVisibleChange: setPreviewVisible,
        }}
      >
        {previewFile && (
          <Image
            src={`/api/v1/files/${previewFile.id}/download`}
            style={{ display: 'none' }}
          />
        )}
      </Image.PreviewGroup>
    </>
  );
};

export default FileCollectionDetail;