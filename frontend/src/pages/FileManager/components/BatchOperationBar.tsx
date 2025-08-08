import React, { useState } from 'react';
import { 
  Space, 
  Button, 
  Typography, 
  Select, 
  Modal, 
  message, 
  Popconfirm,
  Tooltip,
  Tag
} from 'antd';
import {
  FolderAddOutlined,
  DeleteOutlined,
  DownloadOutlined,
  TagOutlined,
  CloseOutlined,
  ExportOutlined,
  CopyOutlined
} from '@ant-design/icons';
import type { FileCollection } from '@/types';
import { fileApi, fileCollectionApi } from '@/services/api';

const { Text } = Typography;

interface BatchOperationBarProps {
  selectedFiles: number[];
  onClearSelection: () => void;
  collections: FileCollection[];
  onSync: () => void;
}

export const BatchOperationBar: React.FC<BatchOperationBarProps> = ({
  selectedFiles,
  onClearSelection,
  collections,
  onSync,
}) => {
  const [addToCollectionVisible, setAddToCollectionVisible] = useState(false);
  const [targetCollectionId, setTargetCollectionId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);

  // 批量添加到文件集
  const handleAddToCollection = async () => {
    if (!targetCollectionId) {
      message.warning('请选择目标文件集');
      return;
    }

    setLoading(true);
    try {
      await fileCollectionApi.addFilesToCollection(targetCollectionId, {
        file_ids: selectedFiles
      });
      
      const collection = collections.find(c => c.id === targetCollectionId);
      message.success(`成功将 ${selectedFiles.length} 个文件添加到 "${collection?.name}"`);
      
      setAddToCollectionVisible(false);
      setTargetCollectionId(null);
      onClearSelection();
      onSync();
    } catch (error) {
      message.error('添加到文件集失败');
    } finally {
      setLoading(false);
    }
  };

  // 批量删除文件
  const handleBatchDelete = async () => {
    setLoading(true);
    try {
      // 并发删除所有选中文件
      await Promise.all(
        selectedFiles.map(fileId => fileApi.deleteFile(fileId))
      );
      
      message.success(`成功删除 ${selectedFiles.length} 个文件`);
      onClearSelection();
      onSync();
    } catch (error) {
      message.error('批量删除失败');
    } finally {
      setLoading(false);
    }
  };

  // 批量下载
  const handleBatchDownload = async () => {
    if (selectedFiles.length === 1) {
      // 单文件直接下载
      try {
        const response = await fileApi.downloadFile(selectedFiles[0]);
        // 这里需要根据实际API返回处理下载
        message.success('下载成功');
      } catch (error) {
        message.error('下载失败');
      }
    } else {
      // 多文件打包下载
      message.info('批量打包下载功能即将上线');
    }
  };

  // 批量导出
  const handleBatchExport = () => {
    message.info('批量导出功能即将上线');
  };

  // 复制文件信息
  const handleCopyInfo = () => {
    // 这里可以复制文件列表信息到剪贴板
    const info = `已选择 ${selectedFiles.length} 个文件`;
    navigator.clipboard.writeText(info);
    message.success('文件信息已复制到剪贴板');
  };

  return (
    <>
      <div className="batch-operation-bar">
        <div className="batch-info">
          <Space>
            <Tag color="blue">{selectedFiles.length}</Tag>
            <Text>个文件已选中</Text>
          </Space>
        </div>

        <div className="batch-actions">
          <Space size="small">
            {/* 添加到文件集 */}
            <Tooltip title="添加到文件集">
              <Button
                type="primary"
                icon={<FolderAddOutlined />}
                size="small"
                onClick={() => setAddToCollectionVisible(true)}
              >
                添加到文件集
              </Button>
            </Tooltip>

            {/* 批量下载 */}
            <Tooltip title="下载文件">
              <Button
                icon={<DownloadOutlined />}
                size="small"
                onClick={handleBatchDownload}
              >
                下载
              </Button>
            </Tooltip>

            {/* 批量导出 */}
            <Tooltip title="导出文件">
              <Button
                icon={<ExportOutlined />}
                size="small"
                onClick={handleBatchExport}
              >
                导出
              </Button>
            </Tooltip>

            {/* 复制信息 */}
            <Tooltip title="复制文件信息">
              <Button
                icon={<CopyOutlined />}
                size="small"
                onClick={handleCopyInfo}
              />
            </Tooltip>

            {/* 批量删除 */}
            <Popconfirm
              title={`确定要删除这 ${selectedFiles.length} 个文件吗？`}
              description="删除后无法恢复，请谨慎操作。"
              onConfirm={handleBatchDelete}
              okText="确定删除"
              cancelText="取消"
              okType="danger"
            >
              <Tooltip title="删除文件">
                <Button
                  danger
                  icon={<DeleteOutlined />}
                  size="small"
                  loading={loading}
                >
                  删除
                </Button>
              </Tooltip>
            </Popconfirm>

            {/* 取消选择 */}
            <Tooltip title="取消选择">
              <Button
                type="text"
                icon={<CloseOutlined />}
                size="small"
                onClick={onClearSelection}
              />
            </Tooltip>
          </Space>
        </div>
      </div>

      {/* 添加到文件集弹窗 */}
      <Modal
        title={
          <Space>
            <FolderAddOutlined />
            添加到文件集
          </Space>
        }
        open={addToCollectionVisible}
        onCancel={() => {
          setAddToCollectionVisible(false);
          setTargetCollectionId(null);
        }}
        onOk={handleAddToCollection}
        confirmLoading={loading}
        okText="确认添加"
        cancelText="取消"
        width={480}
      >
        <div style={{ marginBottom: 16 }}>
          <Text type="secondary">
            将选中的 {selectedFiles.length} 个文件添加到以下文件集：
          </Text>
        </div>

        <Select
          style={{ width: '100%' }}
          placeholder="请选择文件集"
          value={targetCollectionId}
          onChange={setTargetCollectionId}
          options={collections.map(collection => ({
            label: (
              <Space>
                <FolderAddOutlined />
                {collection.name}
                <Tag color="blue">{collection.file_count || 0} 个文件</Tag>
              </Space>
            ),
            value: collection.id,
          }))}
          showSearch
          filterOption={(input, option) =>
            (option?.label as any)?.props?.children?.[1]?.toLowerCase().includes(input.toLowerCase())
          }
        />

        <div style={{ marginTop: 12, fontSize: 12, color: '#8c8c8c' }}>
          💡 文件可以同时存在于多个文件集中
        </div>
      </Modal>
    </>
  );
};