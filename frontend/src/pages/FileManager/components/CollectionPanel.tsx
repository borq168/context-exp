import React, { useState } from 'react';
import { 
  Card, 
  Typography, 
  Space, 
  Button, 
  Input, 
  Modal, 
  Form, 
  message, 
  Empty,
  Tag,
  Tooltip,
  Dropdown,
  Divider,
  Table,
  Segmented,
  Badge,
  Drawer,
  List
} from 'antd';
import type { MenuProps } from 'antd';
import {
  FolderAddOutlined,
  PlusOutlined,
  SearchOutlined,
  EditOutlined,
  DeleteOutlined,
  EyeOutlined,
  MoreOutlined,
  FileOutlined,
  StarOutlined,
  StarFilled,
  UnorderedListOutlined,
  AppstoreOutlined,
  TableOutlined,
  InfoCircleOutlined,
  FileTextOutlined
} from '@ant-design/icons';
import type { FileCollection, FileCollectionCreate } from '@/types';
import { fileCollectionApi } from '@/services/api';
import { DroppableArea } from '@/components/DragAndDrop';

const { Text, Title } = Typography;
const { TextArea } = Input;
const { Search } = Input;

interface CollectionPanelProps {
  collections: FileCollection[];
  loading: boolean;
  onSync: () => void;
  selectedFiles: number[];
  onClearSelection: () => void;
  onCollectionSelect?: (collection: FileCollection) => void;
}

type ViewMode = 'grid' | 'list' | 'table';

