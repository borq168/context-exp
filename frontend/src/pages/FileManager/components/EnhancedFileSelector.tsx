import React, { useState } from 'react';
import { 
  Select, 
  Button, 
  Space, 
  Modal, 
  Form, 
  Input, 
  message, 
  Typography,
  Tooltip 
} from 'antd';
import { 
  FolderAddOutlined, 
  PlusOutlined, 
  InfoCircleOutlined 
} from '@ant-design/icons';
import { fileCollectionApi } from '@/services/api';
import type { FileCollection, FileCollectionCreate } from '@/types';

const { Text } = Typography;
const { TextArea } = Input;

interface EnhancedFileSelectorProps {
  collections: FileCollection[];
  value?: number | null;
  onChange: (value: number | null) => void;
  onCollectionsUpdate: () => void;
  placeholder?: string;
  style?: React.CSSProperties;
}

export const EnhancedFileSelector: React.FC<EnhancedFileSelectorProps> = ({
  collections,
  value,
  onChange,
  onCollectionsUpdate,
  placeholder = "选择文件集（可选）",
  style,
}) => {
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form] = Form.useForm();

  const handleCreateCollection = async (values: FileCollectionCreate) => {
    try {
      setCreating(true);
      const response = await fileCollectionApi.createCollection(values);
      message.success('文件集创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      
      // 更新文件集列表
      onCollectionsUpdate();
      
      // 自动选择新创建的文件集
      if (response.data?.id) {
        onChange(response.data.id);
      }
    } catch (error) {
      message.error('文件集创建失败');
      console.error('Failed to create collection:', error);
    } finally {
      setCreating(false);
    }
  };

  const showCreateModal = () => {
    setCreateModalVisible(true);
    form.resetFields();
  };

  const formatCollectionOption = (collection: FileCollection) => ({
    label: (
      <div className="collection-option">
        <div className="collection-info">
          <Text strong>{collection.name}</Text>
          <Text type="secondary" style={{ fontSize: 12, marginLeft: 8 }}>
            {collection.file_count} 个文件
          </Text>
        </div>
        {collection.description && (
          <Text 
            type="secondary" 
            style={{ fontSize: 11, display: 'block', marginTop: 2 }}
            ellipsis
          >
            {collection.description}
          </Text>
        )}
      </div>
    ),
    value: collection.id,
  });

  return (
    <>
      <div className="enhanced-file-selector">
        <Space.Compact style={{ display: 'flex', width: '100%' }}>
          <Select
            style={{ ...style, flex: 1 }}
            placeholder={placeholder}
            value={value}
            onChange={onChange}
            allowClear
            showSearch
            filterOption={(input, option) => {
              const collection = collections.find(c => c.id === option?.value);
              if (!collection) return false;
              
              const searchText = input.toLowerCase();
              return (
                collection.name.toLowerCase().includes(searchText) ||
                (collection.description && collection.description.toLowerCase().includes(searchText))
              );
            }}
            options={collections.map(formatCollectionOption)}
            suffixIcon={
              value ? (
                <Tooltip title="查看文件集信息">
                  <InfoCircleOutlined style={{ color: '#1890ff' }} />
                </Tooltip>
              ) : undefined
            }
            popupRender={(menu) => (
              <div>
                {menu}
                <div style={{ padding: '8px', borderTop: '1px solid #f0f0f0' }}>
                  <Button
                    type="text"
                    icon={<PlusOutlined />}
                    onClick={showCreateModal}
                    style={{ width: '100%', textAlign: 'left' }}
                  >
                    创建新文件集
                  </Button>
                </div>
              </div>
            )}
            notFoundContent={
              <div style={{ padding: '16px', textAlign: 'center' }}>
                <Text type="secondary">暂无文件集</Text>
                <br />
                <Button 
                  type="link" 
                  icon={<PlusOutlined />} 
                  onClick={showCreateModal}
                  size="small"
                  style={{ marginTop: 8 }}
                >
                  创建第一个文件集
                </Button>
              </div>
            }
          />
          <Tooltip title="快速创建文件集">
            <Button
              icon={<FolderAddOutlined />}
              onClick={showCreateModal}
              style={{ flexShrink: 0 }}
            />
          </Tooltip>
        </Space.Compact>
        
        {value && collections.length > 0 && (
          <div className="selected-collection-info">
            {(() => {
              const selectedCollection = collections.find(c => c.id === value);
              return selectedCollection ? (
                <Space>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    将添加到: {selectedCollection.name}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    ({selectedCollection.file_count} 个文件)
                  </Text>
                </Space>
              ) : null;
            })()}
          </div>
        )}
      </div>

      {/* 创建文件集弹窗 */}
      <Modal
        title={
          <Space>
            <FolderAddOutlined />
            快速创建文件集
          </Space>
        }
        open={createModalVisible}
        onCancel={() => {
          setCreateModalVisible(false);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        okText="创建并选择"
        cancelText="取消"
        confirmLoading={creating}
        width={500}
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
              placeholder="例如：合同文件、报告资料、图片素材" 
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
              placeholder="简单描述这个文件集的用途，方便后续查找和管理"
              maxLength={500}
              showCount
            />
          </Form.Item>
          
          <div style={{ 
            background: '#f6ffed', 
            border: '1px solid #b7eb8f', 
            padding: '12px', 
            borderRadius: '6px',
            marginTop: 8
          }}>
            <Text style={{ color: '#389e0d', fontSize: 12 }}>
              💡 创建后文件集将自动被选择，上传的文件会直接添加到其中
            </Text>
          </div>
        </Form>
      </Modal>
    </>
  );
};

export default EnhancedFileSelector;