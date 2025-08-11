import React, { useState, useEffect } from 'react';
import { 
  Drawer, 
  Button, 
  Space, 
  Input, 
  Form, 
  Modal, 
  message, 
  Typography,
  Divider,
  Empty,
  Spin
} from 'antd';
import { 
  PlusOutlined, 
  FolderAddOutlined,
  SearchOutlined,
  CloseOutlined
} from '@ant-design/icons';
import { fileCollectionApi } from '@/services/api';
import { DroppableArea } from '@/components/DragAndDrop';
import { FileCollectionDetail } from '@/components/FileCollectionDetail';
import type { FileCollection, FileCollectionCreate } from '@/types';
import './index.less';

const { Text, Title } = Typography;
const { TextArea } = Input;
const { Search } = Input;

interface FileCollectionSidebarProps {
  visible: boolean;
  onClose: () => void;
  onFilesDropped: (fileIds: number[], collectionId: number) => Promise<void>;
  activeCollectionId?: number;
  collections?: FileCollection[];
  loading?: boolean;
  onRefresh?: () => void;
  onCollectionSelect?: (collection: FileCollection) => void;
}

export const FileCollectionSidebar: React.FC<FileCollectionSidebarProps> = ({
  visible,
  onClose,
  onFilesDropped,
  activeCollectionId,
  collections = [],
  loading = false,
  onRefresh,
  onCollectionSelect,
}) => {
  const [filteredCollections, setFilteredCollections] = useState<FileCollection[]>([]);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [searchValue, setSearchValue] = useState('');
  const [detailVisible, setDetailVisible] = useState(false);
  const [selectedCollection, setSelectedCollection] = useState<FileCollection | null>(null);
  const [form] = Form.useForm();


  // 首次显示时触发刷新
  useEffect(() => {
    if (visible && onRefresh) {
      onRefresh();
    }
  }, [visible, onRefresh]);

  // 当collections数据变化时，更新过滤列表
  useEffect(() => {
    if (!searchValue.trim()) {
      setFilteredCollections(collections);
    } else {
      const filtered = collections.filter(collection =>
        collection.name.toLowerCase().includes(searchValue.toLowerCase()) ||
        (collection.description && collection.description.toLowerCase().includes(searchValue.toLowerCase()))
      );
      setFilteredCollections(filtered);
    }
  }, [collections, searchValue]);

  // 创建文件集
  const handleCreateCollection = async (values: FileCollectionCreate) => {
    try {
      await fileCollectionApi.createCollection(values);
      message.success('文件集创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      if (onRefresh) {
        onRefresh(); // 触发父组件刷新
      }
    } catch (error) {
      message.error('文件集创建失败');
      console.error('Failed to create collection:', error);
    }
  };

  // 处理文件拖放
  const handleFileDrop = async (fileIds: number[], collectionId: number) => {
    try {
      await onFilesDropped(fileIds, collectionId);
      message.success(`成功添加 ${fileIds.length} 个文件到文件集`);
      // 触发父组件刷新以更新文件计数
      if (onRefresh) {
        onRefresh();
      }
    } catch (error) {
      message.error('添加文件到文件集失败');
      console.error('Failed to add files to collection:', error);
    }
  };

  // 快速创建文件集
  const showCreateModal = () => {
    setCreateModalVisible(true);
    form.resetFields();
  };

  // 处理文件集点击
  const handleCollectionClick = (collection: FileCollection) => {
    // 如果有文件集选择回调，优先调用它（用于过滤文件列表）
    if (onCollectionSelect) {
      onCollectionSelect(collection);
      // 同时关闭侧边栏
      onClose();
    } else {
      // 否则显示文件集详情
      setSelectedCollection(collection);
      setDetailVisible(true);
    }
  };

  // 关闭文件集详情
  const handleDetailClose = () => {
    setDetailVisible(false);
    setSelectedCollection(null);
  };

  return (
    <Drawer
      title={
        <div className="sidebar-header">
          <Title level={4} style={{ margin: 0 }}>
            文件集管理
          </Title>
          <Button
            type="text"
            icon={<CloseOutlined />}
            size="small"
            onClick={onClose}
            style={{ marginLeft: 'auto' }}
          />
        </div>
      }
      placement="right"
      width={360}
      open={visible}
      onClose={onClose}
      closable={false}
      className="file-collection-sidebar"
      styles={{ body: { padding: '16px 24px' } }}
    >
      {/* 搜索和创建按钮 */}
      <div className="sidebar-actions">
        <Search
          placeholder="搜索文件集..."
          value={searchValue}
          onChange={(e) => setSearchValue(e.target.value)}
          prefix={<SearchOutlined />}
          allowClear
          size="middle"
        />
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={showCreateModal}
          style={{ marginTop: 12 }}
          block
        >
          创建文件集
        </Button>
      </div>

      <Divider style={{ margin: '16px 0' }} />

      {/* 使用提示 */}
      <div className="usage-hint">
        <Text type="secondary" style={{ fontSize: 12 }}>
          💡 拖拽文件到下方文件集卡片中即可添加文件
        </Text>
      </div>

      {/* 文件集列表 */}
      <div className="collections-container">
        <Spin spinning={loading}>
          {filteredCollections.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={
                searchValue ? '没有找到匹配的文件集' : '暂无文件集'
              }
            >
              {!searchValue && (
                <Button type="dashed" icon={<PlusOutlined />} onClick={showCreateModal}>
                  创建第一个文件集
                </Button>
              )}
            </Empty>
          ) : (
            <div className="collections-list">
              {filteredCollections.map((collection) => (
                <DroppableArea
                  key={collection.id}
                  collection={collection}
                  onDrop={handleFileDrop}
                  isActive={activeCollectionId === collection.id}
                  className="sidebar-collection-item"
                  onClick={handleCollectionClick}
                />
              ))}
            </div>
          )}
        </Spin>
      </div>

      {/* 创建文件集弹窗 */}
      <Modal
        title={
          <Space>
            <FolderAddOutlined />
            创建新文件集
          </Space>
        }
        open={createModalVisible}
        onCancel={() => {
          setCreateModalVisible(false);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        okText="创建"
        cancelText="取消"
        width={480}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreateCollection}
          style={{ marginTop: 16 }}
        >
          <Form.Item
            name="name"
            label="文件集名称"
            rules={[
              { required: true, message: '请输入文件集名称' },
              { max: 100, message: '名称长度不能超过100字符' },
              { 
                pattern: /^[^<>:"/\\|?*]+$/, 
                message: '文件集名称不能包含特殊字符' 
              }
            ]}
          >
            <Input 
              placeholder="请输入文件集名称" 
              maxLength={100}
              showCount
            />
          </Form.Item>
          
          <Form.Item
            name="description"
            label="描述（可选）"
            rules={[
              { max: 500, message: '描述长度不能超过500字符' }
            ]}
          >
            <TextArea
              rows={3}
              placeholder="请输入文件集描述，用于说明文件集的用途和内容"
              maxLength={500}
              showCount
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 文件集详情弹窗 */}
      <FileCollectionDetail
        visible={detailVisible}
        collection={selectedCollection}
        onClose={handleDetailClose}
        onRefresh={onRefresh}
      />
    </Drawer>
  );
};

export default FileCollectionSidebar;