export const CollectionPanel: React.FC<CollectionPanelProps> = ({
  collections,
  loading,
  onSync,
  selectedFiles,
  onClearSelection,
  onCollectionSelect,
}) => {
  const [searchValue, setSearchValue] = useState('');
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [editModalVisible, setEditModalVisible] = useState(false);
  const [editingCollection, setEditingCollection] = useState<FileCollection | null>(null);
  const [favorites, setFavorites] = useState<number[]>([]);
  const [viewMode, setViewMode] = useState<ViewMode>('grid');
  const [detailDrawerVisible, setDetailDrawerVisible] = useState(false);
  const [selectedCollection, setSelectedCollection] = useState<FileCollection | null>(null);
  const [collectionFiles, setCollectionFiles] = useState<any[]>([]);
  const [isDragActive, setIsDragActive] = useState(false); // 全局拖拽活动状态
  const [form] = Form.useForm();

  // 监听全局拖拽状态
  React.useEffect(() => {
    const handleDragStart = () => setIsDragActive(true);
    const handleDragEnd = () => setIsDragActive(false);

    document.addEventListener('dragstart', handleDragStart);
    document.addEventListener('dragend', handleDragEnd);

    return () => {
      document.removeEventListener('dragstart', handleDragStart);
      document.removeEventListener('dragend', handleDragEnd);
    };
  }, []);

  // 过滤文件集
  const filteredCollections = collections.filter(collection =>
    collection.name.toLowerCase().includes(searchValue.toLowerCase()) ||
    (collection.description && collection.description.toLowerCase().includes(searchValue.toLowerCase()))
  );

  // 排序：收藏的在前面，然后按创建时间
  const sortedCollections = [...filteredCollections].sort((a, b) => {
    const aFavorite = favorites.includes(a.id);
    const bFavorite = favorites.includes(b.id);
    
    if (aFavorite && !bFavorite) return -1;
    if (!aFavorite && bFavorite) return 1;
    
    return new Date(b.created_at || '').getTime() - new Date(a.created_at || '').getTime();
  });

  // 创建文件集
  const handleCreateCollection = async (values: FileCollectionCreate) => {
    try {
      await fileCollectionApi.createCollection(values);
      message.success('文件集创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      onSync();
    } catch (error) {
      message.error('文件集创建失败');
    }
  };

  // 编辑文件集
  const handleEditCollection = async (values: any) => {
    if (!editingCollection) return;
    
    try {
      await fileCollectionApi.updateCollection(editingCollection.id, values);
      message.success('文件集更新成功');
      setEditModalVisible(false);
      setEditingCollection(null);
      form.resetFields();
      onSync();
    } catch (error) {
      message.error('文件集更新失败');
    }
  };

  // 删除文件集
  const handleDeleteCollection = async (collectionId: number) => {
    try {
      await fileCollectionApi.deleteCollection(collectionId);
      message.success('文件集删除成功');
      onSync();
    } catch (error) {
      message.error('文件集删除失败');
    }
  };

  // 处理文件拖拽到文件集
  const handleFilesDropped = async (fileIds: number[], collectionId: number) => {
    try {
      await fileCollectionApi.addFilesToCollection(collectionId, {
        file_ids: fileIds
      });
      
      const collection = collections.find(c => c.id === collectionId);
      message.success(`成功添加 ${fileIds.length} 个文件到 "${collection?.name}"`);
      onSync();
      
      // 如果是从选中文件添加的，清除选择
      if (fileIds.some(id => selectedFiles.includes(id))) {
        onClearSelection();
      }
    } catch (error) {
      message.error('添加文件到文件集失败');
    }
  };

  // 切换收藏状态
  const toggleFavorite = (collectionId: number, event: React.MouseEvent) => {
    event.stopPropagation();
    setFavorites(prev => 
      prev.includes(collectionId) 
        ? prev.filter(id => id !== collectionId)
        : [...prev, collectionId]
    );
  };

  // 查看文件集详情
  const handleViewCollectionDetail = async (collection: FileCollection) => {
    setSelectedCollection(collection);
    setDetailDrawerVisible(true);
    
    try {
      const response = await fileCollectionApi.getCollectionFiles(collection.id, { page: 1, pageSize: 100 });
      setCollectionFiles(response.data || []);
    } catch (error) {
      message.error('加载文件集文件失败');
    }
  };

  // 文件集操作菜单
  const getCollectionMenu = (collection: FileCollection): MenuProps => ({
    items: [
      {
        key: 'view',
        icon: <EyeOutlined />,
        label: '查看详情',
        onClick: () => handleViewCollectionDetail(collection),
      },
      {
        key: 'edit',
        icon: <EditOutlined />,
        label: '编辑',
        onClick: () => {
          setEditingCollection(collection);
          form.setFieldsValue({
            name: collection.name,
            description: collection.description,
          });
          setEditModalVisible(true);
        },
      },
      {
        type: 'divider',
      },
      {
        key: 'delete',
        icon: <DeleteOutlined />,
        label: '删除',
        danger: true,
        onClick: () => {
          Modal.confirm({
            title: '确认删除',
            content: `确定要删除文件集 "${collection.name}" 吗？这不会删除其中的文件。`,
            okText: '确定删除',
            cancelText: '取消',
            okType: 'danger',
            onOk: () => handleDeleteCollection(collection.id),
          });
        },
      },
    ],
  });

  // 表格列定义
  const tableColumns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: FileCollection) => (
        <Space>
          <FolderAddOutlined style={{ color: '#faad14' }} />
          <Text strong>{name}</Text>
          {favorites.includes(record.id) && (
            <StarFilled style={{ color: '#faad14', fontSize: 12 }} />
          )}
        </Space>
      ),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (desc: string) => desc || <Text type="secondary">-</Text>,
    },
    {
      title: '文件数',
      dataIndex: 'file_count',
      key: 'file_count',
      width: 80,
      render: (count: number) => (
        <Badge count={count} color="blue" showZero />
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 120,
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: '操作',
      key: 'actions',
      width: 120,
      render: (text: any, record: FileCollection) => (
        <Space size="small">
          <Tooltip title="查看详情">
            <Button
              type="text"
              size="small"
              icon={<EyeOutlined />}
              onClick={() => handleViewCollectionDetail(record)}
            />
          </Tooltip>
          <Tooltip title="编辑">
            <Button
              type="text"
              size="small"
              icon={<EditOutlined />}
              onClick={() => {
                setEditingCollection(record);
                form.setFieldsValue({
                  name: record.name,
                  description: record.description,
                });
                setEditModalVisible(true);
              }}
            />
          </Tooltip>
          <Dropdown menu={getCollectionMenu(record)} trigger={['click']}>
            <Button
              type="text"
              size="small"
              icon={<MoreOutlined />}
            />
          </Dropdown>
        </Space>
      ),
    },
  ];

  return (
    <div className={`collection-panel ${isDragActive ? 'drag-active' : ''}`}>
      {/* 面板头部 */}
      <div className="panel-header-actions">
        <div className="search-box">
          <Search
            placeholder="搜索文件集..."
            value={searchValue}
            onChange={(e) => setSearchValue(e.target.value)}
            size="small"
            allowClear
          />
        </div>
        
        <div className="view-mode-selector" style={{ margin: '8px 0' }}>
          <Segmented
            value={viewMode}
            onChange={setViewMode}
            options={[
              { value: 'grid', icon: <AppstoreOutlined />, label: '网格' },
              { value: 'list', icon: <UnorderedListOutlined />, label: '列表' },
              { value: 'table', icon: <TableOutlined />, label: '表格' },
            ]}
            size="small"
          />
        </div>
        
        <Button
          type="primary"
          icon={<PlusOutlined />}
          size="small"
          onClick={() => setCreateModalVisible(true)}
          block
        >
          创建文件集
        </Button>
      </div>

      <Divider style={{ margin: '16px 0' }} />

      {/* 使用提示 */}
      {selectedFiles.length > 0 && (
        <div className="usage-hint">
          <Text type="secondary" style={{ fontSize: 12, textAlign: 'center', display: 'block' }}>
            💡 拖拽选中的 {selectedFiles.length} 个文件到下方文件集中
          </Text>
        </div>
      )}

      {/* 文件集列表 */}
      <div className="collections-list">
        {sortedCollections.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description={searchValue ? '没有找到匹配的文件集' : '暂无文件集'}
            style={{ padding: '32px 16px' }}
          >
            {!searchValue && (
              <Button 
                type="dashed" 
                icon={<PlusOutlined />} 
                onClick={() => setCreateModalVisible(true)}
              >
                创建第一个文件集
              </Button>
            )}
          </Empty>
        ) : (
          <>
            {/* 表格视图 */}
            {viewMode === 'table' && (
              <Table
                dataSource={sortedCollections}
                columns={tableColumns}
                loading={loading}
                size="small"
                rowKey="id"
                pagination={false}
                scroll={{ y: 400 }}
              />
            )}

            {/* 列表视图 */}
            {viewMode === 'list' && (
              <List
                dataSource={sortedCollections}
                loading={loading}
                renderItem={(collection) => {
                  const isFavorite = favorites.includes(collection.id);
                  
                  return (
                    <DroppableArea
                      collection={collection}
                      onDrop={handleFilesDropped}
                      isDragReady={isDragActive}
                      className="collection-list-item"
                      onClick={onCollectionSelect}
                    >
                      <List.Item
                        actions={[
                          <Button
                            key="favorite"
                            type="text"
                            size="small"
                            icon={isFavorite ? <StarFilled style={{ color: '#faad14' }} /> : <StarOutlined />}
                            onClick={(e) => {
                              e.stopPropagation();
                              toggleFavorite(collection.id, e);
                            }}
                          />,
                          <Button
                            key="view"
                            type="text"
                            size="small"
                            icon={<EyeOutlined />}
                            onClick={() => handleViewCollectionDetail(collection)}
                          />,
                          <Dropdown
                            key="more"
                            menu={getCollectionMenu(collection)}
                            trigger={['click']}
                            placement="bottomRight"
                          >
                            <Button
                              type="text"
                              size="small"
                              icon={<MoreOutlined />}
                            />
                          </Dropdown>,
                        ]}
                      >
                        <List.Item.Meta
                          avatar={<FolderAddOutlined style={{ color: '#faad14', fontSize: 20 }} />}
                          title={
                            <Space>
                              <Text strong>{collection.name}</Text>
                              {isFavorite && <StarFilled style={{ color: '#faad14', fontSize: 12 }} />}
                            </Space>
                          }
                          description={
                            <Space split="|" size="small">
                              <Text type="secondary">
                                <FileOutlined style={{ marginRight: 4 }} />
                                {collection.file_count || 0} 个文件
                              </Text>
                              <Text type="secondary">
                                {new Date(collection.created_at || '').toLocaleDateString()}
                              </Text>
                              {collection.description && (
                                <Text type="secondary" ellipsis={{ tooltip: collection.description }}>
                                  {collection.description}
                                </Text>
                              )}
                            </Space>
                          }
                        />
                      </List.Item>
                    </DroppableArea>
                  );
                }}
              />
            )}

            {/* 网格视图 */}
            {viewMode === 'grid' && (
              <div className="collections-grid">
                {sortedCollections.map((collection) => {
                  const isFavorite = favorites.includes(collection.id);
                  
                  return (
                    <DroppableArea
                      key={collection.id}
                      collection={collection}
                      onDrop={handleFilesDropped}
                      isDragReady={isDragActive}
                      className="collection-card-wrapper"
                      onClick={onCollectionSelect}
                    >
                      <Card
                        className="collection-card"
                        size="small"
                        styles={{ body: { padding: 12 } }}
                        hoverable
                        actions={[
                          <Tooltip key="favorite" title={isFavorite ? '取消收藏' : '收藏'}>
                            <Button
                              type="text"
                              size="small"
                              icon={isFavorite ? <StarFilled style={{ color: '#faad14' }} /> : <StarOutlined />}
                              onClick={(e) => toggleFavorite(collection.id, e)}
                            />
                          </Tooltip>,
                          <Tooltip key="view" title="查看详情">
                            <Button
                              type="text"
                              size="small"
                              icon={<EyeOutlined />}
                              onClick={() => handleViewCollectionDetail(collection)}
                            />
                          </Tooltip>,
                          <Dropdown
                            key="more"
                            menu={getCollectionMenu(collection)}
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
                        <div className="collection-info">
                          <div className="collection-header">
                            <FolderAddOutlined className="collection-icon" />
                            <Text strong className="collection-name" ellipsis={{ tooltip: collection.name }}>
                              {collection.name}
                            </Text>
                          </div>
                          
                          <div className="collection-stats">
                            <Space size={4}>
                              <Tag color="blue">
                                <FileOutlined style={{ fontSize: 10, marginRight: 2 }} />
                                {collection.file_count || 0}
                              </Tag>
                              {isFavorite && (
                                <Tag color="gold">收藏</Tag>
                              )}
                            </Space>
                          </div>
                          
                          {collection.description && (
                            <Text 
                              type="secondary" 
                              className="collection-desc"
                              ellipsis={{ tooltip: collection.description }}
                            >
                              {collection.description}
                            </Text>
                          )}
                        </div>
                      </Card>
                    </DroppableArea>
                  );
                })}
              </div>
            )}
          </>
        )}
      </div>

      {/* 创建文件集弹窗 */}
      <Modal
        title={
          <Space>
            <PlusOutlined />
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
        >
          <Form.Item
            name="name"
            label="文件集名称"
            rules={[
              { required: true, message: '请输入文件集名称' },
              { max: 50, message: '文件集名称不能超过50个字符' }
            ]}
          >
            <Input placeholder="请输入文件集名称" />
          </Form.Item>
          
          <Form.Item
            name="description"
            label="描述（可选）"
            rules={[
              { max: 200, message: '描述不能超过200个字符' }
            ]}
          >
            <TextArea
              placeholder="请输入文件集描述"
              rows={3}
              showCount
              maxLength={200}
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 编辑文件集弹窗 */}
      <Modal
        title={
          <Space>
            <EditOutlined />
            编辑文件集
          </Space>
        }
        open={editModalVisible}
        onCancel={() => {
          setEditModalVisible(false);
          setEditingCollection(null);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        okText="保存"
        cancelText="取消"
        width={480}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleEditCollection}
        >
          <Form.Item
            name="name"
            label="文件集名称"
            rules={[
              { required: true, message: '请输入文件集名称' },
              { max: 50, message: '文件集名称不能超过50个字符' }
            ]}
          >
            <Input placeholder="请输入文件集名称" />
          </Form.Item>
          
          <Form.Item
            name="description"
            label="描述（可选）"
            rules={[
              { max: 200, message: '描述不能超过200个字符' }
            ]}
          >
            <TextArea
              placeholder="请输入文件集描述"
              rows={3}
              showCount
              maxLength={200}
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 文件集详情抽屉 */}
      <Drawer
        title={
          <Space>
            <InfoCircleOutlined />
            文件集详情: {selectedCollection?.name}
          </Space>
        }
        open={detailDrawerVisible}
        onClose={() => {
          setDetailDrawerVisible(false);
          setSelectedCollection(null);
          setCollectionFiles([]);
        }}
        width={600}
      >
        {selectedCollection && (
          <div className="collection-detail">
            <div className="collection-basic-info">
              <Card size="small" title="基本信息" style={{ marginBottom: 16 }}>
                <Space direction="vertical" style={{ width: '100%' }}>
                  <div>
                    <Text strong>名称：</Text>
                    <Text>{selectedCollection.name}</Text>
                  </div>
                  <div>
                    <Text strong>描述：</Text>
                    <Text>{selectedCollection.description || '暂无描述'}</Text>
                  </div>
                  <div>
                    <Text strong>文件数量：</Text>
                    <Badge count={selectedCollection.file_count || 0} color="blue" />
                  </div>
                  <div>
                    <Text strong>创建时间：</Text>
                    <Text>{new Date(selectedCollection.created_at || '').toLocaleString()}</Text>
                  </div>
                  <div>
                    <Text strong>最后更新：</Text>
                    <Text>{new Date(selectedCollection.updated_at || selectedCollection.created_at || '').toLocaleString()}</Text>
                  </div>
                </Space>
              </Card>
            </div>

            <div className="collection-files">
              <Card 
                size="small" 
                title="包含文件" 
                extra={
                  <Space>
                    <Text type="secondary">共 {collectionFiles.length} 个文件</Text>
                  </Space>
                }
              >
                <List
                  dataSource={collectionFiles}
                  loading={!collectionFiles}
                  locale={{ emptyText: '暂无文件' }}
                  renderItem={(file: any) => (
                    <List.Item
                      actions={[
                        <Button
                          key="remove"
                          type="text"
                          size="small"
                          danger
                          onClick={async () => {
                            try {
                              if (selectedCollection) {
                                await fileCollectionApi.removeFilesFromCollection(selectedCollection.id, {
                                  file_ids: [file.id]
                                });
                                message.success('文件已从文件集中移除');
                                setCollectionFiles(prev => prev.filter(f => f.id !== file.id));
                                onSync(); // 刷新外层数据
                              }
                            } catch (error) {
                              message.error('移除文件失败');
                            }
                          }}
                        >
                          移除
                        </Button>
                      ]}
                    >
                      <List.Item.Meta
                        avatar={<FileTextOutlined style={{ fontSize: 16, color: '#1890ff' }} />}
                        title={file.original_name || file.name}
                        description={
                          <Space split="|" size="small">
                            <Text type="secondary">
                              {file.file_size ? `${(file.file_size / 1024 / 1024).toFixed(2)} MB` : '未知大小'}
                            </Text>
                            <Text type="secondary">{file.mime_type || '未知类型'}</Text>
                            <Text type="secondary">
                              {file.created_at ? new Date(file.created_at).toLocaleDateString() : '未知时间'}
                            </Text>
                          </Space>
                        }
                      />
                    </List.Item>
                  )}
                />
              </Card>
            </div>
          </div>
        )}
      </Drawer>
    </div>
  );
};